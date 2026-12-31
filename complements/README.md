# Compléments de définitions

Ce dossier contient les définitions françaises qui ne viennent pas de JMdict. Le build les affiche, marquées, pour les entrées de JMdict qui n'ont aucune définition française (voir `complement.py` et l'[étude](../docs/etudes/wiktionnaire.md)). Il y a deux fichiers : l'extrait du Wiktionnaire, rattaché aux entrées par des règles, et les définitions qu'un modèle a acceptées une à une pour les entrées qui restaient sans français.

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

## `juge.fre.tsv`

| | |
|---|---|
| Sources | [Jibiki](https://jibiki.fr) (`https://jibiki.fr/data/Jibiki.fr/jibiki.fr_jpn_fra.xml.gz`, licence CC0) et les lignes de `wiktionnaire.fre.tsv` que les règles du build refusent (CC BY-SA 4.0) |
| Date du jugement | 31 décembre 2026, sur le JMdict du même jour |
| Contenu | 2 814 définitions pour 2 356 entrées courantes : 2 603 de Jibiki, 211 du Wiktionnaire |
| Marque dans le dictionnaire | `[jibiki]` ou `[wikt]`, selon la source |

Chaque ligne est une définition qu'un modèle, utilisé comme juge, a acceptée pour une entrée de JMdict en la comparant aux sens anglais de cette entrée. Le modèle n'écrit et ne corrige rien : il accepte ou rejette, selon la consigne `tools/judge_prompt.md`. Les textes sont ceux des sources, y compris les marques de genre de Jibiki (`{m.}`, `{f.}`). Le fichier ne se modifie pas à la main.

Le fichier est produit par `tools/judge_export.py`, à partir des verdicts du dossier `judge/` (non versionné) :

```sh
python3 tools/judge_prepare.py JMdict.gz complements/wiktionnaire.fre.tsv jibiki.fr_jpn_fra.xml.gz judge
# lecture des lots de judge/batches par les juges, puis :
python3 tools/judge_collect.py judge
python3 tools/judge_appeal.py judge
# seconde lecture des lots de judge/appeal/batches par deux juges, puis :
python3 tools/judge_collect.py judge/appeal 2
python3 tools/judge_export.py JMdict.gz judge > complements/juge.fre.tsv
```

Une ligne par définition, cinq colonnes séparées par des tabulations :

1. le numéro de l'entrée dans JMdict (`ent_seq`) ;
2. une empreinte des sens anglais que le juge a lus (`english_digest` dans `complement.py`) ;
3. la source : `j` pour Jibiki, `w` pour le Wiktionnaire ;
4. les numéros des sens anglais que la définition rend, séparés par des virgules ;
5. le texte.

Au build, une entrée ne reçoit ces définitions que si elle n'a aucune définition française (ni de JMdict, ni par les règles du Wiktionnaire), si ses sens anglais ont toujours la même empreinte, et si une de ses définitions rend son premier sens anglais ; elle les reçoit alors toutes. 2 192 entrées sont dans ce cas sur le JMdict du 31 décembre 2026, avec 2 623 définitions. Quand JMdict modifie les sens anglais d'une entrée, ses définitions jugées ne sont plus affichées : il faut les faire juger à nouveau.
