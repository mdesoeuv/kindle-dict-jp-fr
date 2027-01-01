#
# Copyright 2014-2017 Jose Fonseca
# All Rights Reserved.
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#


import hashlib
import os
from collections import namedtuple
from datetime import date as Date
from html import escape

import htmlmin

from cover import createCover
from kana import is_kana
from labels import OUT_LANGUAGE, TAG_SEPARATOR
from pronunciation import format_pronunciations

NAME_ENTRY, VOCAB_ENTRY = range(2)
NAME_INDEX, VOCAB_INDEX = range(2)

Ortho = namedtuple("Ortho", ["value", "rank", "inflgrps"])

Kanji = namedtuple("Kanji", ["keb", "rank"])


class Reading:
    def __init__(self, reb, rank, re_restr, pronunciation):
        self.reb = reb
        self.rank = rank
        self.re_restr = re_restr
        self.pronunciation = pronunciation


# lang is the language of the glosses, as a JMdict xml:lang code (one per
# sense). source is None for a sense of JMdict or JMnedict, or the source of
# a sense added from elsewhere (see complement.py).
Sense = namedtuple(
    "Sense",
    ["pos", "dial", "gloss", "misc", "s_inf", "lang", "source"],
    defaults=["eng", None],
)


# The mark before an English sense, in a dictionary in another language.
ENGLISH_MARK = "[en]"

# The sources of the senses that don't come from JMdict, and the mark
# before each of their senses. MODEL is a translation of an English sense
# by a model: the only senses that are not taken from a source as they are.
WIKTIONARY = "wikt"
JIBIKI = "jibiki"
MODEL = "ia"
SOURCE_MARKS = {WIKTIONARY: "[wikt]", JIBIKI: "[jibiki]", MODEL: "[ia]"}


def entry_pos(senses):
    """The POS of the English senses (the others have none), each once, in
    order of first appearance (a set's order would change from run to run,
    and with it the order of the inflection groups in the output)."""
    posses = {}
    for sense in senses:
        if sense.lang == "eng":
            for pos in sense.pos:
                posses[pos] = None
    return list(posses)


def shared_notes(senses):
    """The dialects and usage notes that all the English senses have, in
    the order of the first one. The senses in another language have none,
    and are not aligned with the English ones: only a note on every
    English sense is sure to apply to them."""
    english = [sense for sense in senses if sense.lang == "eng"]
    if not english:
        return []
    return [
        note
        for note in english[0].dial + english[0].misc
        if all(note in sense.dial + sense.misc for sense in english)
    ]


def select_senses(senses, lang, english="fallback"):
    """The senses to show in a dictionary in lang: those in lang, or the
    English ones if there are none. The English senses also come after those
    in lang if there are fewer of these, as some meanings are then probably
    missing (english="partial"), or in all entries (english="always"), but
    not with english="fallback", the default. Those in lang that come from
    another source aren't aligned with JMdict: the English senses come
    after them in both other modes."""
    if lang == "eng":
        return senses
    in_lang = [sense for sense in senses if sense.lang == lang]
    in_english = [sense for sense in senses if sense.lang == "eng"]
    if (
        not in_lang
        or english == "always"
        or (
            english == "partial"
            and (
                len(in_lang) < len(in_english) or any(sense.source for sense in in_lang)
            )
        )
    ):
        return in_lang + in_english
    return in_lang


def language_coverage(entries, lang):
    """How many of the entries have senses in lang, and how many have none,
    and so show their English senses."""
    in_lang = sum(
        any(sense.lang == lang for sense in entry.senses) for entry in entries
    )
    return in_lang, len(entries) - in_lang


class Sentence:
    def __init__(self, english, japanese, good_sentence):
        self.english = english
        self.japanese = japanese
        self.good_sentence = good_sentence


class Entry:
    def __init__(
        self, senses, orthos, kanjis, readings, sentences=None, entry_type=VOCAB_ENTRY
    ):
        self.senses = senses
        self.orthos = orthos
        self.kanjis = kanjis
        self.readings = readings
        self.readings.sort(key=lambda reading: reading.rank)
        self.kanjis.sort(key=lambda kanji: kanji.rank)
        self.orthos.sort(key=lambda ortho: ortho.rank)
        if sentences == None:
            self.sentences = []
        else:
            self.sentences = sentences

        self.entry_type = entry_type
        # The ent_seq of a JMdict entry.
        self.seq = None

        self.headword = self._headword()
        self.section = self._section()

    def _headword(self):
        # Return the first hira/kata-kana word
        for ortho in self.orthos:
            reading = ortho.value
            reading = reading.removeprefix("っ")
            if is_kana(reading[:2]):
                return reading

        # Fallback to the first reading
        return self.orthos[0].value

    def _section(self):
        # Return the first syllable of the headword

        headword = self.headword

        initial = headword[0]
        if len(headword) > 1 and headword[1] in "ゃャゅュょョァィゥェォ":
            initial += headword[1]

        return initial


def write_index_header(stream):
    stream.write("<!DOCTYPE html>\n")
    stream.write("<html>\n")
    stream.write("<head>\n")
    stream.write(
        '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>\n'
    )
    stream.write('<link rel="stylesheet" type="text/css" href="style.css"/>\n')
    stream.write("</head>\n")
    stream.write(
        '<body topmargin="0" bottommargin="0" leftmargin="0" rightmargin="0">\n'
    )
    stream.write("<mbp:frameset>\n")


def write_index_footer(stream):
    stream.write("<mbp:pagebreak/>\n")
    stream.write("</mbp:frameset>\n")
    stream.write("</body>\n")
    stream.write("</html>\n")


def sort_function(entry):
    if len(entry.kanjis) > 0:
        k_rank = entry.kanjis[0].rank
    else:
        k_rank = 100
    if len(entry.readings) > 0:
        r_rank = entry.readings[0].rank
    else:
        r_rank = 100
    rank = min(k_rank, r_rank)
    if entry.entry_type == VOCAB_ENTRY:
        return f"1-{rank}-{entry.headword}"
    else:
        return f"2-{rank}-{entry.headword}"


def write_index(
    entries,
    dictionary_name,
    title,
    stream,
    respect_re_restr=True,
    default_index=VOCAB_INDEX,
    add_entry_info=True,
    output_dir=".",
    date=None,
    cover_name=None,
    lang="eng",
    english="fallback",
    frontmatter=None,
    cover_title=None,
    names_last=False,
):
    # With names_last, the names go in files of their own, after all those
    # of the vocabulary: in files shared by initial kana, a name sorts
    # before a word of a later kana with the same spelling.
    # http://www.mobipocket.com/dev/article.asp?basefolder=prcgen&file=indexing.htm
    # http://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf
    # http://www.klokan.cz/projects/stardict-lingea/tab2opf.py

    # Sort entries alphabetically
    entries.sort(key=sort_function)

    tag_separator = TAG_SEPARATOR.get(lang, ",")

    prev_section = None
    dictionary_file_name = dictionary_name.replace(" ", "_")

    stream = None

    sections = []
    section_streams = {}

    for entry in entries:
        section = entry.section
        if names_last and entry.entry_type == NAME_ENTRY:
            section = f"n-{section}"

        if section != prev_section:
            try:
                stream = section_streams[section]
            except KeyError:
                sections.append(section)
                filename = os.path.join(
                    output_dir, f"entry-{dictionary_file_name}-{section}.html"
                )
                # Closed after the last entry, below.
                stream = open(filename, "wt", encoding="UTF-8")  # noqa: SIM115
                section_streams[section] = stream
                write_index_header(stream)

            prev_section = section

        # scriptable="yes" is needed, otherwise the results are cut off or results after the actual result are also dsiplayed
        if default_index != None:
            if entry.entry_type == VOCAB_ENTRY:
                stream.write('<idx:entry name="v" scriptable="yes">\n')
            elif entry.entry_type == NAME_ENTRY:
                stream.write('<idx:entry name="n" scriptable="yes">\n')
            else:
                print(f"Not implemented entry type: {entry.entry_type}")
        else:
            stream.write('<idx:entry scriptable="yes">\n')

        assert entry.readings
        if respect_re_restr:
            special_readings = {}
            readings = []
            for reading in entry.readings:
                if reading.re_restr:
                    if not reading.re_restr in special_readings:
                        special_readings[reading.re_restr] = []
                    special_readings[reading.re_restr].append(reading)
                readings.append(format_pronunciations(reading))
            label = ";".join(readings)
            if entry.kanjis:
                label += (
                    "【"
                    + ";".join(
                        [escape(kanji.keb, quote=False) for kanji in entry.kanjis]
                    )
                    + "】"
                )

            stream.write(f"<p><b>{label}</b></p>\n")

            if len(special_readings.keys()) > 0:
                for kanji, kanji_readings in special_readings.items():
                    label = ""
                    readings = []
                    for reading in kanji_readings:
                        readings.append(format_pronunciations(reading))
                    label = ";".join(readings)
                    label += "【" + escape(kanji, quote=False) + "】"
                    stream.write(f"<p><b>{label}</b></p>\n")
        else:
            label = ";".join([reading.reb for reading in entry.readings])
            if entry.kanjis:
                label += "【" + ";".join([kanji.keb for kanji in entry.kanjis]) + "】"

        assert entry.senses

        # In another language than English, the English senses of the
        # vocabulary are marked. The names are in English only, so they
        # stay as they are.
        senses = entry.senses
        mark_english = lang != "eng" and entry.entry_type == VOCAB_ENTRY
        head_pos = []
        if mark_english:
            senses = select_senses(senses, lang, english)
            # The senses in lang have no POS and no notes: show those of
            # the English senses once, on the first sense. After the
            # senses of another source, the English ones have their own,
            # when they are shown.
            if senses[0].lang == lang and (
                not senses[0].source or senses[-1].lang == lang
            ):
                head_pos = entry_pos(entry.senses) + shared_notes(entry.senses)

        if len(senses) > 0:
            stream.write(" <ul>\n")
            for i, sense in enumerate(senses):
                stream.write("   <li>")
                if mark_english and sense.lang == "eng":
                    stream.write(f"{ENGLISH_MARK} ")
                if sense.source:
                    stream.write(f"{SOURCE_MARKS[sense.source]} ")
                tags = sense.pos + sense.dial + sense.misc
                if i == 0:
                    tags = head_pos + tags
                if tags:
                    stream.write(f"      <i>{escape(tag_separator.join(tags))}</i>\n")
                stream.write(f"      {escape('; '.join(sense.gloss), quote=False)}")
                if len(sense.s_inf) > 0 and add_entry_info:
                    stream.write("<br>\n")
                    stream.write(
                        f"      《{escape('; '.join(sense.s_inf), quote=True)}》"
                    )
                stream.write("    </li>\n")
            stream.write(" </ul>\n")

        if entry.entry_type == VOCAB_ENTRY and len(entry.sentences) > 0:
            stream.write("<div class=ex>\n")
            stream.write(" <b>Examples:</b>\n")
            entry.sentences.sort(
                reverse=True, key=lambda sentence: sentence.good_sentence
            )
            for sentence in entry.sentences:
                stream.write(' <div class="sen">\n')
                stream.write(f"  <span>{sentence.japanese}</span>\n")
                stream.write("  <br>\n")
                stream.write(f"  <span>{sentence.english}</span>\n")
                stream.write(" </div>\n")
            stream.write("</div>\n")

        for ortho in entry.orthos:
            stream.write(f' <idx:orth value="{escape(ortho.value, quote=True)}"')
            if ortho.inflgrps:
                stream.write(">\n")
                for inflgrp in list(ortho.inflgrps.values()):
                    assert inflgrp
                    stream.write("  <idx:infl>\n")
                    iforms = list(inflgrp)
                    iforms.sort()
                    stream.writelines(
                        f'   <idx:iform value="{escape(iform, quote=True)}"/>\n'
                        for iform in iforms
                    )
                    stream.write("  </idx:infl>\n")
                stream.write(" </idx:orth>\n")
            else:
                stream.write("/>\n")

        stream.write("</idx:entry>\n")

        stream.write("<hr/>\n")

    for stream in list(section_streams.values()):
        write_index_footer(stream)
        stream.close()

    # create cover
    createCover(
        cover_name or dictionary_name,
        cover_title or title,
        dictionary_file_name,
        768,
        1024,
        output_dir,
    )

    # minify html
    minifier = htmlmin.Minifier(remove_empty_space=True)
    for i in range(len(sections)):
        section = sections[i]
        with open(
            os.path.join(output_dir, f"entry-{dictionary_file_name}-{section}.html"),
            "r+",
            encoding="UTF-8",
        ) as f:
            content = f.read()
            content = minifier.minify(content)
            f.seek(0)
            f.write(content)
            f.truncate()

    # The date of the source data, in YYYY-MM-DD form, or else today's.
    if date is None:
        date = Date.today().isoformat()

    # Unique to the dictionary and the date of its data, and the same on
    # every build of the same data.
    uid = hashlib.sha256(f"{title}\n{date}".encode()).hexdigest()[:16]

    # Write the OPF
    with open(
        os.path.join(output_dir, f"{dictionary_file_name}.opf"), "wt", encoding="UTF-8"
    ) as stream:
        stream.write('<?xml version="1.0" encoding="utf-8"?>\n')
        stream.write('<package unique-identifier="uid">\n')
        stream.write("  <metadata>\n")
        stream.write(
            '    <dc-metadata xmlns:dc="http://purl.org/metadata/dublin_core">\n'
        )
        stream.write(f'      <dc:Identifier id="uid">{uid}</dc:Identifier>\n')
        stream.write(f"      <dc:Title><h2>{title}</h2></dc:Title>\n")
        stream.write("      <dc:Language>ja</dc:Language>\n")
        stream.write(
            "      <dc:Creator>Electronic Dictionary Research &amp; Development Group</dc:Creator>\n"
        )
        stream.write(f"      <dc:Date>{date}</dc:Date>\n")
        stream.write(
            "      <dc:Copyrights>2013 Electronic Dictionary Research &amp; Development Group</dc:Copyrights>\n"
        )
        stream.write("    </dc-metadata>\n")
        stream.write("    <x-metadata>\n")
        stream.write('      <output encoding="UTF-8" flatten-dynamic-dir="yes"/>\n')
        stream.write("      <DictionaryInLanguage>ja</DictionaryInLanguage>\n")
        stream.write(
            f"      <DictionaryOutLanguage>{OUT_LANGUAGE[lang]}</DictionaryOutLanguage>\n"
        )
        # The index that opens first on lookup, named by the entries' name
        # attribute.
        if default_index == VOCAB_INDEX:
            stream.write("      <DefaultLookupIndex>v</DefaultLookupIndex>\n")
        elif default_index == NAME_INDEX:
            stream.write("      <DefaultLookupIndex>n</DefaultLookupIndex>\n")
        stream.write("    </x-metadata>\n")
        stream.write("  </metadata>\n")
        stream.write("  <manifest>\n")
        stream.write(
            f'    <item id="cover" href="{dictionary_file_name}-cover.jpg" media-type="image/jpeg" properties="cover-image"/>\n'
        )
        stream.write('    <item id="css" href="style.css" media-type="text/css"/>\n')
        if frontmatter is None:
            frontmatter = f"{dictionary_file_name}-frontmatter.html"
        stream.write(
            f'    <item id="frontmatter" href="{frontmatter}" media-type="text/x-oeb1-document"/>\n'
        )
        for i in range(len(sections)):
            section = sections[i]
            stream.write(
                f'    <item id="entry-{i}" href="entry-{dictionary_file_name}-{escape(section, quote=True)}.html" media-type="text/x-oeb1-document"/>\n'
            )
        stream.write("  </manifest>\n")
        stream.write("\n")
        stream.write("  <spine>\n")
        stream.write('    <itemref idref="frontmatter"/>\n')
        for i in range(len(sections)):
            stream.write(f'    <itemref idref="entry-{i}"/>\n')
        stream.write("  </spine>\n")
        stream.write("  <tours/>\n")
        stream.write("  <guide/>\n")
        stream.write("</package>\n")
