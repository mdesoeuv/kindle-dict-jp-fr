"""Tests of fidelity.py, the check of the built definitions against the
sources, on the dictionaries built from the fixtures."""

import shutil

import pytest

import fidelity

DICTIONARIES = ["jmdict", "jmnedict", "combined"]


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
    shutil.copytree(output_french.parent / "in", tmp_path / "in")
    out = tmp_path / "out"
    out.mkdir()
    changed = False
    for path in sorted(output_french.glob("entry-combined-*.html")):
        text = path.read_text(encoding="utf-8")
        if not changed and old in text:
            text = text.replace(old, new, 1)
            changed = True
        (out / path.name).write_text(text, encoding="utf-8")
    assert changed
    assert run(out, "fre", "JMdict.gz") == 1
    assert "; 1 entries that match no source entry" in capsys.readouterr().out
