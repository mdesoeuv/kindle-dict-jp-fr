"""Prepare a second reading, by several judges, of the candidates that the
first judge rejected.

Usage: python3 tools/judge_appeal.py DIR [ENTRIES_PER_BATCH]

DIR is the directory of tools/judge_prepare.py, with the verdicts of the
first reading and the accepted.tsv that tools/judge_collect.py wrote. A
single judge read each batch, and may have rejected a good definition. The
entries that are read again are those that the first reading leaves in
English: the ones with no accepted definition for their first English
sense. Their rejected candidates are judged again, except those rejected
for a reason in FINAL (a damaged text stays damaged: nobody corrects it).

This writes DIR/appeal/batches and DIR/appeal/keys, like judge_prepare.py,
for the same instructions (tools/judge_prompt.md): the judges are not told
that the candidates were rejected, nor why. Each batch is to be read by
JUDGES judges, who write DIR/appeal/verdicts/NNN.NAME.tsv; then

    python3 tools/judge_collect.py DIR/appeal JUDGES

keeps the candidates that all of them accept, in DIR/appeal/accepted.tsv:
the first rejection is only overturned by JUDGES judges against one.

The controls (x) are definitions that the first reading accepted for
another entry, one for every CONTROL_EVERY entries: clean French
definitions, which only their meaning gives away.

A one-off script, not part of the build.
"""

import glob
import os
import random
import sys
from collections import Counter

# The reasons of a rejection that is not judged again.
FINAL = ("ocr",)
JUDGES = 2
CONTROL_EVERY = 6

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
directory = sys.argv[1]
batch_size = int(sys.argv[2]) if len(sys.argv) == 3 else 60
appeal = os.path.join(directory, "appeal")


def read_columns(path):
    with open(path, encoding="UTF-8") as f:
        return [line.rstrip("\n").split("\t") for line in f]


accepted = read_columns(os.path.join(directory, "accepted.tsv"))
# The entries with a definition for their first English sense.
settled = {
    seq for seq, _source, numbers, _text in accepted if "1" in numbers.split(",")
}
pool = sorted({(seq, text) for seq, _source, _numbers, text in accepted})
kept = set(pool)

entries = []  # (lines of the head and of the English senses, seq, candidates)
counts = Counter()
for key_path in sorted(glob.glob(os.path.join(directory, "keys", "*.tsv"))):
    batch = os.path.basename(key_path)[:-4]
    keys = {key[0]: key[1:] for key in read_columns(key_path)}
    # The reasons of the rejections, when every judge of the batch rejects.
    reasons = {}
    for path in sorted(
        glob.glob(os.path.join(directory, "verdicts", f"{batch}.tsv"))
        + glob.glob(os.path.join(directory, "verdicts", f"{batch}.*.tsv"))
    ):
        for identifier, verdict, detail in read_columns(path):
            if verdict == "R":
                reasons.setdefault(identifier, []).append(detail)
    with open(
        os.path.join(directory, "batches", f"{batch}.txt"), encoding="UTF-8"
    ) as f:
        blocks = f.read().split("\n\n")
    for block in blocks:
        shown, candidates, seq = [], [], None
        for line in block.splitlines():
            identifier, _, text = line.partition(" ")
            if identifier not in keys:
                shown.append(line)
                continue
            seq, source, _text = keys[identifier]
            if source == "x" or seq in settled or (seq, text) in kept:
                continue
            if set(reasons.get(identifier, ())) & set(FINAL):
                counts["final"] += 1
            elif (source, text) not in candidates:
                candidates.append((source, text))
        if candidates:
            entries.append((shown, seq, candidates))

generator = random.Random(2027)
for name in ("batches", "keys"):
    os.makedirs(os.path.join(appeal, name), exist_ok=True)
number = 0
for start in range(0, len(entries), batch_size):
    number = start // batch_size + 1
    lines, keys = [], []
    for position, (shown, seq, candidates) in enumerate(
        entries[start : start + batch_size], start
    ):
        listed = list(candidates)
        if position % CONTROL_EVERY == 0:
            other, text = generator.choice(pool)
            if other != seq and text not in [other for _source, other in listed]:
                listed.insert(generator.randrange(len(listed) + 1), ("x", text))
        lines.extend(shown)
        for source, text in listed:
            identifier = f"c{len(keys) + 1:03}"
            lines.append(f"{identifier} {text}")
            keys.append((identifier, seq, source, text))
            counts[source] += 1
        lines.append("")
    with open(
        os.path.join(appeal, "batches", f"{number:03}.txt"), "w", encoding="UTF-8"
    ) as f:
        f.write("\n".join(lines))
    with open(
        os.path.join(appeal, "keys", f"{number:03}.tsv"), "w", encoding="UTF-8"
    ) as f:
        f.writelines("\t".join(key) + "\n" for key in keys)

print(
    f"{len(entries)} entries in {number} batches, for {JUDGES} judges each: "
    f"{sum(counts[source] for source in 'jwae')} candidates "
    f"({', '.join(f'{source}: {counts[source]}' for source in 'jwae')}), "
    f"{counts['x']} controls; {counts['final']} rejections not judged again"
)
