"""The fixed texts of a dictionary in another language than English: its
titles, and the names of the JMnedict name types, of the JMdict usage
notes (misc) and of the register tags of the Wiktionary.

These are labels, written by hand. No definition belongs here: every gloss
comes from its source as it is.

The languages are JMdict xml:lang codes. A language with no labels, or a
type or note with none, keeps the English text.
"""

import sys

# The Kindle code of each language JMdict has glosses in, for the .opf.
OUT_LANGUAGE = {
    "eng": "en",
    "dut": "nl",
    "fre": "fr",
    "ger": "de",
    "hun": "hu",
    "rus": "ru",
    "slv": "sl",
    "spa": "es",
    "swe": "sv",
}

# The separator of the POS and notes of a sense. The labels have spaces in
# them, unlike the English codes.
TAG_SEPARATOR = {"fre": ", "}

# For each dictionary (jmdict, jmnedict, combined): the title, and the name
# and the line below it on the cover. The titles are short, with the
# direction of the translation first, so that the lists of the Kindle show
# them whole. The cover's font has no accented letters, so its texts have
# none.
TITLES = {
    "fre": {
        "jmdict": ("JP-FR JMdict", "JP-FR", "JMdict"),
        "jmnedict": ("JP-FR JMnedict", "JP-FR", "JMnedict"),
        "combined": ("JP-FR JMdict + JMnedict", "JP-FR", "JMdict + JMnedict"),
    },
}

# The front matter of each dictionary, where there is one in the language.
FRONTMATTER = {
    "fre": {"combined": "Combined-Frontmatter.fr.html"},
}

# The JMnedict name types, by entity name.
NAME_TYPES = {
    "fre": {
        "char": "personnage",
        "company": "entreprise",
        "creat": "créature",
        "dei": "divinité",
        "doc": "document",
        "ev": "événement",
        "fem": "prénom féminin",
        "fict": "fiction",
        "given": "prénom",
        "group": "groupe",
        "leg": "légende",
        "masc": "prénom masculin",
        "myth": "mythologie",
        "obj": "objet",
        "organization": "organisation",
        "oth": "autre",
        "person": "personne",
        "place": "lieu",
        "product": "produit",
        "relig": "religion",
        "serv": "service",
        "ship": "navire",
        "station": "gare",
        "surname": "nom de famille",
        "unclass": "nom non classé",
        "work": "œuvre",
    },
}

# The JMdict usage notes (misc), by entity name. Some are name types too;
# fem is not the same one.
MISC = {
    "fre": {
        "abbr": "abréviation",
        "arch": "archaïque",
        "char": "personnage",
        "chn": "langage enfantin",
        "col": "langue parlée",
        "company": "entreprise",
        "creat": "créature",
        "dated": "vieilli",
        "dei": "divinité",
        "derog": "péjoratif",
        "doc": "document",
        "euph": "euphémisme",
        "ev": "événement",
        "fam": "familier",
        "fem": "langage féminin",
        "fict": "fiction",
        "form": "soutenu ou littéraire",
        "given": "prénom",
        "group": "groupe",
        "hist": "terme historique",
        "hon": "honorifique (sonkeigo)",
        "hum": "humble (kenjougo)",
        "id": "expression idiomatique",
        "joc": "humoristique",
        "leg": "légende",
        "m-sl": "argot des mangas",
        "male": "langage masculin",
        "myth": "mythologie",
        "net-sl": "argot d'Internet",
        "obj": "objet",
        "obs": "obsolète",
        "on-mim": "onomatopée ou mot mimétique",
        "organization": "organisation",
        "oth": "autre",
        "person": "personne",
        "place": "lieu",
        "poet": "poétique",
        "pol": "poli (teineigo)",
        "product": "produit",
        "proverb": "proverbe",
        "quote": "citation",
        "rare": "rare",
        "relig": "religion",
        "sens": "sensible",
        "serv": "service",
        "ship": "navire",
        "sl": "argot",
        "station": "gare",
        "surname": "nom de famille",
        "uk": "s'écrit en général en kana",
        "unclass": "nom non classé",
        "vulg": "vulgaire",
        "work": "œuvre",
        "X": "grossier",
        "yoji": "yojijukugo",
    },
}

# The register tags of the senses of the Wiktionary, by the name that
# kaikki.org gives them: the names that the French Wiktionary uses itself.
WIKTIONARY_TAGS = {
    "fre": {
        "colloquial": "populaire",
        "familiar": "familier",
        "figuratively": "sens figuré",
        "formal": "soutenu",
        "literary": "littéraire",
        "pejorative": "péjoratif",
        "poetic": "poétique",
        "polite": "poli",
        "rare": "rare",
        "slang": "argot",
        "vulgar": "vulgaire",
    },
}

_warned: set[tuple[str, str, str]] = set()


def _label(table, kind, lang, code, english):
    if lang not in table:
        return english
    try:
        return table[lang][code]
    except KeyError:
        if (kind, lang, code) not in _warned:
            _warned.add((kind, lang, code))
            sys.stderr.write(f"warning: no {lang} label for the {kind} {code}\n")
        return english


def name_type_label(lang, code):
    """The label of a JMnedict name type. In English, it is its code."""
    return _label(NAME_TYPES, "name type", lang, code, code)


def misc_label(lang, code, english):
    """The label of a JMdict usage note, given its code and English text."""
    return _label(MISC, "usage note", lang, code, english)


def wiktionary_tag_label(lang, tag):
    """The label of a register tag of a sense of the Wiktionary."""
    return _label(WIKTIONARY_TAGS, "Wiktionary tag", lang, tag, tag)


def titles(lang, dictionary, title, cover_name):
    """The title of a dictionary and the two lines of its cover, or else
    the English ones."""
    return TITLES.get(lang, {}).get(dictionary, (title, cover_name, title))


def frontmatter(lang, dictionary):
    """The front matter file of a dictionary, or None for the English one."""
    return FRONTMATTER.get(lang, {}).get(dictionary)
