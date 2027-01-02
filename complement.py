"""Definitions from another source than JMdict, for the vocabulary entries
that have no sense in the language of the dictionary, and the glosses of
JMdict that are left out because they are wrong (remove_rejected, at the end).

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

A second file has the definitions that a model, used as a judge, accepted
for an entry of JMdict against its English senses (see
tools/judge_export.py for its columns, and tools/judge_prompt.md for what
the judge was asked). They come from Jibiki and from the Wiktionaries (the
French one, and the translation tables of the Japanese and English ones),
as they are, and are tied to their entry by its ent_seq. An entry that still
has no sense in the language gets all of its definitions when:

- its English senses are those that the judge read (english_digest);
- one of the definitions covers its first English sense, which is the main
  one: a definition of a secondary sense alone would mislead.

Their source is JIBIKI or WIKTIONARY.

add_translated adds, to the entries that are still left, the translations
of their English senses that a model wrote and another one accepted (see
tools/translate.py): the only definitions that don't come from a source as
they are. Each is the translation of one English sense, and an entry gets
them, in the order of the senses, under the same two conditions. Their
source is MODEL.

remove_rejected comes before all of these: it leaves out the glosses of
JMdict in the language that two models, reading separately, found wrong (see
tools/reject.py). An entry that has no other gloss in the language is then
one with no sense in it, for the rules above. The file ties each gloss to
the English senses that the models read, by their digest: once JMdict
changes them, or the gloss, the line has no effect.
"""

import hashlib
from collections import Counter, defaultdict, namedtuple

from dictionary import JIBIKI, MODEL, VOCAB_ENTRY, WIKTIONARY, Sense, entry_pos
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


# The sources of the file of judged definitions: Jibiki, and the French,
# Japanese and English Wiktionaries.
JUDGED_SOURCES = {"j": JIBIKI, "w": WIKTIONARY, "a": WIKTIONARY, "e": WIKTIONARY}


def english_digest(senses):
    """A digest of the English senses of an entry, each given as the list
    of its glosses."""
    text = "\n".join(
        "; ".join(" ".join(gloss.split()) for gloss in glosses)
        for glosses in senses
        if glosses
    )
    return hashlib.sha1(text.encode("UTF-8")).hexdigest()[:8]


def count_outdated(entries, path):
    """The number of entries of the file at path (judged definitions,
    translations or rejected glosses) that it has no effect on any more
    because JMdict has changed them: those with other English senses now,
    and those that are gone."""
    digests = defaultdict(set)
    with open(path, encoding="UTF-8") as f:
        for line in f:
            seq, digest = line.split("\t")[:2]
            digests[seq].add(digest)
    changed = 0
    for entry in entries:
        if entry.entry_type != VOCAB_ENTRY or entry.seq not in digests:
            continue
        digest = english_digest(
            [sense.gloss for sense in entry.senses if sense.lang == "eng"]
        )
        changed += digest not in digests.pop(entry.seq)
    return changed, len(digests)


def add_judged(entries, path, lang):
    """Add the definitions of the file at path, as senses in lang, to the
    vocabulary entries with none. Returns how many entries have some."""
    judged = defaultdict(list)
    with open(path, encoding="UTF-8") as f:
        for line in f:
            seq, digest, source, numbers, text = line.rstrip("\n").split("\t")
            judged[seq].append((digest, source, numbers.split(","), text))
    count = 0
    for entry in entries:
        if entry.entry_type != VOCAB_ENTRY or entry.seq not in judged:
            continue
        if any(sense.lang == lang for sense in entry.senses):
            continue
        digest = english_digest(
            [sense.gloss for sense in entry.senses if sense.lang == "eng"]
        )
        found = [line for line in judged[entry.seq] if line[0] == digest]
        if not any("1" in numbers for _digest, _source, numbers, _text in found):
            continue
        for _digest, source, _numbers, text in found:
            entry.senses.append(
                Sense([], [], [text], [], [], lang, JUDGED_SOURCES[source])
            )
        count += 1
    return count


def add_translated(entries, path, lang):
    """Add the translations of the file at path, as senses in lang, to the
    vocabulary entries with none. Returns how many entries have some."""
    translated = defaultdict(list)
    with open(path, encoding="UTF-8") as f:
        for line in f:
            seq, digest, number, text = line.rstrip("\n").split("\t")
            translated[seq].append((digest, int(number), text))
    count = 0
    for entry in entries:
        if entry.entry_type != VOCAB_ENTRY or entry.seq not in translated:
            continue
        if any(sense.lang == lang for sense in entry.senses):
            continue
        digest = english_digest(
            [sense.gloss for sense in entry.senses if sense.lang == "eng"]
        )
        found = sorted(
            (number, text)
            for given, number, text in translated[entry.seq]
            if given == digest
        )
        if not found or found[0][0] != 1:
            continue
        for _number, text in found:
            entry.senses.append(Sense([], [], [text], [], [], lang, MODEL))
        count += 1
    return count


def remove_rejected(entries, path, lang):
    """Leave out the glosses of the file at path from the senses in lang of
    the vocabulary entries, and the senses that have no other gloss.
    Returns how many entries have lost some, and how many of these have no
    sense in lang any more."""
    rejected = defaultdict(set)
    with open(path, encoding="UTF-8") as f:
        for line in f:
            seq, digest, gloss, _reason = line.rstrip("\n").split("\t")
            rejected[seq, digest].add(gloss)
    numbers = {seq for seq, _digest in rejected}
    count = emptied = 0
    for entry in entries:
        if entry.entry_type != VOCAB_ENTRY or entry.seq not in numbers:
            continue
        digest = english_digest(
            [sense.gloss for sense in entry.senses if sense.lang == "eng"]
        )
        wrong = rejected.get((entry.seq, digest), set())
        senses = []
        for sense in entry.senses:
            if sense.lang == lang:
                sense = sense._replace(
                    gloss=[g for g in sense.gloss if " ".join(g.split()) not in wrong]
                )
            if sense.gloss:
                senses.append(sense)
        if senses != entry.senses:
            entry.senses = senses
            count += 1
            emptied += not any(sense.lang == lang for sense in senses)
    return count, emptied
