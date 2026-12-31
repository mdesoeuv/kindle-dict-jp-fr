"""Measure the French coverage of JMdict by frequency band.

Usage: python3 tools/measure_frequency.py JMdict.gz
          [complements/wiktionnaire.fre.tsv [complements/juge.fre.tsv
          [complements/traduction.fre.tsv]]]

JMdict marks the 24,000 most frequent words of a newspaper corpus with the
priorities nf01 (the first 500) to nf48 (the last 500). This prints the
share of the entries of each group of bands that have a French definition,
and, with the files of complements/, in the order of the options
--complement, --judged and --translated, which source gives it: a sense of
JMdict, a definition of the Wiktionary kept by the rules of complement.py,
a judged definition or a translation by a model. The rules are the ones of
fidelity.py, which checks the build, and the sources apply in the order of
complement.py: an entry that one serves is not offered to the next.

The weighted line estimates the share of the words met in a text: each
entry weighs 1/rank (Zipf's law), with the middle of its band as its rank.
The estimate depends on that law, sees only the entries with an nf priority
(a newspaper corpus, not the books this dictionary is for) and saturates
once they are all covered.

A one-off study script, not part of the build. The results are in
docs/etudes/frequence.md.
"""

import gzip
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fidelity import Complement, Judged, Translated, read_jmdict

BAND_SIZE = 500
# The last band of each group of the table.
GROUPS = [2, 4, 8, 12, 24, 48]
COMMON = ("news1", "ichi1", "spec1", "gai1")
# The sources of a French definition, in the order of the build.
LABELS = ("jmdict", "wikt", "juge", "ia")

if len(sys.argv) not in (2, 3, 4, 5):
    sys.exit(__doc__)

vocabulary = read_jmdict(sys.argv[1], "fre")
files = [
    kind(path) for kind, path in zip((Complement, Judged, Translated), sys.argv[2:])
]

# The source that gives each entry its French definition, None for none.
origin = []
for i, senses in enumerate(vocabulary.definitions):
    if senses["fre"]:
        origin.append(0)
        continue
    for k, source in enumerate(files):
        if source.expected(vocabulary, i):
            origin.append(k + 1)
            break
    else:
        origin.append(None)

# The lowest nf band and the common flag of each entry, in the same order.
meta = []
with gzip.open(sys.argv[1], "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        priorities = [p.text for p in el.iter() if p.tag in ("ke_pri", "re_pri")]
        bands = [int(p[2:]) for p in priorities if p.startswith("nf")]
        meta.append((min(bands, default=None), any(p in COMMON for p in priorities)))
        el.clear()

assert len(meta) == len(origin), (len(meta), len(origin))


def report(name, indexes):
    """Print how many of the entries each source (or no source) covers."""
    counts = [0] * (len(files) + 2)
    for i in indexes:
        counts[-1 if origin[i] is None else origin[i]] += 1
    n = len(indexes)
    french = sum(counts[: len(files) + 1])
    parts = " | ".join(
        f"{label}: {100 * counts[k] / n:.1f}%"
        for k, label in enumerate(LABELS[: len(files) + 1])
    )
    print(f"{name}: {n} entries, French: {french} ({100 * french / n:.1f}%)")
    if files:
        print(f"  [{parts}]")
    print(f"  [english only: {100 * counts[-1] / n:.1f}%]")


all_entries = list(range(len(origin)))
report("all", all_entries)
report("common", [i for i in all_entries if meta[i][1]])
report("with an nf priority", [i for i in all_entries if meta[i][0]])

first = 1
for last in GROUPS:
    report(
        f"nf{first:02}-nf{last:02} "
        f"(ranks {(first - 1) * BAND_SIZE + 1}-{last * BAND_SIZE})",
        [i for i in all_entries if meta[i][0] and first <= meta[i][0] <= last],
    )
    first = last + 1

total_weight = sum(1 / ((band - 0.5) * BAND_SIZE) for band, _common in meta if band)
french_weight = sum(
    1 / ((band - 0.5) * BAND_SIZE)
    for i, (band, _common) in enumerate(meta)
    if band and origin[i] is not None
)
print(
    f"weighted by 1/rank, French from any source: {100 * french_weight / total_weight:.1f}%"
)

# What is left without French, by category and band, for the next steps.
left = [i for i in all_entries if origin[i] is None]
print()
print(f"left without French: {len(left)}")
for name, keep in (
    ("common", lambda common, nf: common),
    ("nf, not common", lambda common, nf: nf and not common),
    ("no nf priority, not common", lambda common, nf: not nf and not common),
):
    entries = [i for i in left if keep(meta[i][1], bool(meta[i][0]))]
    print(f"  {name}: {len(entries)}")
first = 1
for last in GROUPS:
    n = sum(1 for i in left if meta[i][0] and first <= meta[i][0] <= last)
    if n:
        print(f"  left nf{first:02}-nf{last:02}: {n}")
    first = last + 1
