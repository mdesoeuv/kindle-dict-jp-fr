"""Extract French definitions of Japanese words from the French Wiktionary.

Usage: python3 tools/extract_wiktionnaire.py raw-wiktextract-data.jsonl[.gz]
           > complements/wiktionnaire.fre.tsv

The input is the extract of the French Wiktionary that kaikki.org
publishes (https://kaikki.org/frwiktionary/raw-wiktextract-data.jsonl.gz),
or only its lines with "lang_code": "ja", which are the ones read here.

The output has one line per definition, with six columns separated by
tabs: the Japanese word, the kind of definition, the part of speech of the
page section (of the Japanese word, or of the French one), the readings
that the page gives (hiragana, separated by |), the register tags of the
sense (separated by commas) and the text. The kinds are:

- d: a sense of the page of the Japanese word. A word is kept only when it
  has a single page section (besides those of its characters), which is
  not a name or a form of another word, and each of whose senses has one
  gloss, none of them marked as missing or to be checked. The senses
  marked obsolete, dated or archaic are left out.
- t: a French word whose page gives the Japanese word as its translation,
  followed by the sense that the translation is for, in brackets, when the
  page names it. The French names, affixes and forms of other words are
  left out, and so are the translations marked obsolete, dated or still
  to be sorted by sense.

Nothing is reworded: the texts are those of the Wiktionary. Which of them
a dictionary shows depends on JMdict, and is decided at build time (see
complement.py).
"""

import gzip
import json
import re
import sys
from collections import defaultdict

# The sections of a Japanese word that describe a character, not a word.
CHARACTER_POS = {"character", "symbol"}
OUTDATED = {"obsolete", "dated", "archaic"}
# The tags of a sense that are shown (see WIKTIONARY_TAGS in labels.py).
REGISTERS = [
    "familiar",
    "colloquial",
    "slang",
    "vulgar",
    "pejorative",
    "literary",
    "poetic",
    "formal",
    "polite",
    "rare",
    "figuratively",
]
# The texts that say that a definition, or the sense of a translation, is
# missing or still has to be checked.
UNFINISHED = re.compile(
    r"manquante|\b[àaá] (trier|préciser|vérifier|compléter)", re.IGNORECASE
)
# The French parts of speech whose translations are kept.
FRENCH_POS = {
    "noun",
    "adj",
    "verb",
    "adv",
    "intj",
    "phrase",
    "conj",
    "onomatopoeia",
}


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def is_form(record):
    """Whether the section describes a form or a variant of another word."""
    tags = set(record.get("tags", []))
    for sense in record.get("senses", []):
        tags.update(sense.get("tags", []))
        if "form_of" in sense or "alt_of" in sense:
            return True
    return bool(tags & {"form-of", "alt-of"})


def readings(record):
    """The readings of the head of the section, without those of its
    conjugation table."""
    return sorted(
        {
            hiragana(form["form"])
            for form in record.get("forms", [])
            if "source" not in form
            and set(form.get("tags", [])) & {"hiragana", "katakana"}
        }
    )


def definitions(record):
    """The (tags, text) of the senses of a section, or None if the section
    can't be used as it is."""
    if record["pos"] == "name" or is_form(record):
        return None
    found = []
    for sense in record.get("senses", []):
        glosses = sense.get("glosses", [])
        if len(glosses) != 1 or UNFINISHED.search(glosses[0]):
            return None
        tags = sense.get("tags", [])
        if OUTDATED & set(tags):
            continue
        found.append(([tag for tag in REGISTERS if tag in tags], glosses[0]))
    return found or None


def clean(text):
    return " ".join(text.split())


if len(sys.argv) != 2:
    sys.exit(__doc__)
path = sys.argv[1]

sections = defaultdict(list)  # Japanese word -> its sections
translations = defaultdict(list)  # Japanese word -> (French POS, text)
with (gzip.open if path.endswith(".gz") else open)(path, "rt", encoding="utf-8") as f:
    for line in f:
        if '"ja"' not in line:
            continue
        record = json.loads(line)
        if record.get("lang_code") == "ja":
            if record["pos"] not in CHARACTER_POS:
                sections[record["word"]].append(record)
        elif record.get("lang_code") == "fr":
            if record["pos"] not in FRENCH_POS or is_form(record):
                continue
            for translation in record.get("translations", []):
                if translation.get("lang_code") != "ja" or not translation.get("word"):
                    continue
                if OUTDATED & set(translation.get("tags", [])):
                    continue
                if UNFINISHED.search(translation.get("sense", "")):
                    continue
                text = record["word"]
                if translation.get("sense"):
                    text += f" ({translation['sense']})"
                line = (record["pos"], clean(text))
                word = translation["word"].strip()
                if line not in translations[word]:
                    translations[word].append(line)

lines = []
for word, records in sections.items():
    if len(records) != 1:
        continue
    for tags, text in definitions(records[0]) or []:
        lines.append(
            (
                word,
                "d",
                records[0]["pos"],
                "|".join(readings(records[0])),
                ",".join(tags),
                text,
            )
        )
for word, texts in translations.items():
    lines.extend((word, "t", pos, "", "", text) for pos, text in texts)

# In the order of the words, and for each word in the order of the pages.
lines.sort(key=lambda line: line[:2])
for line in lines:
    print("\t".join(clean(column) for column in line))
