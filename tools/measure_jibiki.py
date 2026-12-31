"""Measure how many JMdict entries without French a Jibiki article would cover.

Usage: python3 tools/measure_jibiki.py JMdict.gz jibiki.fr_jpn_fra.xml.gz
          [complements/wiktionnaire.fre.tsv [complements/juge.fre.tsv
          [complements/traduction.fre.tsv]]]

Without the files of complements/, this counts the entries that have no
French sense in JMdict and that a Jibiki article with the same spelling
and reading covers.

With them, the same count for the entries that the current build leaves
without French, by category (common, nf priority without being common,
neither), with the number of English senses that a translation pass would
have to cover. The rules that give each entry its definitions are the ones
of fidelity.py, which checks the build, and the files apply in the order
of complement.py.

A one-off study script, not part of the build. The results are in
docs/etudes/jibiki.md.
"""

import gzip
import os
import random
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fidelity import Complement, Judged, Translated, read_jmdict

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

if len(sys.argv) not in (3, 4, 5, 6):
    sys.exit(__doc__)
jmdict, jibiki = sys.argv[1:3]
files = [
    kind(path) for kind, path in zip((Complement, Judged, Translated), sys.argv[3:])
]


def hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


# --- Jibiki
jib = defaultdict(list)  # (jpn, hira) -> list of french sense lists
n_art = n_fr = n_en_only = n_empty = 0
fr_sense_count = 0
gram_counter = Counter()
with gzip.open(jibiki, "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "article":
            continue
        n_art += 1
        fr, en = [], []
        for ts in el.iter("texte-sens"):
            t = text(ts)
            if not t:
                continue
            (en if ts.get("lang") == "eng" else fr).append(t)
        if fr:
            n_fr += 1
            fr_sense_count += len(fr)
        elif en:
            n_en_only += 1
        else:
            n_empty += 1
        gram = [text(g) for g in el.iter("gram") if text(g)]
        for g in gram[:1]:
            gram_counter[g] += 1
        if fr:
            for v in el.iter("vedette"):
                j = text(v.find("vedette-jpn"))
                h = hira(text(v.find("vedette-hiragana")))
                jib[(j, h)].append((fr, gram, el.get("id")))
        el.clear()

print(
    "jibiki articles:",
    n_art,
    "with french:",
    n_fr,
    "english only:",
    n_en_only,
    "no sense text:",
    n_empty,
)
print("french senses:", fr_sense_count)
print("distinct (jpn, kana) keys with french:", len(jib))
print("gram top:", gram_counter.most_common(15))

# --- The entries that the current build leaves without French.
left_by_build = None
if files:
    vocabulary = read_jmdict(jmdict, "fre")
    left_by_build = []
    for i, senses in enumerate(vocabulary.definitions):
        if senses["fre"]:
            left_by_build.append(False)
            continue
        for source in files:
            if source.expected(vocabulary, i):
                left_by_build.append(False)
                break
        else:
            left_by_build.append(True)

# --- JMdict
n = fre = 0
common = common_fre = 0
gain = gain_common = 0
gain_multi = 0  # jibiki key also matches another JMdict entry
key_to_entries = defaultdict(set)
# (seq, keys, is_common, has_fre, has_nf, english senses, english glosses)
entries = []
with gzip.open(jmdict, "rb") as f:
    for _ev, el in ET.iterparse(f, events=("end",)):
        if el.tag != "entry":
            continue
        seq = el.findtext("ent_seq")
        kebs = [k.text for k in el.iter("keb")]
        rebs = [r.text for r in el.iter("reb")]
        priorities = [p.text for p in el.iter() if p.tag in ("ke_pri", "re_pri")]
        is_common = any(p in ("news1", "ichi1", "spec1", "gai1") for p in priorities)
        has_fre = False
        eng = []
        n_eng = 0  # senses with English glosses
        for s in el.iter("sense"):
            has_eng = False
            for g in s.iter("gloss"):
                lang = g.get(XML_LANG, "eng")
                if lang == "fre":
                    has_fre = True
                elif lang == "eng":
                    eng.append(g.text or "")
                    has_eng = True
            n_eng += has_eng
        keys = set()
        if kebs:
            for k in kebs:
                for r in rebs:
                    keys.add((k, hira(r)))
        else:
            for r in rebs:
                keys.add((r, hira(r)))
                keys.add((hira(r), hira(r)))
        for k in keys:
            key_to_entries[k].add(seq)
        entries.append(
            (
                seq,
                keys,
                is_common,
                has_fre,
                any(p.startswith("nf") for p in priorities),
                n_eng,
                eng,
            )
        )
        el.clear()

assert left_by_build is None or len(left_by_build) == len(entries)

if left_by_build is None:
    samples = []
    for seq, keys, is_common, has_fre, _has_nf, _n_eng, eng in entries:
        n += 1
        common += is_common
        if has_fre:
            fre += 1
            common_fre += is_common
            continue
        # Sorted, so that the sample below is the same on every run.
        hit = sorted(k for k in keys if k in jib)
        if hit:
            gain += 1
            gain_common += is_common
            if any(len(key_to_entries[k]) > 1 for k in hit):
                gain_multi += 1
            samples.append((seq, hit[0], eng, jib[hit[0]]))

    print("jmdict entries:", n, "with fre:", fre)
    print(
        "entries WITHOUT fre matched by a jibiki french article (exact kanji+reading):",
        gain,
    )
    print(
        "  of which matched key is shared by several JMdict entries (homographs):",
        gain_multi,
    )
    print(f"coverage after: {fre + gain} = {100 * (fre + gain) / n:.1f}%")
    print(
        "common:",
        common,
        "fre:",
        common_fre,
        "gain:",
        gain_common,
        f"after: {100 * (common_fre + gain_common) / common:.1f}%",
    )

    random.seed(7)
    for seq, key, eng, arts in random.sample(samples, 25):
        print("-----", seq, key, "| EN:", "; ".join(eng[:6]))
        for fr, gram, aid in arts[:2]:
            print(
                "   FR:", " | ".join(fr[:6]), "  [gram:", ", ".join(gram[:2]), "]", aid
            )
else:
    # The three categories of the roadmap: the common words, the nf tail and
    # the rest.
    left = [i for i, e in enumerate(entries) if left_by_build[i]]
    print("entries the build leaves without French:", len(left))
    for name, keep in (
        ("common", lambda e: e[2]),
        ("nf, not common", lambda e: e[4] and not e[2]),
        ("no nf priority, not common", lambda e: not e[4] and not e[2]),
    ):
        indexes = [i for i in left if keep(entries[i])]
        hits = [i for i in indexes if any(k in jib for k in entries[i][1])]
        shared = sum(
            1
            for i in hits
            if any(len(key_to_entries[k]) > 1 for k in entries[i][1] if k in jib)
        )
        senses = sum(entries[i][5] for i in indexes)
        share = f" ({100 * len(hits) / len(indexes):.0f}%)" if indexes else ""
        print(
            f"  {name}: {len(indexes)} entries, {senses} english senses, "
            f"jibiki candidate: {len(hits)}{share}, "
            f"of which a key shared by several entries: {shared}"
        )
