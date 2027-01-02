"""Draw a random sample of the translations by a model that the dictionary
shows, for a person to review.

Usage: python3 tools/sample_translations.py JMdict.gz
           complements/traduction.fre.tsv SIZE [ENTRIES.tsv] > sample.csv

Each line of the sample is a translation, marked [ia] in the dictionary,
with the English sense that it translates and the other senses of the
entry. The columns « verdict » and « remarque » are left empty for the
reviewer. Every translation shown has the same chance of being drawn, so
the share of wrong ones in the sample estimates their share in the
dictionary. The same files and size always give the same sample. With
ENTRIES.tsv (the entries of a lot of tools/lot.py, their ent_seq in the
first column), the sample is drawn from the translations of those entries.

The file is a CSV with semicolons and a byte order mark, which
spreadsheets open as it is in French.

A one-off script, not part of the build.
"""

import csv
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from translate import english_glosses, read_columns

from complement import english_digest
from fidelity import read_entries

HEADER = (
    "n°",
    "japonais",
    "lecture",
    "sens",
    "anglais",
    "traduction [ia]",
    "verdict",
    "remarque",
    "autres sens de l'entrée",
    "ent_seq",
)


def shown_translations(jmdict_path, translated_path):
    """A row for each translation that the dictionary shows, by the rules of
    --translated: the entry's digest is current, and its sense 1 has one."""
    translated = {}
    for seq, digest, number, text in read_columns(translated_path):
        translated.setdefault((seq, digest), {})[int(number)] = text
    rows = []
    for entry in read_entries(jmdict_path):
        seq = entry.findtext("ent_seq")
        glosses = [sense for sense in english_glosses(entry) if sense]
        texts = translated.get((seq, english_digest(glosses)), {})
        if 1 not in texts:
            continue
        senses = ["; ".join(sense) for sense in glosses]
        readings = "、".join(reb.text for reb in entry.iter("reb"))
        spellings = "、".join(keb.text for keb in entry.iter("keb"))
        for number, text in texts.items():
            others = [
                f"{i}. {sense}" for i, sense in enumerate(senses, 1) if i != number
            ]
            rows.append(
                (
                    spellings or readings,
                    readings if spellings else "",
                    f"{number}/{len(senses)}",
                    senses[number - 1],
                    text,
                    "",
                    "",
                    " | ".join(others),
                    seq,
                )
            )
    return rows


def main(jmdict_path, translated_path, size, entries_path=None):
    rows = shown_translations(jmdict_path, translated_path)
    if entries_path:
        wanted = {line[0] for line in read_columns(entries_path)}
        rows = [row for row in rows if row[-1] in wanted]
    sample = random.Random("relecture-ia").sample(rows, min(int(size), len(rows)))
    sys.stdout.reconfigure(encoding="utf-8-sig", newline="")
    writer = csv.writer(sys.stdout, delimiter=";")
    writer.writerow(HEADER)
    writer.writerows((i, *row) for i, row in enumerate(sample, 1))
    sys.stderr.write(f"{len(sample)} of the {len(rows)} translations shown\n")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    main(*sys.argv[1:])
