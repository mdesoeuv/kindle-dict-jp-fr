"""Tests for the language of the glosses (the --lang option)."""

import os
import re
from html import unescape

import pytest
from conftest import ROOT
from test_smoke import entries, find_entry


def test_multilingual_source_in_english(output, output_multilingual):
    # The other languages of JMdict.gz are dropped: the output is the same
    # as from JMdict_e.gz, byte for byte.
    names = sorted(os.listdir(output))
    assert sorted(os.listdir(output_multilingual)) == names
    for name in names:
        assert (output_multilingual / name).read_bytes() == (
            output / name
        ).read_bytes(), name


def senses(entry):
    """The senses of an entry, as text without the tags."""
    return [
        unescape(re.sub(r"<[^>]+>|\s+(?= )", "", li)).strip()
        for li in re.findall(r"<li>(.*?)</li>", entry, re.DOTALL)
    ]


# One French sense for two English ones: these are hidden only by fallback.
TABERU = [
    "v1, vt manger",
    "[en] v1, vt to eat",
    "[en] v1, vt to live on (e.g. a salary); to live off; to subsist on",
]


@pytest.mark.parametrize(
    "fixture,taberu",
    [
        ("output_french_fallback", ["v1, vt manger"]),
        ("output_french", TABERU),
        ("output_french_always", TABERU),
    ],
)
def test_french(request, fixture, taberu):
    output = request.getfixturevalue(fixture)
    combined = entries(output, "combined")
    # The POS of the English senses come first.
    assert senses(find_entry(combined, "食べる")) == taberu
    # No French sense: the English ones, marked, in all modes.
    assert senses(find_entry(combined, "食道")) == [
        "[en] n esophagus; oesophagus; gullet"
    ]
    # The names are not marked, and their types have French labels.
    assert senses(find_entry(combined, "田中")) == ["nom de famille, lieu Tanaka"]


def test_french_notes(output_french_fallback, output_french):
    # Both English senses of 下さる are honorific and usually in kana, so
    # the French sense is too. The notes have French labels.
    notes = "v5aru, vt, honorifique (sonkeigo), s'écrit en général en kana"
    assert senses(
        find_entry(entries(output_french_fallback, "combined"), "下さる")
    ) == [f"{notes} donner (hum.)"]
    partial = senses(find_entry(entries(output_french, "combined"), "下さる"))
    assert partial[0] == f"{notes} donner (hum.)"
    assert partial[1].startswith(f"[en] {notes} to give;")


def test_french_opf(output, output_french):
    opf = (output_french / "combined.opf").read_text(encoding="utf-8")
    assert "<DictionaryOutLanguage>fr</DictionaryOutLanguage>" in opf
    assert "<h2>JP-FR JMdict + JMnedict</h2>" in opf
    # The front matter is a file of the repository.
    [frontmatter] = re.findall(r'id="frontmatter" href="([^"]+)"', opf)
    assert frontmatter == "Combined-Frontmatter.fr.html"
    assert os.path.exists(os.path.join(ROOT, frontmatter))
    # Another title, so another identifier than the English dictionary.
    english = (output / "combined.opf").read_text(encoding="utf-8")
    uid = r'<dc:Identifier id="uid">(\w+)<'
    assert re.search(uid, opf).group(1) != re.search(uid, english).group(1)


def test_french_names_last(output, output_french):
    # In French, the names are in files of their own, after the vocabulary.
    def files(output):
        opf = (output / "combined.opf").read_text(encoding="utf-8")
        return re.findall(r'href="entry-combined-([^"]+)\.html"', opf)

    french = files(output_french)
    names = [name.startswith("n-") for name in french]
    assert True in names and False in names
    assert names == sorted(names)
    # Each file has only names or only words.
    body = re.compile(r"<idx:entry[^>]*>(.*?)</idx:entry>", re.DOTALL)
    all_names = set(body.findall("".join(entries(output_french, "jmnedict"))))
    for name in french:
        html = (output_french / f"entry-combined-{name}.html").read_text("utf-8")
        found = body.findall(html)
        assert found
        for entry in found:
            assert (entry in all_names) == name.startswith("n-")
    assert not any(name.startswith("n-") for name in files(output))


@pytest.mark.parametrize(
    "fixture", ["output_french", "output_french_fallback", "output_french_always"]
)
def test_french_inflections(request, output, fixture):
    # The same orthographies and inflected forms as in English.
    def index(output):
        # Sorted: in French, the names are in other files.
        return sorted(
            re.findall(r"<idx:orth.*?(?:/>|</idx:orth>)", entry, re.DOTALL)
            for entry in entries(output, "combined")
        )

    assert index(request.getfixturevalue(fixture)) == index(output)
