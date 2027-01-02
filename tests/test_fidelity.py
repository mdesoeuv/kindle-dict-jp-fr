"""Tests of fidelity.py, the check of the built definitions against the
sources, on the dictionaries built from the fixtures."""

import shutil

import pytest
from conftest import (
    DATA,
    JUDGED_LINES,
    REJECTED_LINES,
    TRANSLATED_LINES,
    judged_file,
    rejected_file,
)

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


# The French builds, by the --english that they were made with.
MODES = {
    "fallback": "output_french",
    "partial": "output_french_partial",
    "always": "output_french_always",
}


@pytest.mark.parametrize("given", [True, False])
@pytest.mark.parametrize("mode", MODES)
def test_french(mode, given, request, capsys):
    output = request.getfixturevalue(MODES[mode])
    option = ["--english", mode] if given else []
    assert run(output, "fre", "JMdict.gz", *option, *DICTIONARIES) == 0
    out = capsys.readouterr().out.splitlines()[-3:]
    # The same words in jmdict and combined, the same names in jmnedict and
    # combined, and words in both languages.
    counts = [[int(word) for word in line.split() if word.isdigit()] for line in out]
    (french, english, _, _), (_, _, names, _), combined = counts
    assert combined == [french, english, names, 0]
    assert french > 0 and english > 0 and names > 0


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("other", MODES)
def test_other_english(mode, other, request):
    # Each mode shows the English senses of other entries.
    output = request.getfixturevalue(MODES[mode])
    status = run(output, "fre", "JMdict.gz", "--english", other, "jmdict")
    assert status == (0 if mode == other else 1)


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


def run_judged(output, tmp_path, lines=JUDGED_LINES):
    """Check a build with the file of the Wiktionary and a file of judged
    definitions with lines."""
    judged = judged_file(tmp_path / "juge.fre.tsv", lines)
    return run(output, "fre", "JMdict.gz", *COMPLEMENT, "--judged", judged)


def test_judged(output_french_judged, tmp_path, capsys):
    assert run_judged(output_french_judged, tmp_path) == 0
    assert (
        "combined: 35 entries in fre, 0 in English, marked [en], 2 with "
        "definitions from the Wiktionary too, marked [wikt], 1 with judged "
        "definitions too, marked with their source, 7 names; 0 entries"
    ) in capsys.readouterr().out


def test_judged_not_given(output_french_judged):
    # Without the file, a definition with the mark of Jibiki is one too many.
    assert run(output_french_judged, "fre", "JMdict.gz", *COMPLEMENT) == 1


def test_judged_not_shown(output_french_complement, tmp_path):
    assert run_judged(output_french_complement, tmp_path) == 1


@pytest.mark.parametrize(
    "lines",
    [
        # Another text, another source, another order, a definition more.
        pytest.param([("j", "1", "texte"), JUDGED_LINES[1]], id="text"),
        pytest.param([("w", "1", "texte un {m.}"), JUDGED_LINES[1]], id="source"),
        pytest.param(JUDGED_LINES[::-1], id="order"),
        pytest.param([*JUDGED_LINES, ("j", "2", "texte trois")], id="more"),
        # No definition for the first English sense: none must be shown.
        pytest.param(
            [(source, "2", text) for source, _numbers, text in JUDGED_LINES],
            id="first-sense",
        ),
    ],
)
def test_judged_other_file(output_french_judged, tmp_path, lines):
    assert run_judged(output_french_judged, tmp_path, lines) == 1


def test_judged_other_senses(output_french_judged, tmp_path):
    # The English senses of the entry are not those of the file.
    judged = tmp_path / "juge.fre.tsv"
    judged_file(judged, JUDGED_LINES)
    lines = judged.read_text(encoding="UTF-8").splitlines(keepends=True)
    digest = lines[0].split("\t")[1]
    judged.write_text(
        "".join(line.replace(digest, "00000000") for line in lines),
        encoding="UTF-8",
    )
    command = (*COMPLEMENT, "--judged", str(judged))
    assert run(output_french_judged, "fre", "JMdict.gz", *command) == 1


# Changes to the judged definitions of 気持ちいい, or to another entry,
# that the check must find.
@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("texte un {m.}", "texte un", id="reworded"),
        pytest.param("<li>[jibiki] ", "<li>", id="mark-removed"),
        pytest.param("<li>[jibiki] ", "<li>[wikt] ", id="other-mark"),
        pytest.param("<li>[jibiki] texte un {m.} </li>", "", id="definition-removed"),
        pytest.param(
            " manger", " manger</li><li>[jibiki] manger", id="added-to-french"
        ),
        pytest.param(
            "<li>[wikt] Œsophage. </li>",
            "<li>[wikt] Œsophage. </li><li>[jibiki] œsophage {m.}</li>",
            id="added-to-wiktionary",
        ),
    ],
)
def test_judged_deviation(output_french_judged, tmp_path, capsys, old, new):
    tamper(output_french_judged, tmp_path, old, new)
    assert run_judged(tmp_path / "out", tmp_path) == 1
    assert "; 1 entries that match no source entry" in capsys.readouterr().out


def run_translated(output, tmp_path, lines=TRANSLATED_LINES):
    """Check a build with the file of the Wiktionary and a file of
    translations by a model with lines."""
    translated = judged_file(tmp_path / "traduction.fre.tsv", lines)
    return run(output, "fre", "JMdict.gz", *COMPLEMENT, "--translated", translated)


def test_translated(output_french_translated, tmp_path, capsys):
    assert run_translated(output_french_translated, tmp_path) == 0
    assert (
        "2 with definitions from the Wiktionary too, marked [wikt], 1 with "
        "translations by a model too, marked [ia], 7 names; 0 entries"
    ) in capsys.readouterr().out


@pytest.mark.parametrize(
    ("fixture", "mode", "status"),
    [
        ("output_french_sources", "fallback", 0),
        ("output_french_sources", None, 0),
        ("output_french_sources", "partial", 1),
        ("output_french_translated", "partial", 0),
        ("output_french_translated", None, 0),
        ("output_french_translated", "fallback", 1),
    ],
)
def test_translated_english(fixture, mode, status, request, tmp_path):
    # The English senses after the definitions of another source: all of
    # them, or none in the default mode.
    translated = judged_file(tmp_path / "traduction.fre.tsv", TRANSLATED_LINES)
    option = ["--english", mode] if mode else []
    output = request.getfixturevalue(fixture)
    command = (*COMPLEMENT, "--translated", translated, *option, "jmdict")
    assert run(output, "fre", "JMdict.gz", *command) == status


def test_english_partly_removed(output_french_translated, tmp_path):
    # Some of the English senses after a translation: never.
    tamper(output_french_translated, tmp_path, "<li>[en] <i>adj-ix", "<li>[en] <i>x")
    out = tmp_path / "out"
    path = next(
        p
        for p in sorted(out.glob("entry-combined-*.html"))
        if "traduction un" in p.read_text("utf-8")
    )
    text = path.read_text("utf-8")
    start = text.index("<li>[en] <i>x")
    path.write_text(text[:start] + text[text.index("</li>", start) + 5 :], "utf-8")
    assert run_translated(out, tmp_path) == 1


def test_translated_not_given(output_french_translated):
    assert run(output_french_translated, "fre", "JMdict.gz", *COMPLEMENT) == 1


def test_translated_not_shown(output_french_complement, tmp_path):
    assert run_translated(output_french_complement, tmp_path) == 1


def test_translated_after_judged(output_french_judged, tmp_path):
    # The judged definitions come first: the entry shows no translation.
    judged = judged_file(tmp_path / "juge.fre.tsv", JUDGED_LINES)
    translated = judged_file(tmp_path / "traduction.fre.tsv", TRANSLATED_LINES)
    command = (*COMPLEMENT, "--judged", judged, "--translated", translated)
    assert run(output_french_judged, "fre", "JMdict.gz", *command) == 0


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param([("1", "traduction"), TRANSLATED_LINES[0]], id="text"),
        pytest.param([*TRANSLATED_LINES, ("3", "traduction trois")], id="more"),
        pytest.param(TRANSLATED_LINES[1:], id="fewer"),
        # No translation of the first English sense: none must be shown.
        pytest.param(TRANSLATED_LINES[:1], id="first-sense"),
    ],
)
def test_translated_other_file(output_french_translated, tmp_path, lines):
    assert run_translated(output_french_translated, tmp_path, lines) == 1


def run_rejected(output, tmp_path, lines=REJECTED_LINES):
    rejected = rejected_file(tmp_path / "rejets.fre.tsv", lines)
    return run(output, "fre", "JMdict.gz", "--rejected", rejected, "jmdict")


def test_rejected(output_french, output_french_rejected, tmp_path, capsys):
    assert run(output_french, "fre", "JMdict.gz", "jmdict") == 0
    before = capsys.readouterr().out
    assert run_rejected(output_french_rejected, tmp_path) == 0
    # One entry fewer in French, and one more in English.
    counts = [
        [int(word) for word in out.split() if word.isdigit()]
        for out in (before, capsys.readouterr().out)
    ]
    assert counts[1] == [counts[0][0] - 1, counts[0][1] + 1, 0, 0]


def test_rejected_not_given(output_french_rejected):
    # Glosses of JMdict are missing.
    assert run(output_french_rejected, "fre", "JMdict.gz", "jmdict") == 1


def test_rejected_shown(output_french, tmp_path):
    assert run_rejected(output_french, tmp_path) == 1


@pytest.mark.parametrize("lines", [REJECTED_LINES[:1], REJECTED_LINES[1:]])
def test_rejected_other_file(output_french_rejected, tmp_path, lines):
    assert run_rejected(output_french_rejected, tmp_path, lines) == 1


def test_rejected_other_digest(output_french, tmp_path):
    # A line for other English senses rejects nothing.
    path = tmp_path / "rejets.fre.tsv"
    rejected_file(path, REJECTED_LINES)
    lines = path.read_text(encoding="UTF-8").splitlines(keepends=True)
    path.write_text(
        "".join(
            "\t".join((line.split("\t")[0], "00000000", *line.split("\t")[2:]))
            for line in lines
        ),
        encoding="UTF-8",
    )
    assert run(output_french, "fre", "JMdict.gz", "--rejected", str(path)) == 0
