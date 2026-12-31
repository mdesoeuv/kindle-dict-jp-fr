"""Shared fixtures: a build of all three dictionaries from tests/data."""

import contextlib
import gzip
import os
import tarfile

import pytest

import jmdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tests", "data")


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
        "--complement",
        os.path.join(DATA, "wiktionnaire.fre.tsv"),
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
