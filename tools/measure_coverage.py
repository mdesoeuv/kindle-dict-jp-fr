"""Measure the French coverage of JMdict and count the JMnedict names.

Usage: python3 tools/measure_coverage.py JMdict.gz JMnedict.xml.gz

A one-off study script, not part of the build. The results are in
docs/sources-de-donnees.md.
"""

import gzip
import sys
import xml.etree.ElementTree as ET
from collections import Counter

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

if len(sys.argv) != 3:
    sys.exit(__doc__)
jmdict, jmnedict = sys.argv[1], sys.argv[2]

n = 0
with_fre = 0
with_eng = 0
common = 0
common_fre = 0
langs = Counter()
mixed_sense = 0  # senses with glosses in more than one language
fre_sense_with_pos = 0
fre_senses = 0
created = None
samples = []

with gzip.open(jmdict, "rb") as f:
    for line in f:
        if b"created:" in line:
            created = line.decode().strip()
            break

with gzip.open(jmdict, "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        n += 1
        is_common = any(
            p.text in ("news1", "ichi1", "spec1", "gai1")
            for p in el.iter()
            if p.tag in ("ke_pri", "re_pri")
        )
        entry_langs = set()
        for sense in el.findall("sense"):
            sl = {g.get(XML_LANG, "eng") for g in sense.findall("gloss")}
            if len(sl) > 1:
                mixed_sense += 1
            entry_langs |= sl
            if "fre" in sl:
                fre_senses += 1
                if sense.find("pos") is not None:
                    fre_sense_with_pos += 1
        for lang in entry_langs:
            langs[lang] += 1
        if "eng" in entry_langs:
            with_eng += 1
        if "fre" in entry_langs:
            with_fre += 1
            if len(samples) < 3:
                samples.append(ET.tostring(el, encoding="unicode")[:1500])
        if is_common:
            common += 1
            if "fre" in entry_langs:
                common_fre += 1
        el.clear()

print("created:", created)
print("entries:", n)
print("with eng:", with_eng)
print("with fre:", with_fre, f"{100 * with_fre / n:.1f}%")
print(
    "common entries:",
    common,
    "with fre:",
    common_fre,
    f"{100 * common_fre / common:.1f}%",
)
print("langs:", langs.most_common())
print("senses mixing languages:", mixed_sense)
print("fre senses:", fre_senses, "with pos:", fre_sense_with_pos)
for s in samples[:2]:
    print("-----")
    print(s)

names = 0
types = Counter()
with gzip.open(jmnedict, "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        names += 1
        for t in el.iter("name_type"):
            types[t.text] += 1
        el.clear()
print("jmnedict entries:", names)
print("name types:", types.most_common())
