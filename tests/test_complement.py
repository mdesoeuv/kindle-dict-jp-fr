"""Tests of complement.py, the definitions from the Wiktionary for the
entries with no sense in the language, on tests/data/wiktionnaire.fre.tsv:
the lines of complements/wiktionnaire.fre.tsv for the words of the fixtures.
"""

import os

import pytest
from conftest import DATA, ROOT
from test_lang import senses
from test_smoke import entries, find_entry

from complement import add_complements, hiragana, pos_agrees, read_complement
from dictionary import (
    NAME_ENTRY,
    WIKTIONARY,
    Entry,
    Kanji,
    Ortho,
    Reading,
    Sense,
    select_senses,
)
from labels import WIKTIONARY_TAGS

COMPLEMENT = os.path.join(DATA, "wiktionnaire.fre.tsv")


def entry(spellings, readings, pos, lang="eng", **kwargs):
    """An entry with one sense in lang."""
    return Entry(
        [Sense(pos, [], ["gloss"], [], [], lang)],
        [Ortho(value, 0, {}) for value in spellings + readings],
        [Kanji(keb, 0) for keb in spellings],
        [Reading(reb, 0, None, None) for reb in readings],
        **kwargs,
    )


def added(entry):
    return [sense.gloss[0] for sense in entry.senses if sense.source == WIKTIONARY]


@pytest.mark.parametrize(
    "pos,codes,agrees",
    [
        ("noun", ["n"], True),
        ("noun", ["adj-no", "n-suf"], True),
        ("noun", ["num"], True),
        ("noun", ["adj-na"], False),
        ("verb", ["v5k", "vt"], True),
        ("verb", ["n", "vs"], False),  # a noun that takes suru
        ("verb", ["vs-i"], True),
        ("adj", ["adj-i"], True),
        ("adj", ["adv", "int"], False),
        ("adv", ["adv-to"], True),
        ("onomatopoeia", ["adv"], True),
        ("intj", ["adv", "int"], True),
        ("pron", ["pn"], True),
        ("suffix", ["aux-v"], True),
        ("phrase", ["n"], False),
        ("phrase", ["exp"], True),
        ("noun", ["exp"], True),
        ("affix", ["suf"], False),
        ("noun", [], False),
    ],
)
def test_pos_agrees(pos, codes, agrees):
    assert pos_agrees(pos, codes) == agrees


def test_hiragana():
    assert hiragana("コンピュータ") == "こんぴゅーた"
    assert hiragana("食べる") == "食べる"


def test_read_complement():
    definitions = read_complement(COMPLEMENT)
    assert [d.text for d in definitions["食道"]] == ["Œsophage."]
    today = definitions["こんにち"][0]
    assert (today.kind, today.pos, today.readings, today.tags) == (
        "d",
        "noun",
        ["こんにち"],
        ["formal"],
    )
    assert definitions["外"][0].readings == []


def test_page_of_the_word():
    # The senses of the page, not the French words that translate to it.
    kau = entry(["買う"], ["かう"], ["v5u", "vt"])
    assert add_complements([kau], COMPLEMENT, "fre") == 1
    assert added(kau) == ["Acheter.", "Susciter, provoquer."]
    sense = kau.senses[1]
    assert (sense.lang, sense.pos, sense.misc) == ("fre", [], [])


def test_translations():
    # The page of おおきに calls it an adjective: its definition is left
    # out, and the French interjection that translates to it is used.
    ookini = entry(["大きに"], ["おおきに"], ["adv", "int"])
    assert add_complements([ookini], COMPLEMENT, "fre") == 1
    assert added(ookini) == [
        (
            "merci (Formule de politesse pour remercier, pour rendre grâce, en "
            "réponse à un service, une proposition, un compliment ou un souhait.)"
        )
    ]


def test_register_tag():
    today = entry([], ["こんにち"], ["n"])
    add_complements([today], COMPLEMENT, "fre")
    assert added(today) == ["De nos jours."]
    assert today.senses[1].misc == ["soutenu"]


def test_spelling_order():
    # 待つ and 俟つ both have a page: the first in code point order is used,
    # whatever the order of the spellings. まつ only has translations.
    for spellings in (["待つ", "俟つ"], ["俟つ", "待つ"]):
        matsu = entry(spellings, ["まつ"], ["v5t"])
        add_complements([matsu], COMPLEMENT, "fre")
        assert added(matsu)[0] == "Attendre, espérer, anticiper."
    # A page comes before translations, and kanji before kana.
    terebi = entry([], ["テレビ"], ["n"])
    add_complements([terebi], COMPLEMENT, "fre")
    assert added(terebi) == ["Télé, télévision.", "Télé, téléviseur."]
    soto = entry(["外"], ["そと"], ["exp"])
    add_complements([soto], COMPLEMENT, "fre")
    assert added(soto) == ["à l’extérieur"]


@pytest.mark.parametrize(
    "others,pos,readings",
    [
        # Another entry has the spelling, or the reading.
        pytest.param([entry(["食道"], ["じきどう"], ["n"])], ["n"], ["しょくどう"]),
        pytest.param([entry([], ["食道"], ["n"])], ["n"], ["しょくどう"]),
        # The POS of the page doesn't agree.
        pytest.param([], ["v5k"], ["しょくどう"]),
        # The page gives another reading.
        pytest.param([], ["n"], ["しょくみち"]),
    ],
    ids=["shared-spelling", "shared-reading", "pos", "reading"],
)
def test_rejected(others, pos, readings):
    shokudou = entry(["食道"], readings, pos)
    assert add_complements([shokudou, *others], COMPLEMENT, "fre") == 0
    assert added(shokudou) == []


def test_reading_in_katakana():
    # The readings are compared in hiragana.
    computer = entry([], ["コンピュータ"], ["n"])
    assert add_complements([computer], COMPLEMENT, "fre") == 1


def test_entries_left_alone():
    # An entry with a sense in the language, and a name.
    taberu = entry(["食べる"], ["たべる"], ["v1"], lang="fre")
    name = entry(["食道"], ["しょくどう"], ["n"], entry_type=NAME_ENTRY)
    assert add_complements([taberu, name], COMPLEMENT, "fre") == 0
    assert len(taberu.senses) == len(name.senses) == 1


def test_select_senses():
    # The English senses follow those of another source in both modes.
    english = Sense(["n"], [], ["gullet"], [], [])
    wiktionary = Sense([], [], ["Œsophage."], [], [], "fre", WIKTIONARY)
    for mode in ("fallback", "always"):
        assert select_senses([english, wiktionary], "fre", mode) == [
            wiktionary,
            english,
        ]


def test_output(output_french, output_french_complement):
    combined = entries(output_french_complement, "combined")
    # The definition of the Wiktionary, then the English senses with their
    # own tags.
    assert senses(find_entry(combined, "食道")) == [
        "[wikt] Œsophage.",
        "[en] n esophagus; oesophagus; gullet",
    ]
    assert senses(find_entry(combined, "大きに"))[1:] == [
        "[en] adv, s'écrit en général en kana greatly; very much",
        (
            "[en] int, ksb, s'écrit en général en kana thanks a lot "
            "《abbr. of おおきにありがとう》"
        ),
    ]
    # No definition for 気持ちいい: English only, as without the file.
    assert all(
        sense.startswith("[en] ")
        for sense in senses(find_entry(combined, "気持ちいい"))
    )
    # The other entries are the same as without the file.
    plain = entries(output_french, "combined")
    changed = [new for new in combined if new not in plain]
    assert len(combined) == len(plain)
    assert len(changed) == 2
    assert all("[wikt]" in entry for entry in changed)


def test_complement_needs_lang():
    import jmdict

    with pytest.raises(SystemExit, match="--lang"):
        jmdict.main(["-d", "j", "--complement", COMPLEMENT])


def test_tag_labels():
    # Every tag of the file of the build has a label.
    path = os.path.join(ROOT, "complements", "wiktionnaire.fre.tsv")
    with open(path, encoding="utf-8") as f:
        tags = {tag for line in f for tag in line.split("\t")[4].split(",") if tag}
    assert tags == set(WIKTIONARY_TAGS["fre"])
