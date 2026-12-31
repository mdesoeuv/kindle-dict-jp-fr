"""Measure the French coverage of JMdict by frequency band.

Usage: python3 tools/measure_frequency.py JMdict.gz [complement.tsv]

JMdict marks the 24,000 most frequent words of a newspaper corpus with the
priorities nf01 (the first 500) to nf48 (the last 500). This prints the
share of the entries of each group of bands that have a French sense, and
an estimate of the share of the words met in a text: each entry weighs
1/rank (Zipf's law), with the middle of its band as its rank. The estimate
depends on that law, and leaves out the words with no nf priority.

With a file of definitions from the Wiktionary
(complements/wiktionnaire.fre.tsv), it also counts the entries with no
French sense that the build gives a definition from that file, by the rules
of complement.py as fidelity.py checks them.

A one-off study script, not part of the build. The results are in
docs/etudes/frequence.md.
"""

import gzip
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fidelity import Complement, read_jmdict

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
BAND_SIZE = 500
# The last band of each group of the table.
GROUPS = [2, 4, 8, 12, 24, 48]
COMMON = ("news1", "ichi1", "spec1", "gai1")

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)

# The entries with a definition from the complement, by their number in the
# file.
complemented = set()
if len(sys.argv) == 3:
    complement = Complement(sys.argv[2])
    vocabulary = read_jmdict(sys.argv[1], "fre")
    complemented = {
        i
        for i, senses in enumerate(vocabulary.definitions)
        if not senses["fre"] and complement.expected(vocabulary, i)
    }


def share(part, whole):
    return f"{part} ({100 * part / whole:.1f}%)"


def report(name, entries):
    """Print how many of the (has a French sense, has a complement) have
    each."""
    fre = sum(fre for fre, _added in entries)
    added = sum(added for _fre, added in entries)
    line = f"{name}: {len(entries)} entries, with fre: {share(fre, len(entries))}"
    if complemented:
        line += f", with the complement: {share(added, len(entries))}"
        line += f", with either: {share(fre + added, len(entries))}"
    print(line)


entries = []  # (lowest band or None, common, has a French sense, has a complement)
with gzip.open(sys.argv[1], "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        priorities = [p.text for p in el.iter() if p.tag in ("ke_pri", "re_pri")]
        bands = [int(p[2:]) for p in priorities if p.startswith("nf")]
        entries.append(
            (
                min(bands, default=None),
                any(p in COMMON for p in priorities),
                any(g.get(XML_LANG) == "fre" for g in el.iter("gloss")),
                len(entries) in complemented,
            )
        )
        el.clear()

report("all", [entry[2:] for entry in entries])
report("common", [entry[2:] for entry in entries if entry[1]])
report("with an nf priority", [entry[2:] for entry in entries if entry[0]])

first = 1
for last in GROUPS:
    report(
        f"nf{first:02}-nf{last:02} "
        f"(ranks {(first - 1) * BAND_SIZE + 1}-{last * BAND_SIZE})",
        [entry[2:] for entry in entries if entry[0] and first <= entry[0] <= last],
    )
    first = last + 1

total_weight = fre_weight = either_weight = 0.0
for band, _common, fre, added in entries:
    if band:
        weight = 1 / ((band - 0.5) * BAND_SIZE)
        total_weight += weight
        fre_weight += weight * fre
        either_weight += weight * (fre or added)
print(f"weighted by 1/rank, with fre: {100 * fre_weight / total_weight:.1f}%")
if complemented:
    print(f"weighted by 1/rank, with either: {100 * either_weight / total_weight:.1f}%")
