"""Check and count the verdicts of the judges on the batches of
tools/judge_prepare.py.

Usage: python3 tools/judge_collect.py DIR [JUDGES]

DIR/verdicts has the files that the judges wrote (see tools/judge_prompt.md):
NNN.tsv for batch NNN, or NNN.NAME.tsv when several judges read the same
batch. A candidate is accepted when every judge of its batch accepts it.
With JUDGES, a batch with fewer valid verdict files than that is left out
and reported (see tools/judge_appeal.py).

A verdict file is refused, and its batch is to be judged again, when it
does not have exactly one valid line for each candidate of the batch, in
order, or when it accepts a control (a candidate of another entry, which
the judge can't tell from the others).

This prints the counts and writes DIR/accepted.tsv: the ent_seq of the
entry, the source (as in the keys: j for Jibiki, w for the Wiktionary), the
numbers of the English senses covered (the ones that every judge gave) and
the text, as it is in the source.

A one-off script, not part of the build.
"""

import glob
import os
import sys
from collections import Counter, defaultdict

REASONS = ("sens", "date", "ocr", "titre", "vague", "doute")

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
directory = sys.argv[1]
min_judges = int(sys.argv[2]) if len(sys.argv) == 3 else 1


def read_verdicts(path, identifiers):
    """The verdicts of a file, by candidate, or the reason why it is not
    valid."""
    verdicts = {}
    with open(path, encoding="UTF-8") as f:
        lines = f.read().splitlines()
    if len(lines) != len(identifiers):
        return f"{len(lines)} lines for {len(identifiers)} candidates"
    for line, identifier in zip(lines, identifiers):
        columns = line.split("\t")
        if len(columns) != 3 or columns[0] != identifier:
            return f"bad line {line!r}, expected {identifier}"
        if columns[1] == "A":
            senses = columns[2].split(",")
            if not all(sense.isdigit() for sense in senses):
                return f"bad senses in {line!r}"
            verdicts[identifier] = {int(sense) for sense in senses}
        elif columns[1] == "R" and columns[2] in REASONS:
            verdicts[identifier] = columns[2]
        else:
            return f"bad verdict in {line!r}"
    return verdicts


accepted = []
counts = Counter()
reasons = Counter()
entries = defaultdict(set)  # the entries with candidates, judged, accepted
refused = []
for key_path in sorted(glob.glob(os.path.join(directory, "keys", "*.tsv"))):
    batch = os.path.basename(key_path)[:-4]
    with open(key_path, encoding="UTF-8") as f:
        keys = [line.rstrip("\n").split("\t") for line in f]
    entries["candidates"].update(seq for _id, seq, source, _text in keys)
    judges = []
    for path in sorted(
        glob.glob(os.path.join(directory, "verdicts", f"{batch}.tsv"))
        + glob.glob(os.path.join(directory, "verdicts", f"{batch}.*.tsv"))
    ):
        verdicts = read_verdicts(path, [key[0] for key in keys])
        if isinstance(verdicts, str):
            refused.append(f"{path}: {verdicts}")
            continue
        missed = [
            identifier
            for identifier, _seq, source, _text in keys
            if source == "x" and isinstance(verdicts[identifier], set)
        ]
        counts["controls"] += sum(source == "x" for _id, _seq, source, _text in keys)
        if missed:
            refused.append(f"{path}: accepts the controls {', '.join(missed)}")
            continue
        judges.append(verdicts)
    if len(judges) < min_judges:
        if judges or min_judges > 1:
            refused.append(f"batch {batch}: {len(judges)} of {min_judges} judges")
        continue
    counts["batches"] += 1
    counts["verdict files"] += len(judges)
    for identifier, seq, source, text in keys:
        if source == "x":
            continue
        entries["judged"].add(seq)
        counts[f"candidates {source}"] += 1
        given = [verdicts[identifier] for verdicts in judges]
        if all(isinstance(verdict, set) for verdict in given):
            senses = set.intersection(*given)
            if senses:
                counts[f"accepted {source}"] += 1
                entries["accepted"].add(seq)
                entries["first sense"].update([seq] if 1 in senses else [])
                numbers = ",".join(map(str, sorted(senses)))
                accepted.append((seq, source, numbers, text))
                continue
            reasons["judges disagree on the senses"] += 1
        elif any(isinstance(verdict, set) for verdict in given):
            reasons["judges disagree"] += 1
        else:
            reasons[given[0]] += 1

with open(os.path.join(directory, "accepted.tsv"), "w", encoding="UTF-8") as f:
    f.writelines("\t".join(line) + "\n" for line in accepted)

print(f"{len(entries['candidates'])} entries with candidates")
for name, count in counts.items():
    print(f"{name}: {count}")
print(f"entries judged: {len(entries['judged'])}")
print(f"entries with an accepted definition: {len(entries['accepted'])}")
print(f"  of which for their first English sense: {len(entries['first sense'])}")
for reason, count in reasons.most_common():
    print(f"rejected, {reason}: {count}")
for line in refused:
    print("REFUSED", line)
sys.exit(1 if refused else 0)
