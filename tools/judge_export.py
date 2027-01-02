"""Write the file of the definitions that the judges accepted.

Usage: python3 tools/judge_export.py JMdict.gz [KEPT.tsv] DIR... > NEW.tsv

Each DIR is a directory of tools/judge_prepare.py or of
tools/judge_translations.py, after tools/judge_collect.py has written
DIR/accepted.tsv and, for the second reading of tools/judge_appeal.py,
DIR/appeal/accepted.tsv. JMdict.gz is the file that the batches were
prepared from. KEPT.tsv is an earlier export (complements/juge.fre.tsv):
its lines are printed as they are, with the digests that they have, but
for those of the entries with an accepted definition in a DIR. That is how
a lot is added once JMdict has changed: the earlier definitions stay tied
to the senses that their judges read. Never redirect the output to
KEPT.tsv itself: the shell would empty it first.

The output has one line per accepted definition, with five columns
separated by tabs: the ent_seq of the JMdict entry, a digest of the English
senses that the judges read (see english_digest in complement.py: a
definition is not shown once those senses have changed), the source (j for
Jibiki, w for the French Wiktionary, a and e for the translation tables of
the Japanese and English Wiktionaries), the numbers of the English senses
that the definition covers, separated by commas, and the text, as it is in
the source. The lines are in the order of the entries, and for each entry
in the order of the directories and of the candidates, those of a second
reading after the first.

A one-off script, not part of the build.
"""

import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from complement import english_digest
from fidelity import read_entries

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

if len(sys.argv) < 3:
    sys.exit(__doc__)
jmdict_path, *directories = sys.argv[1:]

kept = []  # the lines of earlier exports
for given in directories:
    if os.path.isfile(given):
        with open(given, encoding="UTF-8") as f:
            kept.extend(line.rstrip("\n").split("\t") for line in f)
directories = [given for given in directories if not os.path.isfile(given)]

lines = []
for path in (
    os.path.join(directory, *names)
    for directory in directories
    for names in (("accepted.tsv",), ("appeal", "accepted.tsv"))
):
    if os.path.exists(path):
        with open(path, encoding="UTF-8") as f:
            lines.extend(line.rstrip("\n").split("\t") for line in f)
wanted = {line[0] for line in lines}

digests = {}
entry: ET.Element
for entry in read_entries(jmdict_path):
    seq = entry.findtext("ent_seq")
    if seq in wanted:
        digests[seq] = english_digest(
            [
                [
                    gloss.text or ""
                    for gloss in sense.iter("gloss")
                    if gloss.get(XML_LANG, "eng") == "eng"
                ]
                for sense in entry.iter("sense")
            ]
        )

printed = [line for line in kept if line[0] not in wanted]
printed.extend(
    (seq, digests[seq], source, numbers, text) for seq, source, numbers, text in lines
)
for line in sorted(printed, key=lambda line: int(line[0])):
    print("\t".join(line))
