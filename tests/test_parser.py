"""Tests for the JMdict parser in jmdict.py, on small inline documents."""

import gzip

from jmdict import JMdictParser

HEADER = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE JMdict [
<!ENTITY v5k "Godan verb with 'ku' ending">
<!ENTITY n "noun (common) (futsuumeishi)">
<!ENTITY ksb "Kansai-ben">
<!ENTITY v5u "Godan verb with 'u' ending">
<!ENTITY v5u-s "Godan verb with 'u' ending (special class)">
]>
<!-- JMdict created: 2026-01-02 -->
<JMdict>
"""


def parse(tmp_path, body, lang="eng"):
    path = tmp_path / "JMdict_e.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(HEADER + body + "</JMdict>\n")
    parser = JMdictParser(path, lang=lang)
    return parser, parser.parse()


def test_entities_and_date(tmp_path):
    parser, entries = parse(
        tmp_path,
        """<entry><k_ele><keb>書く</keb><ke_pri>ichi1</ke_pri></k_ele>
<r_ele><reb>かく</reb><re_pri>ichi1</re_pri></r_ele>
<sense><pos>&v5k;</pos><dial>&ksb;</dial><gloss>to write</gloss></sense></entry>
""",
    )
    assert parser.tokenizer.created == "2026-01-02"
    [entry] = entries
    [sense] = entry.senses
    # POS and dialect go back to their entity names.
    assert sense.pos == ["v5k"]
    assert sense.dial == ["ksb"]
    assert sense.gloss == ["to write"]
    assert [o.value for o in entry.orthos] == ["書く", "かく"]
    assert "書いた" in entry.orthos[0].inflgrps["v5k"]
    assert "かいた" in entry.orthos[1].inflgrps["v5k"]


# The layout of JMdict.gz: the senses in other languages come after the
# English ones, with glosses only. <lsource> has an xml:lang too, for the
# language the word comes from, and some senses are empty.
MULTILINGUAL = """<entry><k_ele><keb>書く</keb><ke_pri>ichi1</ke_pri></k_ele>
<r_ele><reb>かく</reb><re_pri>ichi1</re_pri></r_ele>
<sense><pos>&v5k;</pos><lsource xml:lang="dut">x</lsource><gloss>to write</gloss></sense>
<sense><gloss xml:lang="ger">schreiben</gloss></sense>
<sense></sense>
<sense><gloss xml:lang="fre">écrire</gloss><gloss xml:lang="fre">rédiger</gloss></sense>
</entry>
"""


def test_english_only(tmp_path):
    _, [entry] = parse(tmp_path, MULTILINGUAL)
    [sense] = entry.senses
    assert sense.gloss == ["to write"]
    assert sense.lang == "eng"


def test_target_language(tmp_path):
    _, [entry] = parse(tmp_path, MULTILINGUAL, lang="fre")
    assert [(s.lang, s.gloss) for s in entry.senses] == [
        ("eng", ["to write"]),
        ("fre", ["écrire", "rédiger"]),
    ]
    # The French sense has no POS, and the inflections come from the
    # English ones.
    assert entry.senses[1].pos == []
    _, [english] = parse(tmp_path, MULTILINGUAL)
    assert [o.inflgrps for o in entry.orthos] == [o.inflgrps for o in english.orthos]


def test_sense_in_several_languages(tmp_path, capsys):
    # Not in JMdict, which has one language per sense: keep the glosses in
    # the language of the first one.
    _, [entry] = parse(
        tmp_path,
        """<entry><r_ele><reb>かく</reb></r_ele>
<sense><gloss>to write</gloss><gloss xml:lang="fre">écrire</gloss></sense></entry>
""",
        lang="fre",
    )
    [sense] = entry.senses
    assert (sense.lang, sense.gloss) == ("eng", ["to write"])
    assert "écrire" in capsys.readouterr().err


def test_katakana_is_not_inflected(tmp_path, capsys):
    # The POS doesn't match the る ending, so trying to inflect warns.
    _, [entry] = parse(
        tmp_path,
        """<entry><r_ele><reb>ググる</reb></r_ele><r_ele><reb>ググル</reb></r_ele>
<sense><pos>&v5k;</pos><gloss>to google</gloss></sense></entry>
""",
    )
    warnings = capsys.readouterr().err
    assert "ググる" in warnings
    # The all-katakana spelling is skipped.
    assert "ググル" not in warnings
    assert [o.inflgrps for o in entry.orthos] == [{}, {}]


def test_inflection_group_order(tmp_path):
    # The inflection groups follow the order of the POS in the senses.
    # Both orders in one run: a set would get one of them wrong.
    _, [first, second] = parse(
        tmp_path,
        """<entry><r_ele><reb>いとう</reb></r_ele>
<sense><pos>&v5u;</pos><gloss>a</gloss></sense>
<sense><pos>&v5u-s;</pos><gloss>b</gloss></sense></entry>
<entry><r_ele><reb>とう</reb></r_ele>
<sense><pos>&v5u-s;</pos><pos>&n;</pos><gloss>a</gloss></sense>
<sense><pos>&v5u;</pos><gloss>b</gloss></sense></entry>
""",
    )
    assert list(first.orthos[0].inflgrps) == ["v5u", "v5u-s"]
    assert list(second.orthos[0].inflgrps) == ["v5u-s", "v5u"]


def test_uncommon_kanji_pruning(tmp_path):
    _, [common, rare] = parse(
        tmp_path,
        """<entry><k_ele><keb>外</keb><ke_pri>ichi1</ke_pri></k_ele>
<r_ele><reb>そと</reb><re_pri>ichi1</re_pri></r_ele>
<sense><pos>&n;</pos><gloss>outside</gloss></sense></entry>
<entry><k_ele><keb>外</keb></k_ele><k_ele><keb>他</keb><ke_pri>ichi1</ke_pri></k_ele>
<r_ele><reb>ほか</reb><re_pri>ichi1</re_pri></r_ele>
<sense><pos>&n;</pos><gloss>other</gloss></sense></entry>
""",
    )
    assert [o.value for o in common.orthos] == ["外", "そと"]
    # 外 is a common spelling of そと but not of ほか.
    assert [o.value for o in rare.orthos] == ["他", "ほか"]


def test_max_entries(tmp_path):
    path = tmp_path / "JMdict_e.gz"
    body = "".join(
        f"<entry><r_ele><reb>{kana}</reb></r_ele><sense><gloss>x</gloss></sense></entry>"
        for kana in "あいう"
    )
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(HEADER + body + "</JMdict>\n")
    assert len(JMdictParser(path, max_entries=2).parse()) == 2
