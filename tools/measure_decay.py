"""Measure how fast the judged definitions and the translations go out of
date.

Usage: python3 tools/measure_decay.py complements/juge.fre.tsv
           complements/traduction.fre.tsv EDITION.json.tgz...

A line of these files is only shown while the English senses of its entry
have the digest that they had when it was judged or translated (see
english_digest in complement.py). JMdict has no public archive, but
jmdict-simplified (on GitHub; the address is in docs/etudes/peremption.md)
publishes it every week as JSON, with the same entry numbers: each EDITION
is a file jmdict-eng-VERSION.json.tgz of one of its releases, about a month
apart.

The files are too recent to have lost much, so this looks back: of the
entries that they serve in the last edition (with a line for the first
sense), how many had other English senses in each earlier one. If JMdict
keeps changing at the same pace, that is what they lose over the same time
from now on. Entries that did not exist yet are left out, and so are those
that were deleted or merged since, which the files can't have.

It also says how many of the changed entries kept the same glosses for
their first sense: those would survive a digest for each sense.

A one-off study script, not part of the build. The results are in
docs/etudes/peremption.md.
"""

import json
import os
import sys
import tarfile
from datetime import date
from itertools import pairwise

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from complement import english_digest

if len(sys.argv) < 5:
    sys.exit(__doc__)
judged_path, translated_path, *edition_paths = sys.argv[1:]


def read_lines(path, column):
    """The digests of the entries with a line for their first sense, by
    entry number. The column has the numbers of the senses."""
    digests = {}
    with open(path, encoding="UTF-8") as f:
        for line in f:
            columns = line.rstrip("\n").split("\t")
            if "1" in columns[column].split(","):
                digests[columns[0]] = columns[1]
    return digests


def read_edition(path, wanted):
    """The date of an edition, and the digests of the wanted entries: of all
    of their senses, and of the first."""
    with tarfile.open(path) as archive:
        content = archive.extractfile(archive.next())
        data = json.load(content)
    digests = {}
    for word in data["words"]:
        if word["id"] in wanted:
            senses = [
                [gloss["text"] for gloss in sense["gloss"] if gloss["lang"] == "eng"]
                for sense in word["sense"]
            ]
            digests[word["id"]] = (english_digest(senses), english_digest(senses[:1]))
    return date.fromisoformat(data["dictDate"]), digests


def share(part, whole):
    return f"{part} of {whole} ({part / whole:.2%})" if whole else "0 of 0"


files = {
    "judged": read_lines(judged_path, 3),
    "translated": read_lines(translated_path, 2),
}
wanted = set().union(*files.values())
editions = sorted(
    (read_edition(path, wanted) for path in edition_paths), key=lambda e: e[0]
)
last_date, last = editions[-1]

served = {}
for name, digests in files.items():
    served[name] = {
        seq for seq, digest in digests.items() if last.get(seq, ("",))[0] == digest
    }
    print(
        f"{name}: {len(digests)} entries in the file, {len(served[name])} with the "
        f"English senses of the edition of {last_date}"
    )
served["both"] = served["judged"] | served["translated"]

for name, entries in served.items():
    print(f"\n{name}: changed since, by edition")
    for day, digests in editions[:-1]:
        known = [seq for seq in entries if seq in digests]
        changed = [seq for seq in known if digests[seq][0] != last[seq][0]]
        same_first = sum(digests[seq][1] == last[seq][1] for seq in changed)
        print(
            f"  {day} ({(last_date - day).days} days): "
            f"{share(len(changed), len(known))}, "
            f"first sense unchanged for {share(same_first, len(changed))}"
        )

print("\nboth: changed from one edition to the next")
for (day, before), (next_day, after) in pairwise(editions):
    known = [seq for seq in served["both"] if seq in before and seq in after]
    changed = sum(before[seq][0] != after[seq][0] for seq in known)
    print(
        f"  {day} to {next_day} ({(next_day - day).days} days): "
        f"{share(changed, len(known))}"
    )
