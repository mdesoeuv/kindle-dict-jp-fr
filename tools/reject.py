"""Find the wrong French glosses of JMdict, and write the file of those to leave out.

Usage: python3 tools/reject.py prepare JMdict.gz DIR
       python3 tools/reject.py second DIR
       python3 tools/reject.py export JMdict.gz DIR > complements/rejets.fre.tsv

Some French glosses of JMdict translate another word, or the wrong meaning
of an English one (チョーク had "choc"). Models read those of the common
entries (news1, ichi1, spec1 or gai1) and report the wrong ones, following
tools/reject_prompt.md; they never write or correct a gloss.

prepare writes the batches of the first reading, DIR/batches/NNN.txt. Each
reader writes DIR/verdicts/NNN.tsv. second checks those verdicts, and writes
the batches of a second reading in DIR/second, in the same form: the entries
with a reported gloss, mixed with NB_DECOYS entries that have none, without
saying which. export checks both readings and prints the glosses that both
report: a gloss that only one of them reports is kept, and so is one that
the entry has several times, if they don't report them all.

Both readings have controls, glosses of another entry slipped in, which a
reader must report; export refuses a reading that misses more than
MAX_MISSED of them. key.json, next to the batches, says what each gloss is;
the readers don't see it. The draws have fixed seeds.

The output has one line per gloss, with four columns separated by tabs: the
ent_seq of the entry, a digest of the English senses that the readers saw
(see english_digest in complement.py), the gloss as it is in JMdict, and the
reason of the first reader, which is never shown in the dictionary.

A one-off script, not part of the build.
"""

import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from complement import english_digest
from fidelity import ENGLISH, XML_LANG, read_entities, read_entries

COMMON = {"news1", "ichi1", "spec1", "gai1"}
# The elements of a sense whose codes are shown to the reader.
CODES = ("pos", "misc", "field")
BATCH_SIZE = 110
NB_SECOND = 10
NB_DECOYS = 340
# One entry out of CONTROL_EVERY has a control.
CONTROL_EVERY = 11
VERDICTS = ("FAUX", "TROMPEUR")
MAX_MISSED = 0.02


def glosses(sense, lang):
    return [
        gloss.text or ""
        for gloss in sense.iter("gloss")
        if gloss.get(XML_LANG, ENGLISH) == lang
    ]


def read_common(path):
    """The common entries with French glosses: their ent_seq, head, English
    senses as shown to the readers, and French glosses."""
    entities = read_entities(path)
    for entry in read_entries(path):
        if not any(p.text in COMMON for p in entry.iter() if p.tag.endswith("_pri")):
            continue
        english = []
        french = []
        for sense in entry.iter("sense"):
            french += glosses(sense, "fre")
            if glosses(sense, ENGLISH):
                codes = [entities.get(e.text, e.text) for e in sense if e.tag in CODES]
                english.append(
                    f"[{', '.join(codes)}] {'; '.join(glosses(sense, ENGLISH))}"
                )
        if french and english:
            kebs = "; ".join(e.text or "" for e in entry.iter("keb"))
            rebs = "; ".join(e.text or "" for e in entry.iter("reb"))
            yield entry.findtext("ent_seq"), f"{kebs}【{rebs}】", english, french


def block(number, head, english, french):
    return "".join(
        [f"# c{number:03} {head}\n"]
        + [f"E{i} {text}\n" for i, text in enumerate(english, 1)]
        + [f"g{i} {text}\n" for i, text in enumerate(french, 1)]
    )


def write_batches(directory, batches, key):
    for name in ("batches", "verdicts"):
        os.makedirs(os.path.join(directory, name), exist_ok=True)
    for number, blocks in enumerate(batches, 1):
        path = os.path.join(directory, "batches", f"{number:03}.txt")
        with open(path, "w", encoding="UTF-8") as f:
            f.write("\n".join(blocks))
    with open(os.path.join(directory, "key.json"), "w", encoding="UTF-8") as f:
        json.dump(key, f, ensure_ascii=False, indent=0)


def prepare(jmdict_path, directory):
    rng = random.Random(20270103)
    entries = list(read_common(jmdict_path))
    rng.shuffle(entries)
    batches = []
    key = {}  # batch.entry.gloss: [ent_seq, or None for a control, text]
    for start in range(0, len(entries), BATCH_SIZE):
        blocks = []
        for i, (seq, head, english, french) in enumerate(
            entries[start : start + BATCH_SIZE], 1
        ):
            shown = [(seq, text) for text in french]
            if i % CONTROL_EVERY == 5:
                other = entries[rng.randrange(len(entries))]
                text = rng.choice(other[3])
                if other[0] != seq and text not in french:
                    shown.insert(rng.randrange(len(shown) + 1), (None, text))
            blocks.append(block(i, head, english, [text for _seq, text in shown]))
            for j, (owner, text) in enumerate(shown, 1):
                key[f"{len(batches) + 1:03}.c{i:03}.g{j}"] = [owner, text]
        batches.append(blocks)
    write_batches(directory, batches, key)
    print(f"{len(entries)} entries, {len(batches)} batches, {len(key)} glosses")


def read_verdicts(directory):
    """The key of a reading, and the reason given for each gloss that it
    reports. Exits if a batch isn't read in full, or too many controls are
    missed."""
    with open(os.path.join(directory, "key.json"), encoding="UTF-8") as f:
        key = json.load(f)
    entries = {}
    for name in key:
        batch, entry, _gloss = name.split(".")
        entries.setdefault(batch, set()).add(entry)
    reported = {}
    for batch, names in sorted(entries.items()):
        path = os.path.join(directory, "verdicts", f"{batch}.tsv")
        with open(path, encoding="UTF-8") as f:
            *lines, last = f.read().rstrip("\n").split("\n")
        if last != f"FIN\t{len(names)}":
            sys.exit(f"{path}: not read in full: {last}")
        for line in lines:
            columns = line.split("\t")
            name = ".".join([batch, *columns[:2]])
            if len(columns) != 4 or columns[2] not in VERDICTS or name not in key:
                sys.exit(f"{path}: bad line: {line}")
            reported[name] = columns[3]
    controls = [name for name, (owner, _text) in key.items() if owner is None]
    missed = sum(name not in reported for name in controls)
    sys.stderr.write(f"{directory}: {missed} of {len(controls)} controls missed\n")
    if missed > MAX_MISSED * len(controls):
        sys.exit("too many controls missed")
    return key, reported


def second(directory):
    rng = random.Random(20270104)
    key, reported = read_verdicts(directory)
    entries = {}  # batch.entry: its glosses, without the control
    for name, (owner, text) in key.items():
        if owner is not None:
            entries.setdefault(name.rsplit(".", 1)[0], []).append((owner, text))
    heads = {}
    for batch in sorted({name[:3] for name in key}):
        path = os.path.join(directory, "batches", f"{batch}.txt")
        with open(path, encoding="UTF-8") as f:
            for text in f.read().split("\n\n"):
                first, *lines = text.strip().split("\n")
                _hash, number, head = first.split(" ", 2)
                english = [
                    line.split(" ", 1)[1] for line in lines if re.match(r"E\d+ ", line)
                ]
                heads[f"{batch}.{number}"] = (head, english)
    flagged = sorted(
        {name.rsplit(".", 1)[0] for name in reported if key[name][0] is not None}
    )
    others = sorted(set(entries) - set(flagged))
    chosen = flagged + rng.sample(others, NB_DECOYS)
    rng.shuffle(chosen)
    batches = []
    second_key = {}
    for number in range(NB_SECOND):
        blocks = []
        for i, name in enumerate(chosen[number::NB_SECOND], 1):
            shown = list(entries[name])
            if i % CONTROL_EVERY == 5:
                place = rng.randrange(len(shown) + 1)
                text = rng.choice(entries[rng.choice(others)])[1]
                shown.insert(place, (None, text))
            blocks.append(block(i, *heads[name], [text for _seq, text in shown]))
            for j, (owner, text) in enumerate(shown, 1):
                second_key[f"{number + 1:03}.c{i:03}.g{j}"] = [owner, text]
        batches.append(blocks)
    write_batches(os.path.join(directory, "second"), batches, second_key)
    print(f"{len(flagged)} entries with a reported gloss, {NB_DECOYS} others")


def rejected(directory):
    """The reason for each (ent_seq, gloss) that a reading reports, without
    those that it reports only in some of their places in the entry."""
    key, reported = read_verdicts(directory)
    reasons = {}
    kept = set()
    for name, (owner, text) in key.items():
        if owner is not None:
            if name in reported:
                reasons.setdefault((owner, text), reported[name])
            else:
                kept.add((owner, text))
    return {gloss: why for gloss, why in reasons.items() if gloss not in kept}


def export(jmdict_path, directory):
    first = rejected(directory)
    both = set(first) & set(rejected(os.path.join(directory, "second")))
    wanted = {}
    for seq, text in both:
        wanted.setdefault(seq, set()).add(text)
    for entry in read_entries(jmdict_path):
        seq = entry.findtext("ent_seq")
        if seq not in wanted:
            continue
        digest = english_digest(
            [glosses(sense, ENGLISH) for sense in entry.iter("sense")]
        )
        french = [
            text for sense in entry.iter("sense") for text in glosses(sense, "fre")
        ]
        for text in dict.fromkeys(french):
            if text in wanted[seq]:
                reason = " ".join(first[seq, text].split())
                print("\t".join((seq, digest, " ".join(text.split()), reason)))


if __name__ == "__main__":
    commands = {"prepare": (prepare, 2), "second": (second, 1), "export": (export, 2)}
    command, count = commands.get(sys.argv[1] if sys.argv[1:] else "", (None, 0))
    if command is None or len(sys.argv) != count + 2:
        sys.exit(__doc__)
    command(*sys.argv[2:])
