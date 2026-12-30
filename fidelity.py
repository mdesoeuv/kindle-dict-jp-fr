"""Check the definitions of a built dictionary against its sources.

Usage: python3 fidelity.py [--lang CODE] [--jmdict FILE] [--jmnedict FILE]
                           [-o DIR] [jmdict|jmnedict|combined ...]

Every entry of the entry-*.html files must be one of the source, with the
same definitions, in the same order:

- a JMdict entry with senses in the language: all of them, without a mark,
  followed by all of its English senses, marked [en], or by none;
- a JMdict entry with English senses only: all of them, marked [en] (without
  a mark in an English dictionary);
- a JMnedict entry: all of its translations, without a mark.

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
import html
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from dictionary import ENGLISH_MARK

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

ENTRY = re.compile(r"<idx:entry\b[^>]*>(.*?)</idx:entry>", re.DOTALL)
ITEM = re.compile(r"<li>(.*?)</li>", re.DOTALL)
# The minifier removes the quotes it can.
ORTH = re.compile(r'<idx:orth value=(?:"([^"]*)"|([^\s>]+))')
TAGS = re.compile(r"^<i>.*?</i>", re.DOTALL)

# The kinds of entries, besides the language of the dictionary.
ENGLISH = "eng"
NAMES = "names"

# How many of the entries that match nothing are printed.
MAX_SHOWN = 20


def squeeze(text):
    return " ".join(text.split())


def join(glosses):
    return "; ".join(squeeze(gloss.text or "") for gloss in glosses)


class Source:
    """The definitions of the entries of a source file, the entries that
    each spelling or reading belongs to, and the entries that an entry of
    the output has matched."""

    def __init__(self):
        self.definitions = []
        self.index = defaultdict(list)
        self.matched = set()

    def add(self, entry, definitions):
        for element in entry.iter():
            if element.tag in ("keb", "reb"):
                self.index[element.text].append(len(self.definitions))
        self.definitions.append(definitions)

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


def read_jmdict(path, lang):
    """For each entry, the text of its senses in lang and in English."""
    source = Source()
    for entry in read_entries(path):
        senses = {lang: [], ENGLISH: []}
        for sense in entry.iter("sense"):
            glosses = defaultdict(list)
            for gloss in sense.iter("gloss"):
                glosses[gloss.get(XML_LANG, ENGLISH)].append(gloss)
            for language, texts in senses.items():
                if glosses[language]:
                    texts.append(join(glosses[language]))
        source.add(entry, senses)
    return source


def read_jmnedict(path):
    """For each entry, the text of its translations."""
    source = Source()
    for entry in read_entries(path):
        translations = [join(trans.iter("trans_det")) for trans in entry.iter("trans")]
        source.add(entry, translations)
    return source


def read_output(paths, lang):
    """For each entry of the entry files: its spellings and readings, and
    the definitions without a mark and with one."""
    for path in paths:
        with open(path, encoding="UTF-8") as f:
            content = f.read()
        for entry in ENTRY.findall(content):
            orths = [html.unescape(a or b) for a, b in ORTH.findall(entry)]
            unmarked = []
            marked = []
            for item in ITEM.findall(entry):
                item = item.strip()
                texts = unmarked
                if lang != ENGLISH and item.startswith(ENGLISH_MARK):
                    item = item[len(ENGLISH_MARK) :].lstrip()
                    texts = marked
                item = TAGS.sub("", item).split("<br>")[0]
                texts.append(squeeze(html.unescape(item)))
            yield orths, unmarked, marked


def matches(orths, unmarked, marked, lang, vocabulary, names):
    """The entries of the sources that an entry of the output can be, with
    the same definitions: for each, its kind (lang, ENGLISH or NAMES), its
    source and its number there."""
    if vocabulary:
        for i, senses in vocabulary.candidates(orths):
            if senses[lang]:
                if unmarked == senses[lang] and (
                    not marked or (lang != ENGLISH and marked == senses[ENGLISH])
                ):
                    yield lang, vocabulary, i
            elif not unmarked and marked and marked == senses[ENGLISH]:
                yield ENGLISH, vocabulary, i
    if names and unmarked and not marked:
        for i, translations in names.candidates(orths):
            if unmarked == translations:
                yield NAMES, names, i


def check(paths, lang, vocabulary, names):
    """The number of entries of each kind in the entry files, and the
    entries that match no entry of the sources."""
    counts = Counter()
    deviations = []
    for orths, unmarked, marked in read_output(paths, lang):
        found = list(matches(orths, unmarked, marked, lang, vocabulary, names))
        if not found:
            deviations.append((orths, unmarked, marked))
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
        "-o", "--output-dir", default=".", help="where the entry-*.html files are"
    )
    args = parser.parse_args(argv)
    dictionaries = args.dictionaries or ["combined"]
    if args.jmdict is None:
        args.jmdict = "JMdict_e.gz" if args.lang == ENGLISH else "JMdict.gz"

    vocabulary = names = None
    if set(dictionaries) & {"jmdict", "combined"}:
        sys.stderr.write(f"Reading {args.jmdict}...\n")
        vocabulary = read_jmdict(args.jmdict, args.lang)
    if set(dictionaries) & {"jmnedict", "combined"}:
        sys.stderr.write(f"Reading {args.jmnedict}...\n")
        names = read_jmnedict(args.jmnedict)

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
        )
        kinds = [f"{counts[args.lang]} entries in {args.lang}"]
        if args.lang != ENGLISH:
            kinds.append(f"{counts[ENGLISH]} in English, marked {ENGLISH_MARK}")
        kinds.append(f"{counts[NAMES]} names")
        print(
            f"{dictionary}: {', '.join(kinds)}; "
            f"{len(deviations)} entries that match no source entry"
        )
        for orths, unmarked, marked in deviations[:MAX_SHOWN]:
            print(f"  {';'.join(orths)}: {unmarked} {ENGLISH_MARK} {marked}")
        if len(deviations) > MAX_SHOWN:
            print(f"  ... and {len(deviations) - MAX_SHOWN} more")
        failed = failed or bool(deviations)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
