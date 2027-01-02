"""Shared fixtures: a build of all three dictionaries from tests/data."""

import contextlib
import gzip
import os
import tarfile
import xml.etree.ElementTree as ET

import pytest

import jmdict
from complement import english_digest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tests", "data")
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def pytest_addoption(parser):
    parser.addoption(
        "--update-golden",
        action="store_true",
        help="rewrite the files in tests/golden instead of comparing with them",
    )


def build(tmp, jmdict_file, *args):
    """Pack the fixtures like the real downloads, and run jmdict.py on them,
    with jmdict_file (JMdict_e.gz or JMdict.gz) and the given arguments."""
    inputs = tmp / "in"
    inputs.mkdir()
    for name, packed in (
        ("JMdict_e.xml", "JMdict_e.gz"),
        ("JMdict.xml", "JMdict.gz"),
        ("JMnedict.xml", "JMnedict.xml.gz"),
    ):
        with (
            open(os.path.join(DATA, name), "rb") as src,
            gzip.open(inputs / packed, "wb") as dst,
        ):
            dst.write(src.read())
    for name in ("sentences.csv", "jpn_indices.csv"):
        with tarfile.open(inputs / (name[: -len(".csv")] + ".tar.bz2"), "w:bz2") as tar:
            tar.add(os.path.join(DATA, name), arcname=name)

    out = tmp / "out"
    # Run in-process, so that coverage sees the generator, and from the
    # scratch directory, so that nothing can land in the repository.
    with contextlib.chdir(tmp):
        jmdict.main(
            [
                "-d",
                "jnc",
                "-s",
                "2",
                "-a",
                "-p",
                "-i",
                "--jmdict",
                str(inputs / jmdict_file),
                "--jmnedict",
                str(inputs / "JMnedict.xml.gz"),
                "--tatoeba-sentences",
                str(inputs / "sentences.tar.bz2"),
                "--tatoeba-indices",
                str(inputs / "jpn_indices.tar.bz2"),
                "-o",
                str(out),
                *args,
            ]
        )
    return out


@pytest.fixture(scope="session")
def output(tmp_path_factory):
    """The three dictionaries, built from the English-only JMdict."""
    return build(tmp_path_factory.mktemp("smoke"), "JMdict_e.gz")


@pytest.fixture(scope="session")
def output_multilingual(tmp_path_factory):
    """The same, built from the JMdict with all languages."""
    return build(tmp_path_factory.mktemp("multilingual"), "JMdict.gz")


# The French dictionaries have no example sentences: those of Tatoeba are
# translated into English.
FRENCH = ("--lang", "fre", "-s", "0")
# The English senses after the definitions of another source, and after
# French senses that are fewer than them.
PARTIAL = ("--english", "partial")


@pytest.fixture(scope="session")
def output_french(tmp_path_factory):
    """The three dictionaries in French, with the English senses only for
    the entries with no French sense, and no example sentences."""
    return build(tmp_path_factory.mktemp("french"), "JMdict.gz", *FRENCH)


@pytest.fixture(scope="session")
def output_french_complement(tmp_path_factory):
    """The same as output_french, with the definitions of the Wiktionary
    for the entries with no French sense."""
    return build(
        tmp_path_factory.mktemp("french-complement"),
        "JMdict.gz",
        *FRENCH,
        *PARTIAL,
        "--complement",
        os.path.join(DATA, "wiktionnaire.fre.tsv"),
    )


@pytest.fixture(scope="session")
def output_french_sources(tmp_path_factory):
    """The same as output_french_translated, in the default mode: no
    English senses after the definitions of another source."""
    tmp = tmp_path_factory.mktemp("french-sources")
    return build(
        tmp,
        "JMdict.gz",
        *FRENCH,
        "--complement",
        os.path.join(DATA, "wiktionnaire.fre.tsv"),
        "--translated",
        judged_file(tmp / "traduction.fre.tsv", TRANSLATED_LINES),
    )


def judged_file(path, lines):
    """Write a file of judged definitions for 気持ちいい, the entry of the
    fixtures that is left in English, with the digest of its English
    senses: lines has the source, the sense numbers and the text of each
    (or the sense number and the text, for a file of translations).
    No entry of the fixtures has a line in complements/juge.fre.tsv, and a
    definition is never written by hand: the texts are placeholders."""
    entry = next(
        entry
        for entry in ET.parse(os.path.join(DATA, "JMdict.xml")).iter("entry")
        if entry.findtext("k_ele/keb") == "気持ちいい"
    )
    digest = english_digest(
        [
            [
                gloss.text
                for gloss in sense.iter("gloss")
                if gloss.get(XML_LANG, "eng") == "eng"
            ]
            for sense in entry.iter("sense")
        ]
    )
    with open(path, "w", encoding="UTF-8") as f:
        f.writelines(
            "\t".join((entry.findtext("ent_seq"), digest, *line)) + "\n"
            for line in lines
        )
    return str(path)


def rejected_file(path, lines):
    """Write a file of rejected glosses for entries of the fixtures, with
    the digest of their English senses: lines has a spelling or a reading
    of the entry and the gloss."""
    entries = list(ET.parse(os.path.join(DATA, "JMdict.xml")).iter("entry"))
    with open(path, "w", encoding="UTF-8") as f:
        for word, gloss in lines:
            entry = next(
                entry
                for entry in entries
                if word in [e.text for e in entry.iter() if e.tag in ("keb", "reb")]
            )
            digest = english_digest(
                [
                    [
                        gloss.text
                        for gloss in sense.iter("gloss")
                        if gloss.get(XML_LANG, "eng") == "eng"
                    ]
                    for sense in entry.iter("sense")
                ]
            )
            f.write(f"{entry.findtext('ent_seq')}\t{digest}\t{gloss}\treason\n")
    return str(path)


# The lines of the file of output_french_rejected: one of the glosses of an
# entry, and the only one of another. This says nothing of these glosses.
REJECTED_LINES = [("テレビ", "télé"), ("下さる", "donner (hum.)")]


@pytest.fixture(scope="session")
def output_french_rejected(tmp_path_factory):
    """The same as output_french, without two glosses."""
    tmp = tmp_path_factory.mktemp("french-rejected")
    return build(
        tmp,
        "JMdict.gz",
        *FRENCH,
        "--rejected",
        rejected_file(tmp / "rejets.fre.tsv", REJECTED_LINES),
    )


# The lines of the file of output_french_judged.
JUDGED_LINES = [("j", "1", "texte un {m.}"), ("w", "1", "texte deux (Sens)")]


@pytest.fixture(scope="session")
def output_french_judged(tmp_path_factory):
    """The same as output_french_complement, with judged definitions for
    the entry that the Wiktionary leaves in English."""
    tmp = tmp_path_factory.mktemp("french-judged")
    return build(
        tmp,
        "JMdict.gz",
        *FRENCH,
        *PARTIAL,
        "--complement",
        os.path.join(DATA, "wiktionnaire.fre.tsv"),
        "--judged",
        judged_file(tmp / "juge.fre.tsv", JUDGED_LINES),
    )


# The lines of the file of output_french_translated: the number of the
# English sense and the text, placeholders too.
TRANSLATED_LINES = [("2", "traduction deux"), ("1", "traduction un")]


@pytest.fixture(scope="session")
def output_french_translated(tmp_path_factory):
    """The same as output_french_complement, with translations by a model
    for the entry that the Wiktionary leaves in English."""
    tmp = tmp_path_factory.mktemp("french-translated")
    return build(
        tmp,
        "JMdict.gz",
        *FRENCH,
        *PARTIAL,
        "--complement",
        os.path.join(DATA, "wiktionnaire.fre.tsv"),
        "--translated",
        judged_file(tmp / "traduction.fre.tsv", TRANSLATED_LINES),
    )


@pytest.fixture(scope="session")
def output_french_partial(tmp_path_factory):
    """The same as output_french, with the English senses after the French
    ones of the entries that have fewer of these."""
    return build(
        tmp_path_factory.mktemp("french-partial"),
        "JMdict.gz",
        *FRENCH,
        "--english",
        "partial",
    )


@pytest.fixture(scope="session")
def output_french_always(tmp_path_factory):
    """The same, with the English senses after the French ones."""
    return build(
        tmp_path_factory.mktemp("french-always"),
        "JMdict.gz",
        *FRENCH,
        "--english",
        "always",
    )
