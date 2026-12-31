"""Tests of fidelity.py, the check of the built definitions against the
sources, on the dictionaries built from the fixtures."""

import shutil

import pytest
from conftest import DATA

import fidelity

DICTIONARIES = ["jmdict", "jmnedict", "combined"]
COMPLEMENT = ("--complement", str(DATA) + "/wiktionnaire.fre.tsv")


def run(output, lang, jmdict_file, *dictionaries):
    inputs = output.parent / "in"
    return fidelity.main(
        [
            "--lang",
            lang,
            "--jmdict",
            str(inputs / jmdict_file),
            "--jmnedict",
            str(inputs / "JMnedict.xml.gz"),
            "-o",
            str(output),
            *dictionaries,
        ]
    )


def test_english(output, capsys):
    assert run(output, "eng", "JMdict_e.gz", *DICTIONARIES) == 0
    assert "; 0 entries that match no source entry" in capsys.readouterr().out


@pytest.mark.parametrize("fixture", ["output_french", "output_french_always"])
def test_french(fixture, request, capsys):
    output = request.getfixturevalue(fixture)
    assert run(output, "fre", "JMdict.gz", *DICTIONARIES) == 0
    out = capsys.readouterr().out.splitlines()[-3:]
    # The same words in jmdict and combined, the same names in jmnedict and
    # combined, and words in both languages.
    counts = [[int(word) for word in line.split() if word.isdigit()] for line in out]
    (french, english, _, _), (_, _, names, _), combined = counts
    assert combined == [french, english, names, 0]
    assert french > 0 and english > 0 and names > 0


def test_complement(output_french_complement, capsys):
    assert run(output_french_complement, "fre", "JMdict.gz", *COMPLEMENT) == 0
    assert (
        "combined: 35 entries in fre, 1 in English, marked [en], 2 with "
        "definitions from the Wiktionary too, marked [wikt], 7 names; 0 entries"
    ) in capsys.readouterr().out


def test_complement_not_given(output_french_complement):
    # Without the file, a definition with its mark is one too many.
    assert run(output_french_complement, "fre", "JMdict.gz") == 1


def test_complement_not_shown(output_french, capsys):
    # With the file, the entries must show all of their definitions from it.
    assert run(output_french, "fre", "JMdict.gz", *COMPLEMENT) == 1
    assert "; 2 entries that match no source entry" in capsys.readouterr().out


def test_wrong_language(output_french):
    # The French senses aren't shown at all, and the marks are glosses.
    assert run(output_french, "eng", "JMdict_e.gz", "jmdict") == 1


def test_missing_files(output, tmp_path):
    shutil.copytree(output.parent / "in", tmp_path / "in")
    (tmp_path / "out").mkdir()
    with pytest.raises(SystemExit, match="no entry files"):
        run(tmp_path / "out", "eng", "JMdict_e.gz")


# Changes to the entry of 食べる (French: manger) or of 食道 (English only:
# [en] ... esophagus; gullet) that the check must find.
@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param(" manger", " manger; se nourrir", id="reworded"),
        pytest.param(" manger", " to eat", id="english-without-mark"),
        pytest.param("<li>[en] ", "<li>", id="mark-removed"),
        pytest.param(" manger", " manger</li><li>avaler", id="sense-added"),
        pytest.param("esophagus", "œsophage", id="english-translated"),
    ],
)
def test_deviation(output_french, tmp_path, capsys, old, new):
    tamper(output_french, tmp_path, old, new)
    assert run(tmp_path / "out", "fre", "JMdict.gz") == 1
    assert "; 1 entries that match no source entry" in capsys.readouterr().out


def tamper(output, tmp_path, old, new):
    """Copy a build to tmp_path, with the first old of its combined
    dictionary replaced with new."""
    shutil.copytree(output.parent / "in", tmp_path / "in")
    out = tmp_path / "out"
    out.mkdir()
    changed = False
    for path in sorted(output.glob("entry-combined-*.html")):
        text = path.read_text(encoding="utf-8")
        if not changed and old in text:
            text = text.replace(old, new, 1)
            changed = True
        (out / path.name).write_text(text, encoding="utf-8")
    assert changed


# Changes to the definitions from the Wiktionary of 食道 (Œsophage.) and
# おおきに (merci (...)), or to another entry, that the check must find.
@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("Œsophage.", "Œsophage", id="reworded"),
        pytest.param("<li>[wikt] ", "<li>", id="mark-removed"),
        pytest.param("<li>[wikt] Œsophage. </li>", "", id="definition-removed"),
        pytest.param(
            "[wikt] merci (",
            "[wikt] Merci ! </li><li>[wikt] merci (",
            id="other-kind-added",
        ),
        pytest.param(" manger", " manger</li><li>[wikt] Manger.", id="added-to-french"),
        pytest.param(
            "<li>[en] <i>adj-ix",
            "<li>[wikt] Agréable.</li><li>[en] <i>adj-ix",
            id="added-to-english",
        ),
    ],
)
def test_complement_deviation(output_french_complement, tmp_path, capsys, old, new):
    tamper(output_french_complement, tmp_path, old, new)
    assert run(tmp_path / "out", "fre", "JMdict.gz", *COMPLEMENT) == 1
    assert "; 1 entries that match no source entry" in capsys.readouterr().out
