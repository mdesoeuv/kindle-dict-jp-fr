"""Tests for the language of the glosses (the --lang option)."""

import os
import re

import pytest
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
        re.sub(r"<[^>]+>|\s+(?= )", "", li).strip()
        for li in re.findall(r"<li>(.*?)</li>", entry, re.DOTALL)
    ]


@pytest.mark.parametrize(
    "fixture,taberu",
    [
        ("output_french", ["v1,vt manger"]),
        (
            "output_french_always",
            [
                "v1,vt manger",
                "[en] v1,vt to eat",
                "[en] v1,vt to live on (e.g. a salary); to live off; to subsist on",
            ],
        ),
    ],
)
def test_french(request, fixture, taberu):
    output = request.getfixturevalue(fixture)
    combined = entries(output, "combined")
    # The POS of the English senses come first.
    assert senses(find_entry(combined, "食べる")) == taberu
    # No French sense: the English ones, marked, in both modes.
    assert senses(find_entry(combined, "食道")) == [
        "[en] n esophagus; oesophagus; gullet"
    ]
    # The names are in English only, and not marked.
    assert senses(find_entry(combined, "田中")) == ["surname,place Tanaka"]


@pytest.mark.parametrize("fixture", ["output_french", "output_french_always"])
def test_french_inflections(request, output, fixture):
    # The same orthographies and inflected forms as in English.
    def index(output):
        return [
            re.findall(r"<idx:orth.*?(?:/>|</idx:orth>)", entry, re.DOTALL)
            for entry in entries(output, "combined")
        ]

    assert index(request.getfixturevalue(fixture)) == index(output)
