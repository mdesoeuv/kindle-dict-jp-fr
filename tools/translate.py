"""Have a model translate the English senses of the entries that are
still in English only, and have another one check each translation.

Usage: python3 tools/translate.py prepare JMdict.gz
           complements/wiktionnaire.fre.tsv complements/juge.fre.tsv DIR
           [ENTRIES_PER_BATCH [SELECTION]]
       python3 tools/translate.py check DIR
       python3 tools/translate.py export JMdict.gz DIR...
           > complements/traduction.fre.tsv

This is the only step where a model writes definitions: the others take
them from a source, as they are. The build marks these translations; it
shows the English senses after them with --english partial or always.

prepare writes DIR/batches/NNN.txt, the entries that the build shows in
English only (no French sense in JMdict, nothing from the two files), and
DIR/keys/NNN.tsv. SELECTION is common (the default), nf, or a file of
rejected glosses, as in tools/judge_prepare.py. Each block of a batch is an entry: its spellings and
readings, then a line for each English sense, with an identifier (s001),
the codes of JMdict in brackets, the glosses and the notes. The translator
(tools/translate_prompt.md) writes DIR/translations/NNN.tsv: the identifier
and the French text of each sense, or ? for a sense it won't translate.

check reads the translations and writes DIR/check/batches/NNN.txt and
DIR/check/keys/NNN.tsv: the same blocks, each English sense (E1) followed
by its translation as a candidate (c001). Every CONTROL_EVERY senses, a
second candidate follows: the translation of a sense of another entry,
which the checker can't tell from the others and must reject. A batch
that check has prepared before is left as it is. The checker
(tools/translate_check_prompt.md), which has not seen the translator's
work, writes DIR/check/verdicts/NNN.tsv: A, or R and a reason, for each
candidate.

export prints the translations of each DIR that the checker accepted, with four
columns separated by tabs: the ent_seq of the entry, the digest of its
English senses (english_digest in complement.py), the number of the
English sense and the text. A file of translations or of verdicts that is
not valid, or verdicts that accept a control, are refused: that batch is
to be done again.

A one-off script, not part of the build.
"""

import glob
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from complement import english_digest
from fidelity import (
    Complement,
    Judged,
    read_entities,
    read_entries,
    read_jmdict,
    read_rejected,
)

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
COMMON = ("news1", "ichi1", "spec1", "gai1")
# The elements of a sense whose codes are shown to the models.
CODES = ("pos", "field", "misc", "dial")
SKIPPED = "?"
REASONS = ("sens", "langue", "doute")
CONTROL_EVERY = 10


def read_columns(path):
    with open(path, encoding="UTF-8") as f:
        return [line.rstrip("\n").split("\t") for line in f]


def write_lines(directory, name, lines):
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, name), "w", encoding="UTF-8") as f:
        f.writelines(line + "\n" for line in lines)


def english_glosses(entry):
    """The English glosses of each sense of an entry of JMdict."""
    return [
        [
            gloss.text or ""
            for gloss in sense.iter("gloss")
            if gloss.get(XML_LANG, "eng") == "eng"
        ]
        for sense in entry.iter("sense")
    ]


def prepare(
    jmdict_path,
    complement_path,
    judged_path,
    directory,
    batch_size=60,
    selection="common",
):
    rejected = frozenset()
    if selection not in ("common", "nf"):
        if not os.path.isfile(selection):
            sys.exit(__doc__)
        rejected = read_rejected(selection)
    complement = Complement(complement_path)
    judged = Judged(judged_path)
    vocabulary = read_jmdict(jmdict_path, "fre", rejected)
    entities = read_entities(jmdict_path)
    entries = []  # (band, number, seq, head, English senses)
    for i, entry in enumerate(read_entries(jmdict_path)):
        priorities = [p.text for p in entry.iter() if p.tag in ("ke_pri", "re_pri")]
        bands = [int(p[2:]) for p in priorities if p.startswith("nf")]
        if selection == "nf":
            # The nf tail: a frequency priority, but not a common word.
            if not bands or any(p in COMMON for p in priorities):
                continue
        elif not any(p in COMMON for p in priorities):
            continue
        if (
            vocabulary.definitions[i]["fre"]
            or complement.expected(vocabulary, i)
            or judged.expected(vocabulary, i)
        ):
            continue
        if rejected and not any(
            gloss.get(XML_LANG) == "fre" for gloss in entry.iter("gloss")
        ):
            continue
        senses = []
        for sense, glosses in zip(entry.iter("sense"), english_glosses(entry)):
            if not glosses:
                continue
            codes = [
                entities.get(code.text, code.text)
                for code in sense
                if code.tag in CODES
            ]
            parts = [f"[{', '.join(codes)}]"] if codes else []
            parts.append("; ".join(" ".join(gloss.split()) for gloss in glosses))
            parts.extend(f"《{note.text}》" for note in sense.iter("s_inf"))
            senses.append(" ".join(parts))
        kebs = vocabulary.spellings[i]["keb"]
        rebs = "; ".join(vocabulary.spellings[i]["reb"])
        head = "; ".join(kebs) + f"【{rebs}】" if kebs else rebs
        entries.append(
            (min(bands, default=99), i, entry.findtext("ent_seq"), head, senses)
        )
    entries.sort(key=lambda entry: entry[:2])
    number = count = 0
    for start in range(0, len(entries), batch_size):
        number = start // batch_size + 1
        lines, keys = [], []
        for _band, _i, seq, head, senses in entries[start : start + batch_size]:
            lines.append(f"# {head}")
            for sense_number, sense in enumerate(senses, 1):
                identifier = f"s{len(keys) + 1:03}"
                lines.append(f"{identifier} {sense}")
                keys.append(f"{identifier}\t{seq}\t{sense_number}")
            lines.append("")
        count += len(keys)
        write_lines(os.path.join(directory, "batches"), f"{number:03}.txt", lines)
        write_lines(os.path.join(directory, "keys"), f"{number:03}.tsv", keys)
    print(f"{len(entries)} entries, {count} senses, in {number} batches")


def read_translations(directory, batch):
    """The translations of a batch, by identifier of a sense, or the reason
    why its file is not valid. None when there is no file."""
    path = os.path.join(directory, "translations", f"{batch}.tsv")
    if not os.path.exists(path):
        return None
    keys = read_columns(os.path.join(directory, "keys", f"{batch}.tsv"))
    lines = read_columns(path)
    if len(lines) != len(keys):
        return f"{len(lines)} lines for {len(keys)} senses"
    for line, key in zip(lines, keys):
        if len(line) != 2 or line[0] != key[0] or not line[1].strip():
            return f"bad line {line!r}, expected {key[0]}"
    return {identifier: " ".join(text.split()) for identifier, text in lines}


def batches(directory):
    return [
        os.path.basename(path)[:-4]
        for path in sorted(glob.glob(os.path.join(directory, "keys", "*.tsv")))
    ]


def check(directory):
    done = {}
    for batch in batches(directory):
        translations = read_translations(directory, batch)
        if isinstance(translations, str):
            print(f"REFUSED translations of batch {batch}: {translations}")
        elif translations:
            done[batch] = translations
    # The texts that the controls are taken from, with their entry.
    pool = []
    for batch, translations in done.items():
        for identifier, seq, _number in read_columns(
            os.path.join(directory, "keys", f"{batch}.tsv")
        ):
            if translations[identifier] != SKIPPED:
                pool.append((seq, translations[identifier]))
    counts = Counter()
    for batch, translations in done.items():
        if os.path.exists(os.path.join(directory, "check", "keys", f"{batch}.tsv")):
            counts["kept"] += 1
            continue
        generator = random.Random(f"2029-{batch}")
        position = 0
        keys = {
            key[0]: key[1:]
            for key in read_columns(os.path.join(directory, "keys", f"{batch}.tsv"))
        }
        with open(
            os.path.join(directory, "batches", f"{batch}.txt"), encoding="UTF-8"
        ) as f:
            shown = f.read().splitlines()
        lines, check_keys = [], []
        for line in shown:
            identifier, _, sense = line.partition(" ")
            if identifier not in keys:
                lines.append(line)
                continue
            seq, number = keys[identifier]
            lines.append(f"E{number} {sense}")
            listed = []
            if translations[identifier] == SKIPPED:
                counts["skipped"] += 1
            else:
                listed.append((number, translations[identifier]))
                position += 1
                if position % CONTROL_EVERY == 0:
                    other, text = generator.choice(pool)
                    if other != seq and text != translations[identifier]:
                        listed.insert(generator.randrange(2), ("x", text))
            for kind, text in listed:
                candidate = f"c{len(check_keys) + 1:03}"
                lines.append(f"{candidate} {text}")
                check_keys.append(f"{candidate}\t{seq}\t{kind}\t{text}")
                counts["controls" if kind == "x" else "translations"] += 1
        write_lines(os.path.join(directory, "check", "batches"), f"{batch}.txt", lines)
        write_lines(
            os.path.join(directory, "check", "keys"), f"{batch}.tsv", check_keys
        )
    print(
        f"{len(done) - counts['kept']} new batches to check: "
        f"{counts['translations']} translations, {counts['controls']} controls; "
        f"{counts['skipped']} senses not translated; {counts['kept']} batches "
        "prepared before, left as they are"
    )


def read_verdicts(path, keys):
    """The verdicts of a file, by candidate (True, or the reason of the
    rejection), or the reason why the file is not valid."""
    lines = read_columns(path)
    if len(lines) != len(keys):
        return f"{len(lines)} lines for {len(keys)} candidates"
    verdicts = {}
    for line, (candidate, _seq, kind, _text) in zip(lines, keys):
        if line[0] != candidate:
            return f"bad line {line!r}, expected {candidate}"
        if line[1:] == ["A"]:
            if kind == "x":
                return f"accepts the control {candidate}"
            verdicts[candidate] = True
        elif len(line) == 3 and line[1] == "R" and line[2] in REASONS:
            verdicts[candidate] = line[2]
        else:
            return f"bad verdict in {line!r}"
    return verdicts


def export(jmdict_path, *directories):
    accepted = []
    counts = Counter()
    refused = False
    for directory, batch in [
        (given, batch)
        for given in directories
        for batch in batches(os.path.join(given, "check"))
    ]:
        keys = read_columns(os.path.join(directory, "check", "keys", f"{batch}.tsv"))
        path = os.path.join(directory, "check", "verdicts", f"{batch}.tsv")
        if not os.path.exists(path):
            sys.stderr.write(f"{directory}, batch {batch}: no verdicts\n")
            continue
        verdicts = read_verdicts(path, keys)
        if isinstance(verdicts, str):
            sys.stderr.write(f"REFUSED {path}: {verdicts}\n")
            refused = True
            continue
        for candidate, seq, kind, text in keys:
            if kind == "x":
                counts["controls rejected"] += 1
            elif verdicts[candidate] is True:
                accepted.append((int(seq), int(kind), text))
                counts["accepted"] += 1
            else:
                counts[f"rejected, {verdicts[candidate]}"] += 1
    wanted = {seq for seq, _number, _text in accepted}
    digests = {}
    for entry in read_entries(jmdict_path):
        seq = int(entry.findtext("ent_seq"))
        if seq in wanted:
            digests[seq] = english_digest(english_glosses(entry))
    for seq, number, text in sorted(accepted):
        print(f"{seq}\t{digests[seq]}\t{number}\t{text}")
    first = {seq for seq, number, _text in accepted if number == 1}
    for name, count in sorted(counts.items()):
        sys.stderr.write(f"{name}: {count}\n")
    sys.stderr.write(
        f"{len(wanted)} entries with an accepted translation, {len(first)} of "
        "them for their first English sense\n"
    )
    sys.exit(1 if refused else 0)


COMMANDS = {
    "prepare": (prepare, (4, 5, 6)),
    "check": (check, (1,)),
    "export": (export, range(2, 100)),
}

if __name__ == "__main__":
    command, counts = COMMANDS.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, ()))
    arguments = sys.argv[2:]
    if len(arguments) not in counts:
        sys.exit(__doc__)
    if command is prepare and len(arguments) > 4:
        arguments[4] = int(arguments[4])
    command(*arguments)
