# Compléments de définitions

Ce dossier contient les définitions françaises qui ne viennent pas de JMdict. Le build les affiche, marquées, pour les entrées de JMdict qui n'ont aucune définition française (voir `complement.py` et l'[étude](../docs/etudes/wiktionnaire.md)).

## `wiktionnaire.fre.tsv`

| | |
|---|---|
| Source | [Wiktionnaire](https://fr.wiktionary.org/) francophone, dans l'extraction structurée de [kaikki.org](https://kaikki.org/frwiktionary/) : `https://kaikki.org/frwiktionary/raw-wiktextract-data.jsonl.gz` |
| Date de l'extraction | 18 décembre 2026 (fichier téléchargé le 31 décembre 2026) |
| Licence | CC BY-SA 4.0, celle des textes du Wiktionnaire |
| Contenu | 30 044 lignes : 10 353 définitions de pages de mots japonais et 19 691 traductions |
| Marque dans le dictionnaire | `[wikt]` |

Le fichier est produit par `tools/extract_wiktionnaire.py`, qui ne reformule rien : chaque texte est celui du Wiktionnaire, aux espaces près. Il ne se modifie pas à la main. Une erreur se corrige dans le Wiktionnaire, puis le fichier se régénère :

```sh
python3 tools/extract_wiktionnaire.py raw-wiktextract-data.jsonl.gz > complements/wiktionnaire.fre.tsv
```

Une ligne par définition, six colonnes séparées par des tabulations :

1. le mot japonais ;
2. le genre de définition : `d` pour un sens de la page du mot japonais, `t` pour un mot français dont la page donne le mot japonais comme traduction ;
3. la catégorie grammaticale de la page (du mot japonais pour `d`, du mot français pour `t`), dans les termes de kaikki.org ;
4. les lectures données par la page, en hiragana, séparées par `|` (seulement pour `d`) ;
5. les registres du sens, séparés par des virgules, dans les termes de kaikki.org (`familiar`, `slang`…) ; leurs libellés français sont dans `labels.py` ;
6. le texte : la définition, ou le mot français suivi entre parenthèses du sens que la traduction concerne.

Le fichier contient toutes les définitions exploitables, sans tenir compte de JMdict. Le choix de celles qui sont affichées se fait au build, avec le JMdict du jour.
