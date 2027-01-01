"""Tests for the Entry type and the entry order in dictionary.py."""

from types import SimpleNamespace

import pytest

from dictionary import (
    NAME_ENTRY,
    Entry,
    Kanji,
    Ortho,
    Reading,
    Sense,
    entry_pos,
    language_coverage,
    select_senses,
    shared_notes,
    sort_function,
)


def entry(*orthos, entry_type=None, kanji_rank=None, reading_rank=1):
    """An entry with the given spellings, kanji first."""
    kanjis = [Kanji(o, kanji_rank) for o in orthos if kanji_rank is not None][:1]
    readings = [Reading(orthos[-1], reading_rank, None, None)]
    kwargs = {} if entry_type is None else {"entry_type": entry_type}
    return Entry([], [Ortho(o, 0, {}) for o in orthos], kanjis, readings, **kwargs)


@pytest.mark.parametrize(
    "orthos,headword,section",
    [
        (["食べる", "たべる"], "たべる", "た"),  # the first kana spelling
        (["今日", "きょう"], "きょう", "きょ"),  # small kana join the section
        (["ジャム"], "ジャム", "ジャ"),
        (["っと"], "と", "と"),  # a leading っ is dropped
        (["漢字"], "漢字", "漢"),  # no kana spelling
    ],
)
def test_headword_and_section(orthos, headword, section):
    e = entry(*orthos)
    assert e.headword == headword
    assert e.section == section


def test_sort_order():
    common = entry("見る", "みる", kanji_rank=0)
    rare = entry("看る", "みる", kanji_rank=1)
    name = entry("あ", entry_type=NAME_ENTRY, reading_rank=0)
    # Vocabulary before names, and common entries first.
    assert sorted([name, rare, common], key=sort_function) == [common, rare, name]


# The senses of 食べる and 食道 in JMdict.gz, in the file's order.
EAT = Sense(["v1", "vt"], [], ["to eat"], [], [])
LIVE_ON = Sense(["v1", "vt"], [], ["to live on (e.g. a salary)"], [], [])
MANGER = Sense([], [], ["manger"], [], [], "fre")
TABERU = [EAT, LIVE_ON, MANGER]
SHOKUDOU = [Sense(["n"], [], ["esophagus", "oesophagus", "gullet"], [], [])]


@pytest.mark.parametrize(
    "senses,english,selected",
    [
        (TABERU, "fallback", [MANGER]),
        (TABERU, "partial", [MANGER, EAT, LIVE_ON]),
        (TABERU, "always", [MANGER, EAT, LIVE_ON]),
        # As many French senses as English ones.
        ([EAT, MANGER], "partial", [MANGER]),
        ([EAT, MANGER], "always", [MANGER, EAT]),
        (SHOKUDOU, "fallback", SHOKUDOU),
        (SHOKUDOU, "partial", SHOKUDOU),
        (SHOKUDOU, "always", SHOKUDOU),
    ],
)
def test_select_senses(senses, english, selected):
    assert select_senses(senses, "fre", english) == selected


def test_select_senses_in_english():
    # All the senses, in their order, as before --lang.
    assert select_senses(TABERU, "eng", "fallback") == TABERU


def test_language_coverage():
    entries = [SimpleNamespace(senses=TABERU), SimpleNamespace(senses=[EAT])]
    assert language_coverage(entries, "fre") == (1, 1)
    assert language_coverage(entries, "ger") == (0, 2)


def test_entry_pos():
    # From the English senses, each once, in order of first appearance.
    senses = [EAT, Sense(["n", "vt"], [], ["x"], [], []), MANGER]
    assert entry_pos(senses) == ["v1", "vt", "n"]


def test_shared_notes():
    senses = [
        Sense(["v5aru"], ["ksb"], ["to give"], ["honorific", "kana"], []),
        Sense(["v5aru"], ["ksb"], ["to do for"], ["kana", "archaic"], []),
        Sense([], [], ["donner"], [], [], "fre"),
    ]
    # Only what every English sense has, in the order of the first one.
    assert shared_notes(senses) == ["ksb", "kana"]
    assert shared_notes(senses[:1]) == ["ksb", "honorific", "kana"]
    assert shared_notes(senses[2:]) == []
