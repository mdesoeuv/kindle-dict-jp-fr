"""Check the definitions of a built dictionary against its sources.

Usage: python3 fidelity.py [--lang CODE] [--jmdict FILE] [--jmnedict FILE]
                           [--rejected FILE] [--complement FILE]
                           [--judged FILE] [--translated FILE]
                           [--english fallback|partial|always] [-o DIR]
                           [jmdict|jmnedict|combined ...]

Every entry of the entry-*.html files must be one of the source, with the
same definitions, in the same order:

- a JMdict entry with senses in the language: all of them, without a mark,
  followed by all of its English senses, marked [en], or by none. With
  --english, the option that the dictionary was built with, it must be the
  one that the option asks for: none (fallback), all of them (always), or
  all of them only if the entry has more of them than senses in the
  language (partial);
- a JMdict entry with English senses only: all of them, marked [en] (without
  a mark in an English dictionary). With --complement, the file of
  definitions from the Wiktionary that the dictionary was built with, the
  entry has first the definitions that the rules of complement.py give it,
  all of them, marked [wikt], and no other entry has any. After such
  definitions, the English senses are all there or, with --english
  fallback, none of them is (without --english, either). Those rules are
  written again here, from their description. With --judged, the file of
  judged definitions that the dictionary was built with, an entry that the
  Wiktionary gives nothing has instead the definitions of that file for its
  ent_seq, all of them, each with the mark of its source, [jibiki] or
  [wikt], if its English senses have the digest of the file and one of the
  definitions is for its first English sense. With --translated, the file
  of translations by a model that the dictionary was built with, an entry
  that neither file gives anything has instead the translations of that
  file for its ent_seq, in the order of the senses, marked [ia], under the
  same two conditions;
- a JMnedict entry: all of its translations, without a mark.

With --rejected, the file of wrong glosses that the dictionary was built
with, the senses of JMdict in the language are, above, those without the
glosses of that file for the ent_seq, if the English senses have the digest
of the file; a sense with no other gloss is not there. A gloss of the file
that is shown, or another one that is missing, makes the entry match nothing.

The texts are compared up to white space, which the generator strips from
the ends of each gloss and the minifier squeezes. The tags in italics and the notes between 《》 are
not definitions, and are not checked.

The sources are read here with ElementTree, not with the parser of
jmdict.py, so that a mistake in the generator is not repeated in its check.

Prints the number of entries of each kind and the entries that match no
source entry; the exit status is 1 if there are any. A name can have the
same spellings and text as a word: an entry of the output that matches both
counts as the one that no other entry has matched yet, the word first.
"""

import argparse
import glob
import gzip
import hashlib
import html
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from dictionary import ENGLISH_MARK, JIBIKI, MODEL, SOURCE_MARKS, WIKTIONARY

WIKTIONARY_MARK = SOURCE_MARKS[WIKTIONARY]
# The marks of the sources of the file of judged definitions.
JUDGED_MARKS = {
    "j": SOURCE_MARKS[JIBIKI],
    "w": WIKTIONARY_MARK,
    "a": WIKTIONARY_MARK,
    "e": WIKTIONARY_MARK,
}

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

ENTRY = re.compile(r"<idx:entry\b[^>]*>(.*?)</idx:entry>", re.DOTALL)
ITEM = re.compile(r"<li>(.*?)</li>", re.DOTALL)
# The minifier removes the quotes it can.
ORTH = re.compile(r'<idx:orth value=(?:"([^"]*)"|([^\s>]+))')
TAGS = re.compile(r"^<i>.*?</i>", re.DOTALL)

# The kinds of entries, besides the language of the dictionary.
ENGLISH = "eng"
NAMES = "names"
COMPLEMENTED = "complemented"
JUDGED = "judged"
TRANSLATED = "translated"
# The keys of the POS codes and of the ent_seq of an entry of JMdict, next
# to its senses by language.
POS = "pos"
SEQ = "seq"

ENTITY = re.compile(r'<!ENTITY\s+(\S+)\s+"([^"]*)">')
KANA = re.compile("[\u3041-\u3096\u30a1-\u30fc]*")
TO_HIRAGANA = {code: code - 0x60 for code in range(0x30A1, 0x30F7)}

# The JMdict POS codes that agree with each part of speech of the
# Wiktionary, as a pattern for the whole code. exp agrees with all of them.
POS_PATTERNS = {
    "noun": "n|n-.*|num",
    "verb": "v(?!s$).*",
    "adj": "adj-.*",
    "adv": "adv.*",
    "onomatopoeia": "adv.*|int",
    "intj": "int",
    "conj": "conj",
    "pron": "pn|n",
    "suffix": "suf|n-suf|aux|aux-v|aux-adj",
    "prefix": "pref|n-pref",
    "particle": "prt",
    "classifier": "ctr",
    "num": "num",
}

# How many of the entries that match nothing are printed.
MAX_SHOWN = 20


def squeeze(text):
    return " ".join(text.split())


def join(glosses):
    return "; ".join(squeeze(gloss.text or "") for gloss in glosses)


def english_hash(senses):
    """The digest that the files tied to JMdict entries have, for the
    English senses of an entry, each joined."""
    return hashlib.sha1("\n".join(senses).encode("UTF-8")).hexdigest()[:8]


def read_rejected(path):
    """The lines of a file of wrong glosses (see tools/reject.py): the
    ent_seq, the digest of the English senses and the gloss of each."""
    with open(path, encoding="UTF-8") as f:
        return {tuple(line.split("\t")[:3]) for line in f}


class Source:
    """The definitions of the entries of a source file, the entries that
    each spelling or reading belongs to, and the entries that an entry of
    the output has matched."""

    def __init__(self):
        self.definitions = []
        self.spellings = []
        self.index = defaultdict(list)
        self.matched = set()

    def add(self, entry, definitions):
        spellings = {"keb": [], "reb": []}
        for element in entry.iter():
            if element.tag in spellings:
                self.index[element.text].append(len(self.definitions))
                spellings[element.tag].append(element.text)
        self.definitions.append(definitions)
        self.spellings.append(spellings)

    def candidates(self, orths):
        """The entries that have all of orths: their numbers and definitions."""
        common = None
        for orth in orths:
            found = set(self.index.get(orth, ()))
            common = found if common is None else common & found
        return [(i, self.definitions[i]) for i in sorted(common or ())]


def read_entries(path):
    with gzip.open(path, "rb") as f:
        for _event, element in ET.iterparse(f):
            if element.tag == "entry":
                yield element
                element.clear()


def read_entities(path):
    """The names of the entities that the DTD of a source file declares, by
    their text. ElementTree gives the text of a POS, not its code."""
    names = {}
    with gzip.open(path, "rt", encoding="UTF-8") as f:
        for line in f:
            if line.startswith("<JMdict"):
                break
            for name, text in ENTITY.findall(line):
                names[text] = name
    return names


def read_jmdict(path, lang, rejected=frozenset()):
    """For each entry, the text of its senses in lang, without the glosses
    of rejected, and in English, and its POS codes."""
    source = Source()
    entities = read_entities(path)
    for entry in read_entries(path):
        senses = {lang: [], ENGLISH: []}
        seq = entry.findtext("ent_seq")
        in_lang = []
        for sense in entry.iter("sense"):
            glosses = defaultdict(list)
            for gloss in sense.iter("gloss"):
                glosses[gloss.get(XML_LANG, ENGLISH)].append(gloss)
            if glosses[ENGLISH]:
                senses[ENGLISH].append(join(glosses[ENGLISH]))
            in_lang.append(glosses[lang])
        if lang != ENGLISH:
            digest = english_hash(senses[ENGLISH])
            for glosses_in_lang in in_lang:
                shown = [
                    gloss
                    for gloss in glosses_in_lang
                    if (seq, digest, squeeze(gloss.text or "")) not in rejected
                ]
                if shown:
                    senses[lang].append(join(shown))
        senses[POS] = {entities.get(pos.text, pos.text) for pos in entry.iter("pos")}
        senses[SEQ] = seq
        source.add(entry, senses)
    return source


class Complement:
    """The definitions of a file of the Wiktionary (see
    tools/extract_wiktionnaire.py), and the ones that an entry of JMdict
    with no sense in the language must show."""

    def __init__(self, path):
        self.lines = defaultdict(list)
        with open(path, encoding="UTF-8") as f:
            for line in f:
                word, *columns = line.rstrip("\n").split("\t")
                self.lines[word].append(columns)

    def expected(self, vocabulary, i):
        codes = vocabulary.definitions[i][POS]
        kebs = vocabulary.spellings[i]["keb"]
        rebs = vocabulary.spellings[i]["reb"]
        readings = {reb.translate(TO_HIRAGANA) for reb in rebs}
        best = None
        for spelling in kebs + rebs:
            if set(vocabulary.index[spelling]) != {i}:
                continue
            # The definitions of the page of the word, or else the French
            # words that it translates.
            for wanted in "dt":
                texts = [
                    text
                    for kind, pos, given, _tags, text in self.lines.get(spelling, ())
                    if kind == wanted
                    and any(
                        code == "exp"
                        or re.fullmatch(POS_PATTERNS.get(pos, "(?!)"), code)
                        for code in codes
                    )
                    and (not given or readings & set(given.split("|")))
                ]
                if texts:
                    # A page first, then a spelling in kanji.
                    order = (wanted, bool(KANA.fullmatch(spelling)), spelling)
                    if best is None or order < best[0]:
                        best = (order, texts)
                    break
        return [squeeze(text) for text in best[1]] if best else []


class Judged:
    """The definitions of a file of judged definitions (see
    tools/judge_export.py), and the ones that an entry of JMdict with no
    sense in the language must show, with their marks."""

    def __init__(self, path):
        self.lines = defaultdict(list)
        with open(path, encoding="UTF-8") as f:
            for line in f:
                seq, *columns = line.rstrip("\n").split("\t")
                self.lines[seq].append(columns)

    def expected(self, vocabulary, i):
        senses = vocabulary.definitions[i]
        digest = english_hash(senses[ENGLISH])
        lines = [
            (source, numbers.split(","), text)
            for judged, source, numbers, text in self.lines.get(senses[SEQ], ())
            if judged == digest
        ]
        if not any("1" in numbers for _source, numbers, _text in lines):
            return []
        return [
            (JUDGED_MARKS[source], squeeze(text)) for source, _numbers, text in lines
        ]


class Translated(Judged):
    """The translations of a file of translations by a model (see
    tools/translate.py), and the ones that an entry of JMdict with no sense
    in the language must show, with their mark."""

    def expected(self, vocabulary, i):
        senses = vocabulary.definitions[i]
        digest = english_hash(senses[ENGLISH])
        lines = sorted(
            (int(number), text)
            for translated, number, text in self.lines.get(senses[SEQ], ())
            if translated == digest
        )
        if not lines or lines[0][0] != 1:
            return []
        return [(SOURCE_MARKS[MODEL], squeeze(text)) for _number, text in lines]


def read_jmnedict(path):
    """For each entry, the text of its translations."""
    source = Source()
    for entry in read_entries(path):
        translations = [join(trans.iter("trans_det")) for trans in entry.iter("trans")]
        source.add(entry, translations)
    return source


def read_output(paths, lang):
    """For each entry of the entry files: its spellings and readings, and
    the definitions without a mark, with the mark of English and with
    that of another source (for these, the mark and the text)."""
    for path in paths:
        with open(path, encoding="UTF-8") as f:
            content = f.read()
        for entry in ENTRY.findall(content):
            orths = [html.unescape(a or b) for a, b in ORTH.findall(entry)]
            unmarked = []
            marked = []
            added = []
            for item in ITEM.findall(entry):
                item = item.strip()
                found = None
                if lang != ENGLISH:
                    for mark in (ENGLISH_MARK, *SOURCE_MARKS.values()):
                        if item.startswith(mark):
                            item = item[len(mark) :].lstrip()
                            found = mark
                text = squeeze(html.unescape(TAGS.sub("", item).split("<br>")[0]))
                if found is None:
                    unmarked.append(text)
                elif found == ENGLISH_MARK:
                    marked.append(text)
                else:
                    added.append((found, text))
            yield orths, unmarked, marked, added


def english_agrees(marked, senses, lang, english):
    """Whether marked, the English senses shown after all of the senses in
    lang of an entry, are those that the option --english asks for; either
    all of them or none if it isn't known."""
    if lang == ENGLISH:
        return not marked
    if english is None:
        return marked in ([], senses[ENGLISH])
    shown = english == "always" or (
        english == "partial" and len(senses[ENGLISH]) > len(senses[lang])
    )
    return marked == (senses[ENGLISH] if shown else [])


def matches(
    orths,
    unmarked,
    marked,
    added,
    lang,
    vocabulary,
    names,
    complement,
    judged,
    translated,
    english,
):
    """The entries of the sources that an entry of the output can be, with
    the same definitions: for each, its kind (lang, ENGLISH, COMPLEMENTED,
    JUDGED, TRANSLATED or NAMES), its source and its number there."""
    if vocabulary:
        for i, senses in vocabulary.candidates(orths):
            if senses[lang]:
                if (
                    not added
                    and unmarked == senses[lang]
                    and english_agrees(marked, senses, lang, english)
                ):
                    yield lang, vocabulary, i
            elif not unmarked:
                kind = COMPLEMENTED
                expected = [
                    (WIKTIONARY_MARK, text)
                    for text in (
                        complement.expected(vocabulary, i) if complement else []
                    )
                ]
                if not expected and judged:
                    kind = JUDGED
                    expected = judged.expected(vocabulary, i)
                if not expected and translated:
                    kind = TRANSLATED
                    expected = translated.expected(vocabulary, i)
                if added != expected:
                    continue
                if not added:
                    if marked and marked == senses[ENGLISH]:
                        yield ENGLISH, vocabulary, i
                elif (marked == senses[ENGLISH] and english != "fallback") or (
                    not marked and english in (None, "fallback")
                ):
                    yield kind, vocabulary, i
    if names and unmarked and not marked and not added:
        for i, translations in names.candidates(orths):
            if unmarked == translations:
                yield NAMES, names, i


def check(
    paths,
    lang,
    vocabulary,
    names,
    complement=None,
    judged=None,
    translated=None,
    english=None,
):
    """The number of entries of each kind in the entry files, and the
    entries that match no entry of the sources."""
    counts = Counter()
    deviations = []
    for orths, unmarked, marked, added in read_output(paths, lang):
        found = list(
            matches(
                orths,
                unmarked,
                marked,
                added,
                lang,
                vocabulary,
                names,
                complement,
                judged,
                translated,
                english,
            )
        )
        if not found:
            deviations.append((orths, unmarked, marked, added))
            continue
        # The first one that no other entry has matched, or else the first.
        kind, source, i = next(
            (match for match in found if match[2] not in match[1].matched), found[0]
        )
        source.matched.add(i)
        counts[kind] += 1
    return counts, deviations


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check the definitions of a built dictionary against its sources."
    )
    parser.add_argument(
        "dictionaries",
        nargs="*",
        choices=["jmdict", "jmnedict", "combined", []],
        default=[],
        help="the dictionaries to check (default: combined)",
    )
    parser.add_argument(
        "--lang", default="eng", help="the --lang the dictionaries were built with"
    )
    parser.add_argument(
        "--jmdict", help="the JMdict file (default: as for jmdict.py --lang)"
    )
    parser.add_argument("--jmnedict", default="JMnedict.xml.gz")
    parser.add_argument(
        "--rejected",
        help="the --rejected the dictionaries were built with, if any",
    )
    parser.add_argument(
        "--complement",
        help="the --complement the dictionaries were built with, if any",
    )
    parser.add_argument(
        "--judged",
        help="the --judged the dictionaries were built with, if any",
    )
    parser.add_argument(
        "--translated",
        help="the --translated the dictionaries were built with, if any",
    )
    parser.add_argument(
        "--english",
        choices=["fallback", "partial", "always"],
        help="the --english the dictionaries were built with (default: any)",
    )
    parser.add_argument(
        "-o", "--output-dir", default=".", help="where the entry-*.html files are"
    )
    args = parser.parse_args(argv)
    dictionaries = args.dictionaries or ["combined"]
    if args.jmdict is None:
        args.jmdict = "JMdict_e.gz" if args.lang == ENGLISH else "JMdict.gz"

    vocabulary = names = None
    if set(dictionaries) & {"jmdict", "combined"}:
        sys.stderr.write(f"Reading {args.jmdict}...\n")
        rejected = read_rejected(args.rejected) if args.rejected else frozenset()
        vocabulary = read_jmdict(args.jmdict, args.lang, rejected)
    if set(dictionaries) & {"jmnedict", "combined"}:
        sys.stderr.write(f"Reading {args.jmnedict}...\n")
        names = read_jmnedict(args.jmnedict)

    complement = Complement(args.complement) if args.complement else None
    judged = Judged(args.judged) if args.judged else None
    translated = Translated(args.translated) if args.translated else None

    failed = False
    for dictionary in dictionaries:
        paths = sorted(
            glob.glob(os.path.join(args.output_dir, f"entry-{dictionary}-*.html"))
        )
        if not paths:
            sys.exit(f"{dictionary}: no entry files in {args.output_dir}")
        counts, deviations = check(
            paths,
            args.lang,
            vocabulary if dictionary != "jmnedict" else None,
            names if dictionary != "jmdict" else None,
            complement,
            judged,
            translated,
            args.english,
        )
        kinds = [f"{counts[args.lang]} entries in {args.lang}"]
        if args.lang != ENGLISH:
            kinds.append(f"{counts[ENGLISH]} in English, marked {ENGLISH_MARK}")
        if complement:
            kinds.append(
                f"{counts[COMPLEMENTED]} with definitions from the Wiktionary "
                f"too, marked {WIKTIONARY_MARK}"
            )
        if judged:
            kinds.append(
                f"{counts[JUDGED]} with judged definitions too, marked with "
                "their source"
            )
        if translated:
            kinds.append(
                f"{counts[TRANSLATED]} with translations by a model too, "
                f"marked {SOURCE_MARKS[MODEL]}"
            )
        kinds.append(f"{counts[NAMES]} names")
        print(
            f"{dictionary}: {', '.join(kinds)}; "
            f"{len(deviations)} entries that match no source entry"
        )
        for orths, unmarked, marked, added in deviations[:MAX_SHOWN]:
            print(f"  {';'.join(orths)}: {unmarked} {added} {ENGLISH_MARK} {marked}")
        if len(deviations) > MAX_SHOWN:
            print(f"  ... and {len(deviations) - MAX_SHOWN} more")
        failed = failed or bool(deviations)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
