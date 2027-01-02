"""Measure the French coverage of the words met in books.

Usage: python3 tools/measure_books.py JMdict.gz BCCWJ_frequencylist_luw2_ver1_0.zip
          complements/wiktionnaire.fre.tsv complements/juge.fre.tsv
          complements/traduction.fre.tsv [LEFT.tsv]

The nf priorities of JMdict come from a newspaper corpus. This uses instead
a word list of the Balanced Corpus of Contemporary Written Japanese (BCCWJ,
NINJAL), which counts each word in books: those that publishers sold (PB)
and those that libraries hold (LB), together here as "books", and
best-sellers (OB). The lists are free for research and education, and must
not be redistributed: download one from the pages that
https://clrd.ninjal.ac.jp/bccwj/freq-list.html links to, and keep it out
of the repository (cache/ is ignored). Cite it as 『現代日本語書き言葉均衡
コーパス』長単位語彙表 ver.1.0 (or 短単位語彙表).

The list of long unit words (luw2: those met twice or more) is the one to
use: its words are whole (自然体), as a reader looks them up. The list of
short unit words (suw) splits them (自然 and 体), so it counts affixes of
one kanji as words; it has the same columns, and is there as a check.

A word of the list is a lemma of UniDic (為る for する) with its reading. It
is matched to the entries of JMdict that have the lemma as a spelling or a
reading, and the reading as a reading; failing that, to those that have
the lemma (for a lemma in kana, its reading will do too; a verb in する of
the long units is the entry of its noun). Of several entries, one whose POS agrees with the one of the
list is taken first, then, for a lemma in kana, one with no kanji, then the
one with the best priority (common, then the lowest nf band, then the
order of the file). Particles and auxiliaries, which a reader doesn't look
up, and proper nouns, which are for JMnedict, are left out.

For each register, this prints the share of the occurrences of the words
whose entry has a French definition, by source (the rules are those of
fidelity.py, as in tools/measure_frequency.py), has English only, or is
not in JMdict; the same by rank in the register; and what translating the
most frequent entries in English only would bring. With LEFT.tsv, it
writes those entries there, by frequency in books: the ent_seq, the
occurrences in books and in best-sellers, the priority, the spellings, the
first English sense, and the word of the list that gives the entry most of
its occurrences (its lemma, reading and part of speech), to check the
matching by. That file is derived from the list: don't commit it either.
tools/lot.py cuts it into lots.

A one-off study script, not part of the build. The results are in
docs/etudes/frequence.md.
"""

import gzip
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fidelity import ENGLISH, POS, SEQ, Complement, Judged, Translated, read_jmdict

COMMON = ("news1", "ichi1", "spec1", "gai1")
LABELS = ("jmdict", "wikt", "juge", "ia")
# The registers: their name and the columns of the list that are summed.
REGISTERS = (
    ("books (PB + LB)", ("PB_frequency", "LB_frequency")),
    ("best-sellers (OB)", ("OB_frequency",)),
)
# The parts of speech that are left out, by the start of the pos column.
SKIPPED = ("助詞", "助動詞", "補助記号", "記号", "空白")
NAMES = "名詞-固有名詞"
# The JMdict POS codes that agree with each part of speech of UniDic, by
# the start of the pos column, as a pattern for the whole code.
POS_PATTERNS = {
    "名詞-数詞": "num|n|ctr",
    "名詞": "n|n-.*|vs|adj-na|adj-no|adv",
    "代名詞": "pn",
    "動詞": "v.*",
    "形容詞": "adj-i.*|aux-adj",
    "形状詞": "adj-na|adj-no|adj-t|adj-nari",
    "副詞": "adv.*",
    "連体詞": "adj-pn|adj-f",
    "接続詞": "conj",
    "感動詞": "int",
    "接尾辞": "suf|n-suf|ctr|aux.*",
    "接頭辞": "pref|n-pref",
}
KANA = re.compile("[\u3041-\u3096\u30a1-\u30fc]+")
SURU = "する"
BANDS = (1000, 2000, 5000, 10000, 20000, 50000)
TOPS = (500, 1000, 2000, 5000, 10000, 20000)


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def main(jmdict_path, list_path, *paths):
    left_path = paths[3] if len(paths) > 3 else None
    vocabulary = read_jmdict(jmdict_path, "fre")
    files = [
        kind(path) for kind, path in zip((Complement, Judged, Translated), paths[:3])
    ]

    # The priority of each entry: not common, and its lowest nf band.
    priority = []
    with gzip.open(jmdict_path, "rb") as f:
        for _event, element in ET.iterparse(f):
            if element.tag != "entry":
                continue
            found = [p.text for p in element.iter() if p.tag in ("ke_pri", "re_pri")]
            bands = [int(p[2:]) for p in found if p.startswith("nf")]
            priority.append(
                (not any(p in COMMON for p in found), min(bands, default=99))
            )
            element.clear()
    assert len(priority) == len(vocabulary.definitions)

    origins = {}

    def origin(i):
        """The source of the French definition of an entry, None for none."""
        if i not in origins:
            origins[i] = None
            if vocabulary.definitions[i]["fre"]:
                origins[i] = 0
            else:
                for k, source in enumerate(files):
                    if source.expected(vocabulary, i):
                        origins[i] = k + 1
                        break
        return origins[i]

    def match(lemma, reading, pos):
        """The entry of JMdict for a word of the list, or None."""
        in_kana = bool(KANA.fullmatch(lemma))
        found = vocabulary.index.get(lemma)
        if not found and in_kana:
            # The index has the readings as JMdict writes them.
            found = vocabulary.index.get(hiragana(lemma)) or vocabulary.index.get(
                reading
            )
        if not found and lemma.endswith(SURU) and reading.endswith(SURU):
            # A long unit: the verb of a noun that takes suru.
            return match(lemma[: -len(SURU)], reading[: -len(SURU)], "名詞")
        found = found or ()
        with_reading = [
            i for i in found if reading in map(hiragana, vocabulary.spellings[i]["reb"])
        ]
        pattern = next(
            (p for start, p in POS_PATTERNS.items() if pos.startswith(start)), "(?!)"
        )

        def order(i):
            agrees = any(
                code == "exp" or re.fullmatch(pattern, code)
                for code in vocabulary.definitions[i][POS]
            )
            kanji = in_kana and bool(vocabulary.spellings[i]["keb"])
            return (not agrees, kanji, priority[i], i)

        return min(with_reading or found, key=order, default=None)

    # For each register, the occurrences of each entry, of the words with
    # no entry, and of the words left out.
    counts = [defaultdict(int) for _ in REGISTERS]
    unmatched = [defaultdict(int) for _ in REGISTERS]
    skipped = [defaultdict(int) for _ in REGISTERS]
    words = {}  # the most frequent word of the list matched to each entry
    with zipfile.ZipFile(list_path) as archive:
        [name] = archive.namelist()
        with io.TextIOWrapper(archive.open(name), encoding="UTF-8") as f:
            header = f.readline().rstrip("\n").split("\t")
            columns = [
                [header.index(column) for column in names] for _, names in REGISTERS
            ]
            for line in f:
                cells = line.rstrip("\n").split("\t")
                pos = cells[3]
                # A loanword is "コンピューター-computer".
                lemma = cells[2].split("-")[0]
                kind = (
                    "names"
                    if pos.startswith(NAMES)
                    else "function words"
                    if pos.startswith(SKIPPED)
                    else None
                )
                i = None if kind else match(lemma, hiragana(cells[1]), pos)
                if i is not None:
                    n = sum(int(cells[j] or 0) for j in columns[0] + columns[1])
                    words[i] = max(
                        words.get(i, (0, "")), (n, f"{cells[2]}【{cells[1]}】{pos}")
                    )
                for k, indexes in enumerate(columns):
                    n = sum(int(cells[j] or 0) for j in indexes)
                    if not n:
                        continue
                    if kind:
                        skipped[k][kind] += n
                    elif i is None:
                        unmatched[k][lemma] += n
                    else:
                        counts[k][i] += n

    def share(n, total):
        return f"{100 * n / total:.1f}%"

    for k, (name, _columns) in enumerate(REGISTERS):
        entries = sorted(counts[k], key=lambda i: -counts[k][i])
        missing = sum(unmatched[k].values())
        total = sum(counts[k].values()) + missing
        by_origin = defaultdict(int)
        for i in entries:
            by_origin[origin(i)] += counts[k][i]
        french = sum(n for source, n in by_origin.items() if source is not None)
        print(f"== {name}")
        print(
            f"left out: {skipped[k]['function words']} occurrences of function "
            f"words, {skipped[k]['names']} of proper nouns"
        )
        print(
            f"{total} occurrences of {len(entries) + len(unmatched[k])} words: "
            f"French {share(french, total)} ["
            + ", ".join(
                f"{label}: {share(by_origin[n], total)}"
                for n, label in enumerate(LABELS[: len(files) + 1])
            )
            + f"], English only {share(by_origin[None], total)} "
            f"({sum(origin(i) is None for i in entries)} entries), "
            f"not in JMdict {share(missing, total)} ({len(unmatched[k])} words)"
        )
        top = sorted(unmatched[k], key=lambda lemma: -unmatched[k][lemma])[:15]
        print("  most frequent words not in JMdict: " + " ".join(top))

        first = 0
        for last in (*BANDS, len(entries)):
            band = entries[first:last]
            if not band:
                break
            weight = sum(counts[k][i] for i in band)
            with_french = sum(counts[k][i] for i in band if origin(i) is not None)
            print(
                f"  entries {first + 1}-{min(last, len(entries))} by frequency: "
                f"{share(weight, total)} of the occurrences, French for "
                f"{share(with_french, weight)} of them "
                f"({sum(origin(i) is not None for i in band)} of {len(band)} entries)"
            )
            first = last

        english = [i for i in entries if origin(i) is None]
        print("  English only, by priority in JMdict:")
        for label, keep in (
            ("common", lambda p: not p[0]),
            ("nf, not common", lambda p: p[0] and p[1] < 99),
            ("no priority", lambda p: p[0] and p[1] == 99),
        ):
            group = [i for i in english if keep(priority[i])]
            weight = sum(counts[k][i] for i in group)
            print(f"    {label}: {len(group)} entries, {share(weight, total)}")
        print("  French coverage if the most frequent English-only entries had it:")
        for n in (*TOPS, len(english)):
            gain = sum(counts[k][i] for i in english[:n])
            print(f"    {min(n, len(english))} entries: {share(french + gain, total)}")
            if n >= len(english):
                break
        print()

    if left_path:
        books, best = counts
        english = sorted(
            (i for i in set(books) | set(best) if origin(i) is None),
            key=lambda i: (-books[i], -best[i], i),
        )
        with open(left_path, "w", encoding="UTF-8") as f:
            for i in english:
                not_common, band = priority[i]
                spellings = vocabulary.spellings[i]
                f.write(
                    "\t".join(
                        (
                            vocabulary.definitions[i][SEQ],
                            str(books[i]),
                            str(best[i]),
                            "common"
                            if not not_common
                            else f"nf{band:02}"
                            if band < 99
                            else "-",
                            "; ".join(spellings["keb"] + spellings["reb"]),
                            vocabulary.definitions[i][ENGLISH][0],
                            words[i][1],
                        )
                    )
                    + "\n"
                )
        print(f"{len(english)} entries in English only written to {left_path}")


if __name__ == "__main__":
    if len(sys.argv) not in (6, 7):
        sys.exit(__doc__)
    main(*sys.argv[1:])
