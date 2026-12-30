"""Tests for the language of the glosses (the --lang option)."""

import os


def test_multilingual_source_in_english(output, output_multilingual):
    # The other languages of JMdict.gz are dropped: the output is the same
    # as from JMdict_e.gz, byte for byte.
    names = sorted(os.listdir(output))
    assert sorted(os.listdir(output_multilingual)) == names
    for name in names:
        assert (output_multilingual / name).read_bytes() == (
            output / name
        ).read_bytes(), name
