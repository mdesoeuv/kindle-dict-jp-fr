"""Measure how many JMdict entries without French the French Wiktionary would cover.

Usage: python3 tools/measure_wiktionnaire.py JMdict.gz kaikki.org-dictionary-Japonais.jsonl

A one-off study script, not part of the build. The results are in
docs/etudes/wiktionnaire.md.
"""

import gzip
import json
import random
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

if len(sys.argv) != 3:
    sys.exit(__doc__)
jmdict, kaikki = sys.argv[1], sys.argv[2]


def hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def is_kana(s):
    return bool(s) and all("ぁ" <= c <= "ヿ" or c == "ー" for c in s)


pos = Counter()
sense_tags = Counter()
wk = defaultdict(list)  # word -> list of (pos, glosses, readings)
n = n_gloss = 0
with open(kaikki, encoding="utf-8") as f:
    for line in f:
        e = json.loads(line)
        n += 1
        pos[(e.get("pos"), e.get("pos_title"))] += 1
        glosses = []
        formof = False
        for s in e.get("senses", []):
            sense_tags.update(s.get("tags", []))
            if "form_of" in s or "alt_of" in s:
                formof = True
            glosses.extend(s.get("glosses", []))
        if not glosses:
            continue
        n_gloss += 1
        readings = set()
        for form in e.get("forms", []):
            if is_kana(form.get("form", "")):
                readings.add(hira(form["form"]))
            for k in ("hiragana", "ruby"):
                if k in form:
                    readings.add(str(form[k]))
        wk[e["word"]].append(
            (e.get("pos"), glosses, readings, formof, e.get("tags", []))
        )

print(
    "kaikki lines:",
    n,
    "with glosses:",
    n_gloss,
    "distinct words with glosses:",
    len(wk),
)
print("pos:", pos.most_common(40))
print("sense tags:", sense_tags.most_common(25))

# --- JMdict
word_to_entries = defaultdict(set)
entries = []
with gzip.open(jmdict, "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        seq = el.findtext("ent_seq")
        kebs = [k.text for k in el.iter("keb")]
        rebs = [r.text for r in el.iter("reb")]
        is_common = any(
            p.text in ("news1", "ichi1", "spec1", "gai1")
            for p in el.iter()
            if p.tag in ("ke_pri", "re_pri")
        )
        has_fre = False
        eng = []
        for g in el.iter("gloss"):
            lang = g.get(XML_LANG, "eng")
            if lang == "fre":
                has_fre = True
            elif lang == "eng":
                eng.append(g.text or "")
        words = kebs if kebs else rebs
        for w in words:
            word_to_entries[w].add(seq)
        entries.append((seq, words, {hira(r) for r in rebs}, is_common, has_fre, eng))
        el.clear()

SKIP_POS = {"character", "symbol"}
tot = fre = common = common_fre = 0
gain = gain_common = 0
gain_unique = gain_unique_common = 0
gain_reading = gain_reading_common = 0
already = 0
samples = []
for seq, words, rebs, is_common, has_fre, eng in entries:
    tot += 1
    common += is_common
    hits = []
    for w in words:
        for p, glosses, readings, formof, tags in wk.get(w, []):
            if p in SKIP_POS or formof:
                continue
            hits.append((w, p, glosses, readings))
    if has_fre:
        fre += 1
        common_fre += is_common
        already += bool(hits)
        continue
    if not hits:
        continue
    gain += 1
    gain_common += is_common
    unique = any(len(word_to_entries[w]) == 1 for w, *_ in hits)
    reading_ok = any(r & rebs for *_, r in hits)
    if unique:
        gain_unique += 1
        gain_unique_common += is_common
    if reading_ok or unique:
        gain_reading += 1
        gain_reading_common += is_common
    samples.append((seq, eng, hits, unique, reading_ok, is_common))

print("jmdict:", tot, "fre:", fre, "common:", common, "common fre:", common_fre)
print("entries with fre that also exist in wiktionnaire:", already)
print("gain (headword match, any):", gain, "common:", gain_common)
print(
    "gain (headword maps to a single JMdict entry):",
    gain_unique,
    "common:",
    gain_unique_common,
)
print(
    "gain (single entry OR reading confirmed):",
    gain_reading,
    "common:",
    gain_reading_common,
)
print(
    f"coverage after (single entry): {100 * (fre + gain_unique) / tot:.1f}%  common: {100 * (common_fre + gain_unique_common) / common:.1f}%"
)
print(
    f"coverage after (single entry or reading): {100 * (fre + gain_reading) / tot:.1f}%  common: {100 * (common_fre + gain_reading_common) / common:.1f}%"
)
print(
    f"coverage after (any): {100 * (fre + gain) / tot:.1f}%  common: {100 * (common_fre + gain_common) / common:.1f}%"
)

random.seed(11)
for seq, eng, hits, unique, reading_ok, is_common in random.sample(samples, 30):
    print(
        "-----",
        seq,
        "common" if is_common else "",
        "unique" if unique else "AMBIG",
        "reading" if reading_ok else "",
        "| EN:",
        "; ".join(eng[:5]),
    )
    for w, p, glosses, readings in hits[:3]:
        print("   FR:", w, p, sorted(readings)[:2], "→", " | ".join(glosses[:4])[:300])
