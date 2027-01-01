"""Have models tell which English senses of an entry its French senses cover.

Usage: python3 tools/align.py prepare JMdict.gz DIR [NBATCHES [BATCH_SIZE]]
       python3 tools/align.py export JMdict.gz DIR > complements/alignement.fre.tsv

The French senses of JMdict are not aligned with the English ones: an
entry often has fewer of them, covering only part of the meanings. Before
the entries that have some French are completed (with the same tiers as
the ones that had none), a model tells, sense by sense, which English
senses the French already gives. It never writes, corrects or improves a
definition.

prepare writes DIR/batches/NNN.txt and DIR/keys/NNN.tsv for the entries of
JMdict that have French senses, but fewer of them than English ones, in
frequency order (the nf priorities, then the others), so the first batches
matter most; NBATCHES limits their number, for a pilot. Each block of a
batch is an entry: its spellings and readings, then a line for each
English sense, with an identifier (s001), the codes of JMdict in brackets,
the glosses and the notes, and a line for each French sense (F1). The
readers (tools/align_prompt.md), two per batch, write
DIR/verdicts/NNN.NAME.tsv: c (covered), n (not covered) or d (doubt) for
each English sense.

Each batch also has hidden witnesses. One every WITNESS_EVERY entries has
the French senses of another word (kind x: every English sense must be
judged not covered); it has several English senses and fewer French ones,
like a partial entry, so the reader can't tell it from the other entries.
One has the same single sense in both languages (kind y: it must be judged
covered); no partial entry has a single sense, so a reader could tell it
by its shape, and it only catches one who answers n everywhere (JMdict has
too few entries with several senses and an identical one for a better
witness). Both come from entries that are not partial, so none is lost to
the alignment. The keys say which: the identifier, the ent_seq of the
entry, the number of the English sense, the kind (empty for a real one)
and, for a real one, the digests of the English and French senses of the
entry, as the readers see them. A batch that prepare has written before
is written over; read its verdicts again.

export prints complements/alignement.fre.tsv on its standard output: the
ent_seq of every entry read, a digest of its English senses (english_digest
in complement.py), a digest of its French ones (the same formula, on the
French glosses), both from the keys, so they are those of the senses that
the readers read, whatever JMdict.gz has now (keys written before they
had digests get those of JMdict.gz, and an entry that it no longer has is
left out, with a message), and the numbers of its missing senses, separated by
commas: the ones that every reader of its batch judged not covered, in
their order. The readers must be separate agents that don't see each
other's verdicts: a second reading by the same one proves nothing. The
fourth column is left out when the French covers everything. A sense that a reader doubts or judges covered stays in
English, as today. A batch with fewer than two valid verdict files, or one
that fails a witness, is refused, with a message: it is to be read again.

A one-off script, not part of the build.
"""

import glob
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from complement import english_digest
from fidelity import ENGLISH, SEQ, read_entities, read_entries, read_jmdict

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
# The elements of a sense whose codes are shown to the models.
CODES = ("pos", "field", "misc", "dial")
VERDICTS = ("c", "n", "d")
WITNESS_EVERY = 12


def read_columns(path):
    with open(path, encoding="UTF-8") as f:
        return [line.rstrip("\n").split("\t") for line in f]


def write_lines(directory, name, lines):
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, name), "w", encoding="UTF-8") as f:
        f.writelines(line + "\n" for line in lines)


def head_of(entry):
    kebs = [keb.text for keb in entry.iter("keb")]
    rebs = [reb.text for reb in entry.iter("reb")]
    return "; ".join(kebs) + f"【{'; '.join(rebs)}】" if kebs else "; ".join(rebs)


def senses_of(entry, entities):
    """The English and French senses of an entry: for each one, its glosses
    squeezed and joined with '; ', and the line that a batch shows, with
    the codes of JMdict and the notes."""
    english, french = [], []
    for sense in entry.iter("sense"):
        glosses = defaultdict(list)
        for gloss in sense.iter("gloss"):
            glosses[gloss.get(XML_LANG, "eng")].append(
                " ".join((gloss.text or "").split())
            )
        codes = [
            entities.get(code.text, code.text) for code in sense if code.tag in CODES
        ]
        for language, senses in (("eng", english), ("fre", french)):
            if not glosses[language]:
                continue
            text = "; ".join(glosses[language])
            parts = [f"[{', '.join(codes)}]"] if codes else []
            parts.append(text)
            parts.extend(f"《{note.text}》" for note in sense.iter("s_inf"))
            senses.append((text, " ".join(parts)))
    return english, french


def digest(senses):
    """The digest of the senses of an entry in one language, as senses_of
    gives them (english_digest in complement.py)."""
    return english_digest([text] for text, _ in senses)


def collect(jmdict_path):
    """The partial entries of JMdict, in frequency order, the pools of the
    witnesses: the entries with the same single sense in both languages
    (covered), and the ones that are not partial and have several English
    senses, with French ones or not (victims), and the French senses of
    every entry that has some, with its ent_seq (donors)."""
    entities = read_entities(jmdict_path)
    entries, covered, victims, donors = [], [], [], []
    for i, entry in enumerate(read_entries(jmdict_path)):
        english, french = senses_of(entry, entities)
        if not english:
            continue
        priorities = [p.text for p in entry.iter() if p.tag in ("ke_pri", "re_pri")]
        bands = [int(p[2:]) for p in priorities if p.startswith("nf")]
        item = (
            min(bands, default=99),
            i,
            entry.findtext("ent_seq"),
            head_of(entry),
            english,
            french,
        )
        if french:
            donors.append((item[2], french))
        if 0 < len(french) < len(english):
            entries.append(item)
        elif len(french) == 1 and french[0][0] == english[0][0]:
            covered.append(item)
        elif len(english) > 1:
            victims.append(item)
    entries.sort(key=lambda item: item[:2])
    return entries, covered, victims, donors


def donor_french(generator, donors, victim):
    """The French senses of another entry, for a witness: fewer than the
    victim has English senses, as in a partial entry, and none with the
    text of one of them."""
    english = {text.casefold() for text, _ in victim[4]}
    for _ in range(20):
        seq, french = generator.choice(donors)
        french = french[: len(victim[4]) - 1]
        if seq != victim[2] and not any(
            text.casefold() in english for text, _ in french
        ):
            return french
    return None


def prepare(jmdict_path, directory, batches_limit=0, batch_size=60):
    entries, covered, victims, donors = collect(jmdict_path)
    generator = random.Random(2027)
    counts = Counter()
    number = 0
    for start in range(0, len(entries), batch_size):
        number = start // batch_size + 1
        if batches_limit and number > batches_limit:
            number -= 1
            break
        items = [("", item) for item in entries[start : start + batch_size]]
        for _ in range(min(len(items) // WITNESS_EVERY, len(victims))):
            victim = victims.pop(generator.randrange(len(victims)))
            french = donor_french(generator, donors, victim)
            if french:
                items.insert(
                    generator.randrange(len(items) + 1),
                    ("x", (*victim[:5], french)),
                )
                counts["swapped"] += 1
        if covered:
            witness = covered.pop(generator.randrange(len(covered)))
            items.insert(generator.randrange(len(items) + 1), ("y", witness))
            counts["identical"] += 1
        lines, keys = [], []
        for kind, (_band, _i, seq, head, english, french) in items:
            digests = "" if kind else f"\t{digest(english)}\t{digest(french)}"
            lines.append(f"# {head}")
            for sense_number, (_text, line) in enumerate(english, 1):
                identifier = f"s{len(keys) + 1:03}"
                lines.append(f"{identifier} {line}")
                keys.append(f"{identifier}\t{seq}\t{sense_number}\t{kind}{digests}")
                if not kind:
                    counts["senses"] += 1
            for sense_number, (_text, line) in enumerate(french, 1):
                lines.append(f"F{sense_number} {line}")
            lines.append("")
        write_lines(os.path.join(directory, "batches"), f"{number:03}.txt", lines)
        write_lines(os.path.join(directory, "keys"), f"{number:03}.tsv", keys)
    print(
        f"{len(entries)} partial entries, {counts['senses']} English senses, in "
        f"{number} batches; witnesses: {counts['swapped']} with the French of "
        f"another word, {counts['identical']} with the same sense in both "
        f"languages ({len(victims)} and {len(covered)} left in the pools)"
    )


def batches(directory):
    return [
        os.path.basename(path)[:-4]
        for path in sorted(glob.glob(os.path.join(directory, "keys", "*.tsv")))
    ]


def read_verdicts(path, keys):
    """The verdicts of a file, by sense (a value of VERDICTS), or the reason
    why the file is not valid."""
    lines = read_columns(path)
    if len(lines) != len(keys):
        return f"{len(lines)} lines for {len(keys)} senses"
    verdicts = {}
    for line, key in zip(lines, keys):
        if len(line) != 2 or line[0] != key[0] or line[1] not in VERDICTS:
            return f"bad verdict in {line!r}, expected {key[0]}"
        verdicts[key[0]] = line[1]
    return verdicts


def export(jmdict_path, directory):
    # The digests of the senses that the readers read, from the keys.
    digests = {}
    missing = defaultdict(list)
    seen = set()
    counts = Counter()
    refused = False
    for batch in batches(directory):
        keys = read_columns(os.path.join(directory, "keys", f"{batch}.tsv"))
        readers = {}
        for path in sorted(glob.glob(os.path.join(directory, "verdicts", "*.tsv"))):
            if os.path.basename(path).split(".")[0] != batch:
                continue
            verdicts = read_verdicts(path, keys)
            if isinstance(verdicts, str):
                sys.stderr.write(f"REFUSED {path}: {verdicts}\n")
                refused = True
            else:
                readers[os.path.basename(path)[:-4]] = verdicts
        if len(readers) < 2:
            sys.stderr.write(f"REFUSED batch {batch}: {len(readers)} reader(s)\n")
            refused = True
            continue
        witnesses = [
            key
            for key in keys
            if key[3]
            and any(
                reader[key[0]] != ("n" if key[3] == "x" else "c")
                for reader in readers.values()
            )
        ]
        for identifier, _seq, _number, kind, *_digests in witnesses:
            sys.stderr.write(f"REFUSED batch {batch}: witness {identifier} ({kind})\n")
        if witnesses:
            refused = True
            continue
        for identifier, seq, number, kind, *read in keys:
            if kind:
                continue
            seen.add(seq)
            if read:
                digests[seq] = tuple(read)
            if all(reader[identifier] == "n" for reader in readers.values()):
                missing[seq].append(number)
                counts["missing"] += 1
            else:
                counts["covered"] += 1
        counts["batches"] += 1
    if seen - digests.keys():
        # Keys from before they had digests: those of the senses now.
        for definitions in read_jmdict(jmdict_path, "fre").definitions:
            if definitions[SEQ] not in digests:
                digests[definitions[SEQ]] = tuple(
                    english_digest([text] for text in definitions[language])
                    for language in (ENGLISH, "fre")
                )
    for seq in sorted(seen, key=int):
        if seq not in digests:
            sys.stderr.write(f"REFUSED entry {seq}: no longer in {jmdict_path}\n")
            refused = True
            continue
        english, french = digests[seq]
        line = f"{seq}\t{english}\t{french}"
        if missing[seq]:
            line += f"\t{','.join(missing[seq])}"
        print(line)
    sys.stderr.write(
        f"{counts['batches']} batches read, {len(seen)} entries: "
        f"{counts['missing']} senses missing, {counts['covered']} already "
        "covered\n"
    )
    sys.exit(1 if refused else 0)


COMMANDS = {
    "prepare": (prepare, (2, 3, 4)),
    "export": (export, (2,)),
}

if __name__ == "__main__":
    command, counts = COMMANDS.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, ()))
    arguments = sys.argv[2:]
    if len(arguments) not in counts:
        sys.exit(__doc__)
    if command is prepare:
        for position, name in ((2, "batches_limit"), (3, "batch_size")):
            if len(arguments) > position:
                arguments[position] = int(arguments[position])
    command(*arguments)
