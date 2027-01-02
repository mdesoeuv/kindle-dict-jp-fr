"""Cut a list of entries into lots, for the judges and the translators.

Usage: python3 tools/lot.py new JMdict.gz LIST.tsv DIR [SIZE]
       python3 tools/lot.py same JMdict.gz DIR
       python3 tools/lot.py report JMdict.gz DIR complements/wiktionnaire.fre.tsv
           complements/juge.fre.tsv complements/traduction.fre.tsv

LIST.tsv is the file that tools/measure_books.py writes: the entries that
the dictionary shows in English only, the most frequent in books first,
with their ent_seq in the first column.

new writes DIR/entries.tsv, the first SIZE lines of the list (1000 by
default) whose entry is in no other lot: the entries.tsv of the other
directories next to DIR. An entry is only tried once: one that its lot
leaves in English (no translation, or a rejected one) is not taken again.
It also writes DIR/jmdict.txt, the date of JMdict.gz. The other tools take
the entries of the lot with the selection list:DIR/entries.tsv (see
tools/judge_prepare.py).

same exits with status 1 unless JMdict.gz has the date of the lot. The
exports give each definition the digest of the English senses of its entry
in the file that they read: run it before them, as a definition must not
be tied to senses that its readers did not see.

report prints what the entries of the lot show with the three files: how
many have a French definition, by source, and how many are still in
English only, with their share of the occurrences in books of the lot (the
second column of entries.tsv).

The lots are derived from a word list that must not be redistributed: keep
them in judge/, which is ignored.

A one-off script, not part of the build.
"""

import glob
import gzip
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

ENTRIES = "entries.tsv"
DATE = "jmdict.txt"
LIST = "list:"


def read_list(selection):
    """The rank of each entry of the file of a list: selection, by ent_seq."""
    with open(selection[len(LIST) :], encoding="UTF-8") as f:
        seqs = [line.split("\t")[0].strip() for line in f]
    if not seqs or not all(seq.isdigit() for seq in seqs):
        sys.exit(f"{selection}: the first column must be an ent_seq")
    return {seq: rank for rank, seq in enumerate(seqs)}


def jmdict_date(jmdict_path):
    with gzip.open(jmdict_path, "rt", encoding="UTF-8") as f:
        for line in f:
            found = re.search(r"JMdict created: (\d{4}-\d{2}-\d{2})", line)
            if found:
                return found.group(1)
            if "<entry>" in line:
                break
    sys.exit(f"{jmdict_path}: no date")


def new(jmdict_path, list_path, directory, size=1000):
    path = os.path.join(directory, ENTRIES)
    if os.path.exists(path):
        sys.exit(f"{path} is there already")
    taken = set()
    others = glob.glob(os.path.join(os.path.dirname(directory) or ".", "*", ENTRIES))
    for other in others:
        taken.update(read_list(LIST + other))
    with open(list_path, encoding="UTF-8") as f:
        lines = [line for line in f if line.split("\t")[0] not in taken]
    date = jmdict_date(jmdict_path)
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="UTF-8") as f:
        f.writelines(lines[: int(size)])
    with open(os.path.join(directory, DATE), "w", encoding="UTF-8") as f:
        f.write(date + "\n")
    print(
        f"{len(lines[: int(size)])} entries in {path}, of {len(lines)} left in the "
        f"list ({len(taken)} entries in {len(others)} other lots); JMdict of {date}"
    )


def same(jmdict_path, directory):
    with open(os.path.join(directory, DATE), encoding="UTF-8") as f:
        expected = f.read().strip()
    date = jmdict_date(jmdict_path)
    if date != expected:
        sys.exit(
            f"{jmdict_path} is of {date}, and the lot of {expected}: don't "
            "export this lot with this file"
        )
    print(f"JMdict of {date}, as the lot")


def report(jmdict_path, directory, *paths):
    from fidelity import SEQ, Complement, Judged, Translated, read_jmdict

    same(jmdict_path, directory)
    with open(os.path.join(directory, ENTRIES), encoding="UTF-8") as f:
        weights = {
            seq: int(books) for seq, books, *_ in (line.split("\t") for line in f)
        }
    vocabulary = read_jmdict(jmdict_path, "fre")
    sources = [
        ("Wiktionary rules", Complement(paths[0])),
        ("judged", Judged(paths[1])),
        ("translated", Translated(paths[2])),
    ]
    counts = {name: [0, 0] for name in ("JMdict", *dict(sources), "English only")}
    for i, definitions in enumerate(vocabulary.definitions):
        seq = definitions[SEQ]
        if seq not in weights:
            continue
        name = "JMdict" if definitions["fre"] else "English only"
        if name != "JMdict":
            name = next(
                (name for name, source in sources if source.expected(vocabulary, i)),
                name,
            )
        counts[name][0] += 1
        counts[name][1] += weights.pop(seq)
    total = sum(weight for _count, weight in counts.values()) or 1
    for name, (count, weight) in counts.items():
        print(f"{name}: {count} entries, {100 * weight / total:.1f}% of occurrences")
    if weights:
        print(f"not in {jmdict_path}: {len(weights)} entries")


COMMANDS = {"new": (new, (3, 4)), "same": (same, (2,)), "report": (report, (5,))}

if __name__ == "__main__":
    command, counts = COMMANDS.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, ()))
    if len(sys.argv) - 2 not in counts:
        sys.exit(__doc__)
    command(*sys.argv[2:])
