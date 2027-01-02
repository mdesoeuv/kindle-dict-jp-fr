"""Prepare batches of French translations from the translation tables of
the Japanese and English Wiktionaries, for a model to judge.

Usage: python3 tools/judge_translations.py JMdict.gz
           complements/wiktionnaire.fre.tsv complements/juge.fre.tsv
           JAWIKTIONARY.jsonl.gz ENWIKTIONARY.jsonl.gz DIR
           [ENTRIES_PER_BATCH [SELECTION]]

The inputs are the extracts that kaikki.org publishes
(https://kaikki.org/jawiktionary/raw-wiktextract-data.jsonl.gz, and
https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz).
The entries of JMdict that the build still shows in English only (see
tools/judge_prepare.py and tools/judge_export.py) get these candidates;
SELECTION is common (the default), nf or list:FILE, as in
tools/judge_prepare.py:

- a: the French words that the page of the Japanese word, in the Japanese
  Wiktionary, gives as its translations;
- e: the French words that a page of the English Wiktionary gives as
  translations of an English word, for a sense that it also translates with
  the Japanese word. The French and the Japanese words are only tied by
  that English sense: the candidates given by the most pages come first.

The translations marked obsolete, archaic or dated are left out. A word of
a table is a candidate for an entry when it is one of its spellings in
kanji (with the reading that the table gives, if any), or one of its
readings, for an entry with no kanji or usually written in kana, or when
the page gives one of its spellings in kanji.

This writes DIR/batches and DIR/keys, like tools/judge_prepare.py, for the
same instructions (tools/judge_prompt.md) and for tools/judge_collect.py.
Nothing is reworded: a candidate is the French word as the table has it.

A one-off script, not part of the build.
"""

import gzip
import json
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from lot import LIST, read_list

from fidelity import Complement, Judged, read_entities, read_entries, read_jmdict

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
COMMON = ("news1", "ichi1", "spec1", "gai1")
# The elements of a sense whose codes are shown to the judge.
CODES = ("pos", "field", "misc", "dial")
SKIPPED_TAGS = {"obsolete", "archaic", "dated"}
MAX_CANDIDATES = 8
CONTROL_EVERY = 12

if len(sys.argv) not in (7, 8, 9):
    sys.exit(__doc__)
jmdict_path, complement_path, judged_path, ja_path, en_path, directory = sys.argv[1:7]
batch_size = int(sys.argv[7]) if len(sys.argv) > 7 else 60
selection = sys.argv[8] if len(sys.argv) > 8 else "common"
listed = {}
if selection.startswith(LIST):
    listed = read_list(selection)
elif selection not in ("common", "nf"):
    sys.exit(__doc__)


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def is_kana(text):
    return all("ぁ" <= c <= "ヿ" for c in text)


def squeeze(text):
    return " ".join(text.split())


def in_language(translations, code):
    """The words of the translations in a language, without the dated ones."""
    return [
        (squeeze(translation["word"]), translation.get("alt", ""))
        for translation in translations
        if (translation.get("lang_code") or translation.get("code")) == code
        and translation.get("word")
        and not SKIPPED_TAGS & set(translation.get("tags", ()))
    ]


# For each Japanese word of a table: the French words, by the kanji forms
# (a) or the reading (e) that the page gives, with the number of pages.
tables = {"a": defaultdict(Counter), "e": defaultdict(Counter)}
with gzip.open(ja_path, "rt", encoding="UTF-8") as f:
    for line in f:
        if '"fr"' not in line:
            continue
        page = json.loads(line)
        if page.get("lang_code") != "ja":
            continue
        forms = "|".join(
            form["form"]
            for form in page.get("forms", ())
            if "kanji" in form.get("tags", ())
        )
        translations = list(page.get("translations", ()))
        for sense in page.get("senses", ()):
            translations.extend(sense.get("translations", ()))
        for french, _alt in in_language(translations, "fr"):
            tables["a"][page["word"]][forms, french] += 1
with gzip.open(en_path, "rt", encoding="UTF-8") as f:
    for line in f:
        if '"ja"' not in line or '"fr"' not in line:
            continue
        page = json.loads(line)
        # The translations of one sense: those of a sense of the page, or
        # those of the page with the same sense text.
        groups = defaultdict(list)
        for translation in page.get("translations", ()):
            groups[translation.get("sense")].append(translation)
        for number, sense in enumerate(page.get("senses", ())):
            groups[number].extend(sense.get("translations", ()))
        for translations in groups.values():
            for japanese, alt in in_language(translations, "ja"):
                for french, _alt in in_language(translations, "fr"):
                    tables["e"][japanese][hiragana(alt), french] += 1

complement = Complement(complement_path)
judged = Judged(judged_path)
vocabulary = read_jmdict(jmdict_path, "fre")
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
    if (
        vocabulary.definitions[i]["fre"]
        or complement.expected(vocabulary, i)
        or judged.expected(vocabulary, i)
    ):
        continue
    kebs = vocabulary.spellings[i]["keb"]
    rebs = vocabulary.spellings[i]["reb"]
    readings = {hiragana(reb) for reb in rebs}
    in_kana = not kebs or any(
        entities.get(misc.text) == "uk" for misc in entry.iter("misc")
    )
    candidates = []
    for source in "ae":
        found = Counter()
        for word in dict.fromkeys([*kebs, *rebs, *readings]):
            for (given, french), count in tables[source].get(word, {}).items():
                if is_kana(word):
                    # given is the kanji forms of the page, or nothing.
                    agrees = set(given.split("|")) & set(kebs) or in_kana
                else:
                    agrees = source == "a" or not given or given in readings
                if agrees:
                    found[french] += count
        candidates.extend((source, french) for french, _count in found.most_common())
    kept = []
    for source, french in candidates:
        if french not in [text for _source, text in kept]:
            kept.append((source, french))
    if not kept:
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
        (
            listed.get(seq, min(bands, default=99)),
            i,
            seq,
            head,
            senses,
            kept[:MAX_CANDIDATES],
        )
    )

entries.sort(key=lambda entry: entry[:2])
generator = random.Random(2028)
# The texts that the controls are taken from.
pool = [(entry[2], text) for entry in entries for _source, text in entry[5]]

for name in ("batches", "keys"):
    os.makedirs(os.path.join(directory, name), exist_ok=True)
counts = Counter()
number = 0
for start in range(0, len(entries), batch_size):
    number = start // batch_size + 1
    lines, keys = [], []
    for position, (_band, _i, seq, head, senses, candidates) in enumerate(
        entries[start : start + batch_size], start
    ):
        listed = list(candidates)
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

print(
    f"{len(entries)} entries in {number} batches: {counts['a']} candidates from "
    f"the Japanese Wiktionary, {counts['e']} from the English one, "
    f"{counts['x']} controls"
)
