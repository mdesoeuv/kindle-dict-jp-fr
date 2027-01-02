"""Prepare the batches of French definitions that a model judges.

Usage: python3 tools/judge_prepare.py JMdict.gz complements/wiktionnaire.fre.tsv
           jibiki.fr_jpn_fra.xml.gz DIR [ENTRIES_PER_BATCH [SELECTION]]

SELECTION picks the entries of JMdict that have no French definition, from
JMdict or from the Wiktionary (complement.py), and that get candidates:
definitions that people wrote, from sources that are too unreliable to be
used as they are. A model then accepts or rejects each candidate against
the English senses of the entry (see tools/judge_prompt.md); it never
writes or rewords a definition. The candidates are:

- j: the senses of the Jibiki articles (https://jibiki.fr, CC0) with a
  spelling and a reading of the entry. Many come from a dictionary of 1940,
  digitised with character recognition.
- w: the lines of the Wiktionary file for a spelling of the entry (or for a
  reading, if the entry has no kanji) that the rules of complement.py
  refuse: the word belongs to several entries, or the part of speech or
  the reading does not agree.

This writes, in DIR:

- batches/NNN.txt: what the judge reads. The entries are in frequency order
  (the nf priorities, then the others), so the first batches matter most.
- keys/NNN.tsv: for each candidate of the batch, its number, the ent_seq of
  the entry, the source (j, w, or x for a control), and its text. The judge
  does not see this file.

SELECTION is one of:

- common (the default): the entries with a common priority (news1, ichi1,
  spec1 or gai1), the tier of December 2026.
- nf: the entries with an nf priority but no common one, the tail of the
  newspaper frequency ranks, the tier of the roadmap.
- a file of rejected glosses (complements/rejets.fre.tsv): the common
  entries whose French glosses of JMdict are all left out by that file.
- list:FILE: the entries whose ent_seq is in the first column of FILE (a
  lot of tools/lot.py), whatever their priority, in the order of the file.

The controls (x) are candidates of another entry, taken at random with a
fixed seed, one for every CONTROL_EVERY entries: a judge must reject them,
and tools/judge_collect.py reports the ones that it accepts.

A one-off script, not part of the build.
"""

import gzip
import os
import random
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from lot import LIST, read_list

from fidelity import (
    Complement,
    read_entities,
    read_entries,
    read_jmdict,
    read_rejected,
)

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
COMMON = ("news1", "ichi1", "spec1", "gai1")
# The elements of a sense whose codes are shown to the judge.
CODES = ("pos", "field", "misc", "dial")
MAX_JIBIKI = 10
MAX_WIKTIONARY = 6
CONTROL_EVERY = 12

if len(sys.argv) not in (5, 6, 7):
    sys.exit(__doc__)
jmdict_path, complement_path, jibiki_path, directory = sys.argv[1:5]
batch_size = int(sys.argv[5]) if len(sys.argv) > 5 else 60
selection = sys.argv[6] if len(sys.argv) > 6 else "common"
rejected = frozenset()
listed = {}
if selection.startswith(LIST):
    listed = read_list(selection)
elif selection not in ("common", "nf"):
    if not os.path.isfile(selection):
        sys.exit(__doc__)
    rejected = read_rejected(selection)


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def squeeze(text):
    return " ".join(text.split())


def text_of(element):
    return squeeze("".join(element.itertext())) if element is not None else ""


def add(texts, text, limit):
    if text and text not in texts and len(texts) < limit:
        texts.append(text)


# The French senses of the Jibiki articles, by (spelling, reading).
jibiki = defaultdict(list)
with gzip.open(jibiki_path, "rb") as f:
    for _event, article in ET.iterparse(f):
        if article.tag != "article":
            continue
        senses = [
            text_of(sense)
            for sense in article.iter("texte-sens")
            if sense.get("lang") != "eng"
        ]
        if any(senses):
            for head in article.iter("vedette"):
                key = (
                    text_of(head.find("vedette-jpn")),
                    hiragana(text_of(head.find("vedette-hiragana"))),
                )
                jibiki[key].extend(senses)
        article.clear()

complement = Complement(complement_path)
vocabulary = read_jmdict(jmdict_path, "fre", rejected)
entities = read_entities(jmdict_path)

entries = []  # (band, number, seq, head, English senses, candidates)
for i, entry in enumerate(read_entries(jmdict_path)):
    priorities = [p.text for p in entry.iter() if p.tag in ("ke_pri", "re_pri")]
    bands = [int(p[2:]) for p in priorities if p.startswith("nf")]
    seq = entry.findtext("ent_seq")
    if listed:
        if seq not in listed:
            continue
    elif selection == "nf":
        # The nf tail: a frequency priority, but not a common word.
        if not bands or any(p in COMMON for p in priorities):
            continue
    elif not any(p in COMMON for p in priorities):
        continue
    if vocabulary.definitions[i]["fre"] or complement.expected(vocabulary, i):
        continue
    if rejected and not any(g.get(XML_LANG) == "fre" for g in entry.iter("gloss")):
        continue
    kebs = vocabulary.spellings[i]["keb"]
    rebs = vocabulary.spellings[i]["reb"]
    candidates = {"j": [], "w": []}
    for spelling in kebs or [*rebs, *map(hiragana, rebs)]:
        for reb in rebs:
            for text in jibiki.get((spelling, hiragana(reb)), ()):
                add(candidates["j"], text, MAX_JIBIKI)
    for spelling in kebs or rebs:
        for _kind, _pos, _readings, _tags, text in complement.lines.get(spelling, ()):
            add(candidates["w"], squeeze(text), MAX_WIKTIONARY)
    if not candidates["j"] and not candidates["w"]:
        continue
    senses = []
    for sense in entry.iter("sense"):
        glosses = [
            gloss.text
            for gloss in sense.iter("gloss")
            if gloss.get(XML_LANG, "eng") == "eng" and gloss.text
        ]
        if glosses:
            codes = [
                entities.get(code.text, code.text)
                for code in sense
                if code.tag in CODES
            ]
            notes = [f"《{note.text}》" for note in sense.iter("s_inf")]
            senses.append(
                " ".join(
                    part
                    for part in (
                        f"[{', '.join(codes)}]" if codes else "",
                        "; ".join(glosses),
                        *notes,
                    )
                    if part
                )
            )
    head = "; ".join(kebs) + (
        "【" + "; ".join(rebs) + "】" if kebs else "; ".join(rebs)
    )
    entries.append(
        (listed.get(seq, min(bands, default=99)), i, seq, head, senses, candidates)
    )

entries.sort(key=lambda entry: entry[:2])
generator = random.Random(2026)
# The texts that the controls are taken from.
pool = [(entry[2], text) for entry in entries for text in entry[5]["j"]]

for name in ("batches", "keys"):
    os.makedirs(os.path.join(directory, name), exist_ok=True)
counts = defaultdict(int)
for start in range(0, len(entries), batch_size):
    number = start // batch_size + 1
    lines, keys = [], []
    for position, (_band, _i, seq, head, senses, candidates) in enumerate(
        entries[start : start + batch_size], start
    ):
        listed = [(source, text) for source in "jw" for text in candidates[source]]
        if position % CONTROL_EVERY == 0:
            other, text = generator.choice(pool)
            if other != seq and text not in [shown for _source, shown in listed]:
                listed.insert(generator.randrange(len(listed) + 1), ("x", text))
        lines.append(f"# {head}")
        lines.extend(f"E{n} {sense}" for n, sense in enumerate(senses, 1))
        for source, text in listed:
            identifier = f"c{len(keys) + 1:03}"
            lines.append(f"{identifier} {text}")
            keys.append((identifier, seq, source, text))
            counts[source] += 1
        lines.append("")
    with open(
        os.path.join(directory, "batches", f"{number:03}.txt"), "w", encoding="UTF-8"
    ) as f:
        f.write("\n".join(lines))
    with open(
        os.path.join(directory, "keys", f"{number:03}.tsv"), "w", encoding="UTF-8"
    ) as f:
        f.writelines("\t".join(key) + "\n" for key in keys)

if not entries:
    sys.exit("no entry with candidates")
print(
    f"{len(entries)} entries in {number} batches: {counts['j']} candidates from "
    f"Jibiki, {counts['w']} from the Wiktionary, {counts['x']} controls"
)
