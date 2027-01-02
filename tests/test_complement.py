"""Tests of complement.py, the definitions from the Wiktionary for the
entries with no sense in the language, on tests/data/wiktionnaire.fre.tsv:
the lines of complements/wiktionnaire.fre.tsv for the words of the fixtures.
"""

import os

import pytest
from conftest import DATA, JUDGED_LINES, ROOT
from test_lang import senses
from test_smoke import entries, find_entry

from complement import (
    add_complements,
    add_judged,
    add_translated,
    count_outdated,
    english_digest,
    hiragana,
    pos_agrees,
    read_complement,
    remove_rejected,
)
from dictionary import (
    JIBIKI,
    MODEL,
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
    # The English senses follow those of another source, which aren't
    # aligned with them, except in the default mode.
    english = Sense(["n"], [], ["gullet"], [], [])
    wiktionary = Sense([], [], ["Œsophage."], [], [], "fre", WIKTIONARY)
    assert select_senses([english, wiktionary], "fre") == [wiktionary]
    for mode in ("partial", "always"):
        assert select_senses([english, wiktionary], "fre", mode) == [
            wiktionary,
            english,
        ]


def test_output_without_english(output_french_sources):
    # In the default mode, the definitions of another source are alone,
    # with the POS and the shared notes of the English senses at the head.
    combined = entries(output_french_sources, "combined")
    assert senses(find_entry(combined, "食道")) == ["[wikt] n Œsophage."]
    assert senses(find_entry(combined, "気持ちいい")) == [
        "[ia] adj-ix traduction un",
        "[ia] traduction deux",
    ]


def test_output(output_french_partial, output_french_complement):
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
    plain = entries(output_french_partial, "combined")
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


# The judged definitions. Their texts here are placeholders: no entry of
# the fixtures has a line in complements/juge.fre.tsv.


def judged_entry(lang="eng", **kwargs):
    """An entry with two senses in lang, and the ent_seq 1."""
    result = entry(["頑な"], ["かたくな"], ["adj-na"], lang, **kwargs)
    result.senses.append(Sense([], [], ["second", "gloss"], [], [], lang))
    result.seq = "1"
    return result


def write_judged(tmp_path, lines, digest=None):
    digest = digest or english_digest([["gloss"], ["second", "gloss"]])
    path = tmp_path / "juge.fre.tsv"
    path.write_text(
        "".join("\t".join(("1", digest, *line)) + "\n" for line in lines),
        encoding="UTF-8",
    )
    return path


def test_english_digest():
    # Up to white space, and without the senses in other languages, which
    # are given as empty lists.
    digest = english_digest([["gloss"], ["second", "gloss"]])
    assert len(digest) == 8
    assert english_digest([[" gloss"], [], ["second", "gloss\n"]]) == digest
    assert english_digest([["gloss"], ["second gloss"]]) != digest
    assert english_digest([["gloss", "second"], ["gloss"]]) != digest


def test_judged(tmp_path):
    # All the definitions of the entry, in the order of the file, with
    # their sources.
    path = write_judged(
        tmp_path, [("j", "2", "texte a"), ("w", "1,2", "texte b"), ("j", "1", "c")]
    )
    word = judged_entry()
    assert add_judged([word], path, "fre") == 1
    assert [(s.gloss, s.source, s.lang, s.pos) for s in word.senses[2:]] == [
        (["texte a"], JIBIKI, "fre", []),
        (["texte b"], WIKTIONARY, "fre", []),
        (["c"], JIBIKI, "fre", []),
    ]


def test_judged_first_sense(tmp_path):
    # No definition for the first English sense: the entry gets none.
    path = write_judged(tmp_path, [("j", "2", "texte a"), ("j", "2,11", "texte b")])
    word = judged_entry()
    assert add_judged([word], path, "fre") == 0
    assert len(word.senses) == 2


def test_judged_other_senses(tmp_path):
    # The English senses are not those that the judge read.
    path = write_judged(tmp_path, [("j", "1", "texte a")], english_digest([["gloss"]]))
    word = judged_entry()
    assert add_judged([word], path, "fre") == 0
    assert len(word.senses) == 2


def test_judged_entries_left_alone(tmp_path):
    # An entry with a sense in the language (from the Wiktionary here), a
    # name, and another entry.
    path = write_judged(tmp_path, [("j", "1", "texte a")])
    complemented = judged_entry()
    complemented.senses.append(Sense([], [], ["x"], [], [], "fre", WIKTIONARY))
    name = judged_entry(entry_type=NAME_ENTRY)
    other = judged_entry()
    other.seq = "2"
    assert add_judged([complemented, name, other], path, "fre") == 0
    assert [len(e.senses) for e in (complemented, name, other)] == [3, 2, 2]


def test_count_outdated(tmp_path):
    # An entry that the file still fits, one whose senses have changed, one
    # that is gone, and a name with the number of an entry.
    digest = english_digest([sense.gloss for sense in judged_entry().senses])
    path = tmp_path / "file.tsv"
    path.write_text(
        f"1\t{digest}\tj\t1\ta\n1\t{digest}\tj\t2\tb\n"
        "2\t00000000\tj\t1\tc\n3\t00000000\tj\t1\td\n",
        encoding="UTF-8",
    )
    same, changed, name = (
        judged_entry(),
        judged_entry(),
        judged_entry(entry_type=NAME_ENTRY),
    )
    same.seq, changed.seq, name.seq = "1", "2", "3"
    assert count_outdated([same, changed, name], path) == (1, 1)


def test_judged_output(output_french_complement, output_french_judged):
    combined = entries(output_french_judged, "combined")
    shown = senses(find_entry(combined, "気持ちいい"))
    assert shown[:2] == [
        f"[{mark}] {text}"
        for mark, (_source, _numbers, text) in zip(("jibiki", "wikt"), JUDGED_LINES)
    ]
    assert all(sense.startswith("[en] ") for sense in shown[2:])
    # The other entries are the same as without the file.
    plain = entries(output_french_complement, "combined")
    assert len(combined) == len(plain)
    assert len([new for new in combined if new not in plain]) == 1


def test_judged_needs_lang(tmp_path):
    import jmdict

    with pytest.raises(SystemExit, match="--lang"):
        jmdict.main(["-d", "j", "--judged", str(write_judged(tmp_path, []))])


def test_judged_file():
    # The file of the build: five columns, known sources, sense numbers.
    path = os.path.join(ROOT, "complements", "juge.fre.tsv")
    with open(path, encoding="utf-8") as f:
        for line in f:
            seq, digest, source, numbers, text = line.rstrip("\n").split("\t")
            assert seq.isdigit() and len(digest) == 8 and source in "jwae"
            assert all(number.isdigit() for number in numbers.split(","))
            assert text == text.strip() != ""


# The translations by a model, with placeholders too.


def test_translated(tmp_path):
    # In the order of the English senses.
    path = write_judged(tmp_path, [("2", "texte b"), ("1", "texte a")])
    word = judged_entry()
    assert add_translated([word], path, "fre") == 1
    assert [(s.gloss, s.source, s.lang, s.pos) for s in word.senses[2:]] == [
        (["texte a"], MODEL, "fre", []),
        (["texte b"], MODEL, "fre", []),
    ]


def test_translated_first_sense(tmp_path):
    path = write_judged(tmp_path, [("2", "texte b")])
    word = judged_entry()
    assert add_translated([word], path, "fre") == 0
    assert len(word.senses) == 2


def test_translated_other_senses(tmp_path):
    path = write_judged(tmp_path, [("1", "texte a")], english_digest([["gloss"]]))
    word = judged_entry()
    assert add_translated([word], path, "fre") == 0
    assert len(word.senses) == 2


def test_translated_entries_left_alone(tmp_path):
    # An entry with judged definitions, a name, and another entry.
    path = write_judged(tmp_path, [("1", "texte a")])
    judged = judged_entry()
    judged.senses.append(Sense([], [], ["x"], [], [], "fre", JIBIKI))
    name = judged_entry(entry_type=NAME_ENTRY)
    other = judged_entry()
    other.seq = "2"
    assert add_translated([judged, name, other], path, "fre") == 0
    assert [len(e.senses) for e in (judged, name, other)] == [3, 2, 2]


def test_translated_output(output_french_complement, output_french_translated):
    combined = entries(output_french_translated, "combined")
    shown = senses(find_entry(combined, "気持ちいい"))
    assert shown[:2] == ["[ia] traduction un", "[ia] traduction deux"]
    assert all(sense.startswith("[en] ") for sense in shown[2:])
    plain = entries(output_french_complement, "combined")
    assert len(combined) == len(plain)
    assert len([new for new in combined if new not in plain]) == 1


def test_translated_needs_lang(tmp_path):
    import jmdict

    with pytest.raises(SystemExit, match="--lang"):
        jmdict.main(["-d", "j", "--translated", str(write_judged(tmp_path, []))])


def test_translated_file():
    # The file of the build: four columns, one line for each sense.
    path = os.path.join(ROOT, "complements", "traduction.fre.tsv")
    seen = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            seq, digest, number, text = line.rstrip("\n").split("\t")
            assert seq.isdigit() and len(digest) == 8 and number.isdigit()
            assert text == text.strip() != ""
            assert (seq, number) not in seen
            seen.add((seq, number))


def write_rejected(tmp_path, glosses, digest=None):
    digest = digest or english_digest([["gloss"], ["second", "gloss"]])
    path = tmp_path / "rejets.fre.tsv"
    path.write_text(
        "".join(f"1\t{digest}\t{gloss}\treason\n" for gloss in glosses),
        encoding="UTF-8",
    )
    return path


def french_entry(**kwargs):
    """The entry of judged_entry, with two French senses: un, and deux
    with trois."""
    word = judged_entry(**kwargs)
    word.senses.append(Sense([], [], ["un"], [], [], "fre"))
    word.senses.append(Sense([], [], ["deux", "trois"], [], [], "fre"))
    return word


def french(entry):
    return [sense.gloss for sense in entry.senses if sense.lang == "fre"]


def test_rejected_gloss(tmp_path):
    word = french_entry()
    assert remove_rejected([word], write_rejected(tmp_path, ["trois"]), "fre") == (1, 0)
    assert french(word) == [["un"], ["deux"]]
    assert len(word.senses) == 4


def test_rejected_sense(tmp_path):
    # A sense with no gloss left is gone, and the English ones stay.
    word = french_entry()
    path = write_rejected(tmp_path, ["un", "trois", "gloss"])
    assert remove_rejected([word], path, "fre") == (1, 0)
    assert french(word) == [["deux"]]
    assert [sense.gloss for sense in word.senses[:2]] == [
        ["gloss"],
        ["second", "gloss"],
    ]


def test_rejected_all(tmp_path):
    # The entry is then one with no sense in the language, for the other
    # files.
    word = french_entry()
    path = write_rejected(tmp_path, ["un", "deux", "trois"])
    assert remove_rejected([word], path, "fre") == (1, 1)
    assert french(word) == []
    judged = write_judged(tmp_path, [("j", "1", "texte")])
    assert add_judged([word], judged, "fre") == 1


def test_rejected_entries_left_alone(tmp_path):
    # Other English senses than those that the readers saw, a name with
    # the number of the entry, another entry, and a gloss that isn't there.
    changed, name, other, same = (
        french_entry(),
        french_entry(entry_type=NAME_ENTRY),
        french_entry(),
        french_entry(),
    )
    changed.senses[0] = Sense(["adj-na"], [], ["other"], [], [], "eng")
    other.seq = "2"
    path = write_rejected(tmp_path, ["un", "quatre"])
    assert remove_rejected([changed, name, other], path, "fre") == (0, 0)
    assert all(
        french(word) == [["un"], ["deux", "trois"]] for word in (changed, name, other)
    )
    assert remove_rejected([same], write_rejected(tmp_path, ["quatre"]), "fre") == (
        0,
        0,
    )


def test_rejected_output(output_french, output_french_rejected):
    combined = entries(output_french_rejected, "combined")
    assert senses(find_entry(combined, "テレビ"))[0].endswith(" TV; télévision")
    shown = senses(find_entry(combined, "下さる"))
    assert shown and all(sense.startswith("[en] ") for sense in shown)
    # The other entries are the same as without the file.
    plain = entries(output_french, "combined")
    assert len(combined) == len(plain)
    assert len([new for new in combined if new not in plain]) == 2


def test_rejected_needs_lang(tmp_path):
    import jmdict

    with pytest.raises(SystemExit, match="--lang"):
        jmdict.main(["-d", "j", "--rejected", str(write_rejected(tmp_path, []))])


def test_rejected_file():
    # The file of the build: four columns, each gloss of an entry once, and
    # never edited by hand.
    path = os.path.join(ROOT, "complements", "rejets.fre.tsv")
    seen = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            seq, digest, gloss, reason = line.rstrip("\n").split("\t")
            assert seq.isdigit() and len(digest) == 8
            assert gloss == " ".join(gloss.split()) and reason
            assert (seq, gloss) not in seen
            seen.add((seq, gloss))
    assert seen
