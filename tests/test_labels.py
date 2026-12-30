"""Tests for the French labels in labels.py."""

import os
import re

import pytest
from conftest import DATA, ROOT

from labels import (
    FRONTMATTER,
    MISC,
    NAME_TYPES,
    TITLES,
    misc_label,
    name_type_label,
    titles,
)


def entities(name):
    """The entities of a fixture: the whole DTD of the source file."""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return dict(re.findall(r'<!ENTITY (\S+) "([^"]*)">', f.read()))


def test_name_types():
    # A label for each name type of JMnedict, and no other.
    assert set(NAME_TYPES["fre"]) == set(entities("JMnedict.xml"))


def test_misc():
    jmdict = entities("JMdict.xml")
    assert set(MISC["fre"]) <= set(jmdict)
    # Every usage note in the fixture has a label.
    with open(os.path.join(DATA, "JMdict.xml"), encoding="utf-8") as f:
        used = set(re.findall(r"<misc>&([^;]+);</misc>", f.read()))
    assert used and used <= set(MISC["fre"])


def test_labels():
    assert name_type_label("fre", "surname") == "nom de famille"
    assert misc_label("fre", "arch", "archaic") == "archaïque"
    # The same code is another note in JMdict.
    assert name_type_label("fre", "fem") != misc_label("fre", "fem", "")


def test_english(capsys):
    assert name_type_label("eng", "surname") == "surname"
    assert misc_label("eng", "arch", "archaic") == "archaic"
    # A language with no labels keeps the English ones, quietly.
    assert misc_label("ger", "arch", "archaic") == "archaic"
    assert capsys.readouterr().err == ""


def test_missing_label(capsys):
    # A note added to JMdict since: the English text, and one warning.
    assert misc_label("fre", "new-note", "new note") == "new note"
    assert misc_label("fre", "new-note", "new note") == "new note"
    assert capsys.readouterr().err.count("new-note") == 1


def test_titles():
    assert titles("eng", "jmdict", "Title", "Name") == ("Title", "Name", "Title")
    assert titles("fre", "jmdict", "Title", "Name") == TITLES["fre"]["jmdict"]
    # The font of the cover has no accented letters.
    for _, cover_name, cover_title in TITLES["fre"].values():
        assert (cover_name + cover_title).isascii()


@pytest.mark.parametrize("lang", FRONTMATTER)
def test_frontmatter(lang):
    for name in FRONTMATTER[lang].values():
        assert os.path.exists(os.path.join(ROOT, name)), name


def test_frontmatter_codes():
    # The French front matter explains every dialect code.
    with open(
        os.path.join(ROOT, FRONTMATTER["fre"]["combined"]), encoding="utf-8"
    ) as f:
        explained = set(re.findall(r"<tr><td>([^<]+)</td>", f.read()))
    dialects = {
        code for code, text in entities("JMdict.xml").items() if text.endswith("-ben")
    } | {"bra"}
    assert dialects <= explained
