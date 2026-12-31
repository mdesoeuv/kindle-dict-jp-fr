"""Definitions from another source than JMdict, for the vocabulary entries
that have no sense in the language of the dictionary.

The source is a file of definitions by Japanese word, extracted as they are
from the Wiktionary in that language (see tools/extract_wiktionnaire.py for
its columns). Nothing here writes or rewords a definition: this module only
decides which entries a definition belongs to. The words of the file are not
tied to JMdict entries, so the rules are strict:

- the entry has no sense in the language;
- the word is a spelling or a reading of that entry and of no other one;
- the part of speech of the page agrees with one of the entry's;
- the readings that the page of a Japanese word gives, if any, include one
  of the entry's.

The definitions of the page of the Japanese word (kind d) come before the
French words that give it as their translation (kind t), which are only
used when there are none. When several spellings of an entry have
definitions, those of one spelling are used: one with a page first, then one
in kanji, then the first in code point order.

The senses added have the source WIKTIONARY, and the output marks them (see
SOURCE_MARKS in dictionary.py); the English senses of the entry are shown
after them.
"""

from collections import Counter, namedtuple

from dictionary import VOCAB_ENTRY, WIKTIONARY, Sense, entry_pos
from kana import is_kana
from labels import wiktionary_tag_label

Definition = namedtuple("Definition", ["kind", "pos", "readings", "tags", "text"])

# The JMdict POS codes that each part of speech of the Wiktionary agrees
# with, besides exp (expression), which agrees with all of them.
POS_CODES = {
    "intj": ["int"],
    "conj": ["conj"],
    "phrase": [],
    "pron": ["pn", "n"],
    "suffix": ["suf", "n-suf", "aux", "aux-v", "aux-adj"],
    "prefix": ["pref", "n-pref"],
    "particle": ["prt"],
    "classifier": ["ctr"],
    "num": ["num"],
    "onomatopoeia": ["int"],
}


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def pos_agrees(pos, codes):
    """Whether a part of speech of the Wiktionary agrees with one of the
    JMdict POS codes of an entry."""
    for code in codes:
        if code == "exp" or code in POS_CODES.get(pos, []):
            return True
        if pos == "noun" and (code in ("n", "num") or code.startswith("n-")):
            return True
        # vs alone marks a noun that takes suru.
        if pos == "verb" and code.startswith("v") and code != "vs":
            return True
        if pos == "adj" and code.startswith("adj-"):
            return True
        if pos in ("adv", "onomatopoeia") and code.startswith("adv"):
            return True
    return False


def read_complement(path):
    """The definitions of each Japanese word of the file, in its order."""
    definitions = {}
    with open(path, encoding="UTF-8") as f:
        for line in f:
            word, kind, pos, readings, tags, text = line.rstrip("\n").split("\t")
            definitions.setdefault(word, []).append(
                Definition(
                    kind,
                    pos,
                    readings.split("|") if readings else [],
                    tags.split(",") if tags else [],
                    text,
                )
            )
    return definitions


def spellings(entry):
    return [kanji.keb for kanji in entry.kanjis] + [
        reading.reb for reading in entry.readings
    ]


def usable(definitions, entry):
    """The definitions of a word that agree with an entry: those of its
    page, or else the translations."""
    codes = entry_pos(entry.senses)
    readings = {hiragana(reading.reb) for reading in entry.readings}
    for kind in "dt":
        found = [
            definition
            for definition in definitions
            if definition.kind == kind
            and pos_agrees(definition.pos, codes)
            and (not definition.readings or readings & set(definition.readings))
        ]
        if found:
            return found
    return []


def add_complements(entries, path, lang):
    """Add the definitions of the file at path, as senses in lang, to the
    vocabulary entries with none. Returns how many entries have some."""
    definitions = read_complement(path)
    vocabulary = [entry for entry in entries if entry.entry_type == VOCAB_ENTRY]
    uses = Counter(spelling for entry in vocabulary for spelling in spellings(entry))
    count = 0
    for entry in vocabulary:
        if any(sense.lang == lang for sense in entry.senses):
            continue
        found = []
        for spelling in spellings(entry):
            if uses[spelling] == 1 and spelling in definitions:
                usable_here = usable(definitions[spelling], entry)
                if usable_here:
                    found.append(
                        (usable_here[0].kind != "d", is_kana(spelling), spelling)
                    )
        if not found:
            continue
        spelling = min(found)[2]
        for definition in usable(definitions[spelling], entry):
            tags = [wiktionary_tag_label(lang, tag) for tag in definition.tags]
            entry.senses.append(
                Sense([], [], [definition.text], tags, [], lang, WIKTIONARY)
            )
        count += 1
    return count
