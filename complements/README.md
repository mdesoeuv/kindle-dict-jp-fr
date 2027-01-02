# Compléments de définitions

Ce dossier contient les définitions françaises qui ne viennent pas de JMdict, et la liste des gloses françaises de JMdict que le build écarte (`rejets.fre.tsv`, à la fin). Le build les affiche, marquées, pour les entrées de JMdict qui n'ont aucune définition française (voir `complement.py` et l'[étude](../docs/etudes/wiktionnaire.md)). Il y a trois fichiers : l'extrait du Wiktionnaire, rattaché aux entrées par des règles ; les définitions qu'un modèle a acceptées une à une pour les entrées qui restaient sans français ; et, pour celles qui restaient encore, des traductions écrites par un modèle. Les deux premiers ne contiennent que des textes repris tels quels de leur source ; le troisième est la seule exception.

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
| Sources | [Jibiki](https://jibiki.fr) (`https://jibiki.fr/data/Jibiki.fr/jibiki.fr_jpn_fra.xml.gz`, licence CC0) ; les lignes de `wiktionnaire.fre.tsv` que les règles du build refusent ; les traductions françaises des pages de mots japonais du Wiktionnaire japonais (`https://kaikki.org/jawiktionary/raw-wiktextract-data.jsonl.gz`, extraction du 19 décembre 2026) ; les traductions françaises des tables de traductions du Wiktionnaire anglais (`https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz`, extraction du 30 octobre 2026). Les Wiktionnaires sont sous CC BY-SA 4.0 |
| Date du jugement | 31 décembre 2026, sur le JMdict du même jour (entrées courantes, puis entrées à priorité `nf` non courantes) |
| Contenu | 8 188 définitions pour 6 716 entrées : 8 158 du jugement du 31 décembre (6 691 entrées, dont 3 608 courantes : 5 662 de Jibiki, 247 du Wiktionnaire francophone, 253 du Wiktionnaire japonais, 1 996 du Wiktionnaire anglais), et 30 du 2 janvier 2027 (27 de Jibiki, 3 du Wiktionnaire francophone) |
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
# candidats des Wiktionnaires japonais et anglais, pour les entrées encore sans français :
python3 tools/judge_translations.py JMdict.gz complements/wiktionnaire.fre.tsv complements/juge.fre.tsv \
    raw-wiktextract-data.jsonl.gz kaikki.org-dictionary-English.jsonl.gz judge/translations
# lecture des lots de judge/translations/batches par les juges, puis :
python3 tools/judge_collect.py judge/translations
python3 tools/judge_export.py JMdict.gz judge judge/translations > complements/juge.fre.tsv
# entrées à priorité nf non courantes (palier 5a), chaque lot lu par deux juges :
python3 tools/judge_prepare.py JMdict.gz complements/wiktionnaire.fre.tsv jibiki.fr_jpn_fra.xml.gz judge/queue-nf-2 60 nf
python3 tools/judge_collect.py judge/queue-nf-2 2
python3 tools/judge_export.py JMdict.gz judge judge/translations judge/queue-nf-2 > juge.tsv
python3 tools/judge_translations.py JMdict.gz complements/wiktionnaire.fre.tsv juge.tsv \
    raw-wiktextract-data.jsonl.gz kaikki.org-dictionary-English.jsonl.gz judge/queue-nf-2/translations 60 nf
python3 tools/judge_collect.py judge/queue-nf-2/translations 2
python3 tools/judge_export.py JMdict.gz judge judge/translations judge/queue-nf-2 \
    judge/queue-nf-2/translations > complements/juge.fre.tsv
# entrées courantes dont rejets.fre.tsv écarte tout le français (2 janvier 2027), deux juges par lot :
python3 tools/judge_prepare.py JMdict.gz complements/wiktionnaire.fre.tsv jibiki.fr_jpn_fra.xml.gz judge/rejected 60 complements/rejets.fre.tsv
python3 tools/judge_collect.py judge/rejected 2
python3 tools/judge_export.py JMdict.gz judge judge/translations judge/queue-nf-2 \
    judge/queue-nf-2/translations judge/rejected > complements/juge.fre.tsv
```

Pour ces dernières entrées, les tables de traductions des Wiktionnaires japonais et anglais n'ont pas été consultées, et le Jibiki lu est celui du 2 janvier 2027 : 30 définitions de plus, pour 25 entrées.

Depuis le 2 janvier 2027, les [lots mensuels](../docs/lots.md) ajoutent leurs définitions sans récrire les précédentes : `tools/judge_export.py` reçoit le fichier existant avant les dossiers du lot, reprend ses lignes telles quelles, avec leurs empreintes, et ajoute celles du lot (`tools/translate.py export` fait de même pour `traduction.fre.tsv`). Les commandes ci-dessus, qui recalculent toutes les empreintes, ne valent que sur le JMdict du 31 décembre 2026.

`tools/judge_translations.py` lit le fichier `juge.fre.tsv` de l'étape précédente, pour ne proposer des candidats qu'aux entrées qu'il ne sert pas ; le fichier a donc été écrit deux fois, la seconde avec les deux dossiers.

Une ligne par définition, cinq colonnes séparées par des tabulations :

1. le numéro de l'entrée dans JMdict (`ent_seq`) ;
2. une empreinte des sens anglais que le juge a lus (`english_digest` dans `complement.py`) ;
3. la source : `j` pour Jibiki, `w` pour le Wiktionnaire francophone, `a` pour le Wiktionnaire japonais, `e` pour le Wiktionnaire anglais (ces trois dernières sont marquées `[wikt]`) ;
4. les numéros des sens anglais que la définition rend, séparés par des virgules ;
5. le texte.

Au build, une entrée ne reçoit ces définitions que si elle n'a aucune définition française (ni de JMdict, ni par les règles du Wiktionnaire), si ses sens anglais ont toujours la même empreinte, et si une de ses définitions rend son premier sens anglais ; elle les reçoit alors toutes. 6 316 entrées sont dans ce cas sur le JMdict du 31 décembre 2026, avec 7 692 définitions (5 340 de Jibiki, 2 352 des Wiktionnaires). Quand JMdict modifie les sens anglais d'une entrée, ses définitions jugées ne sont plus affichées : il faut les faire juger à nouveau.

## `traduction.fre.tsv`

| | |
|---|---|
| Source | Les sens anglais de JMdict (CC BY-SA 4.0), traduits en français par un modèle |
| Date de la traduction | 31 décembre 2026, sur le JMdict du même jour |
| Contenu | 10 592 traductions pour 7 861 entrées : 10 534 du 31 décembre (7 817 entrées, dont 4 343 courantes), et 58 du 2 janvier 2027, pour 44 entrées courantes |
| Marque dans le dictionnaire | `[ia]` |

C'est le seul fichier du projet dont les textes ont été écrits par un modèle. Chaque ligne est la traduction d'un sens anglais d'une entrée courante, ou à priorité `nf`, que les deux autres fichiers laissent sans français. Un modèle l'a écrite, selon la consigne `tools/translate_prompt.md` ; un second modèle, qui n'a pas vu le travail du premier, l'a acceptée en la comparant au sens anglais, selon la consigne `tools/translate_check_prompt.md`. Le traducteur laisse de côté un sens qu'il ne sait pas rendre avec certitude, et le vérificateur rejette au moindre doute. Une personne n'en a relu que 20, tirées au hasard, le 1er janvier 2027 : toutes sont justes. Le fichier ne se modifie pas à la main : une traduction fausse se retire en refaisant traduire et vérifier son lot.

Le fichier est produit par `tools/translate.py`, à partir des dossiers `judge/model/` et `judge/model-nf/` (non versionnés) :

```sh
python3 tools/translate.py prepare JMdict.gz complements/wiktionnaire.fre.tsv complements/juge.fre.tsv judge/model
# traduction des lots de judge/model/batches, puis :
python3 tools/translate.py check judge/model
# vérification des lots de judge/model/check/batches, puis :
python3 tools/translate.py export JMdict.gz judge/model > complements/traduction.fre.tsv
# entrées à priorité nf non courantes (palier 5b), avec les mêmes étapes :
python3 tools/translate.py prepare JMdict.gz complements/wiktionnaire.fre.tsv complements/juge.fre.tsv judge/model-nf 60 nf
python3 tools/translate.py check judge/model-nf
python3 tools/translate.py export JMdict.gz judge/model judge/model-nf > complements/traduction.fre.tsv
# entrées courantes dont rejets.fre.tsv écarte tout le français, avec les mêmes étapes :
python3 tools/translate.py prepare JMdict.gz complements/wiktionnaire.fre.tsv complements/juge.fre.tsv judge/model-rejected 60 complements/rejets.fre.tsv
python3 tools/translate.py check judge/model-rejected
python3 tools/translate.py export JMdict.gz judge/model judge/model-nf judge/model-rejected > complements/traduction.fre.tsv
```

`check` glisse parmi les traductions à vérifier, tous les dix sens, un témoin : la traduction d'un sens d'une autre entrée, que le vérificateur doit rejeter. `export` refuse un lot dont un témoin a été accepté.

Une ligne par traduction, quatre colonnes séparées par des tabulations :

1. le numéro de l'entrée dans JMdict (`ent_seq`) ;
2. l'empreinte des sens anglais de l'entrée au moment de la traduction (`english_digest` dans `complement.py`) ;
3. le numéro du sens anglais traduit ;
4. le texte.

Au build, une entrée ne reçoit ces traductions que si elle n'a aucune définition française (ni de JMdict, ni des deux autres fichiers), si ses sens anglais ont toujours la même empreinte, et si son premier sens anglais a une traduction ; elle les reçoit alors toutes, dans l'ordre des sens. Un sens dont la traduction a été rejetée n'est affiché qu'en anglais. 7 745 entrées sont dans ce cas sur le JMdict du 31 décembre 2026, avec 10 422 traductions. Quand JMdict modifie les sens anglais d'une entrée, ses traductions ne sont plus affichées : il faut la faire traduire à nouveau.

## `rejets.fre.tsv`

| | |
|---|---|
| Source | Les gloses françaises de JMdict, lues par des modèles |
| Date de la lecture | 2 janvier 2027, sur le JMdict du 31 décembre 2026 (entrées courantes seulement) |
| Contenu | 695 gloses de 588 entrées ; 89 de ces entrées n'ont aucune autre glose française |
| Effet dans le dictionnaire | Ces gloses ne sont pas affichées |

Ce fichier ne contient aucune définition à afficher : c'est la liste des gloses françaises de JMdict que le build écarte, parce qu'elles sont fausses ou trompeuses (« chèque de voyage » pour インチキ, « poupée » pour ドル, « deux points » pour 大腸, d'après l'anglais *colon*). Deux modèles ont lu les gloses séparément, avec la consigne `tools/reject_prompt.md` ; une glose n'est écartée que si les deux la signalent. Ils n'écrivent et ne corrigent rien. Le fichier ne se modifie pas à la main : pour garder une glose écartée à tort, ou en écarter une autre, il faut refaire lire l'entrée.

```sh
python3 tools/reject.py prepare JMdict.gz judge/reject
# première lecture des lots de judge/reject/batches (verdicts dans judge/reject/verdicts), puis :
python3 tools/reject.py second judge/reject
# seconde lecture des lots de judge/reject/second/batches, puis :
python3 tools/reject.py export JMdict.gz judge/reject > complements/rejets.fre.tsv
```

Le premier lecteur lit toutes les entrées courantes qui ont du français (11 411 entrées, 27 379 gloses, 104 lots) ; il a signalé 823 gloses dans 679 entrées. Le second relit ces 679 entrées, mêlées à 340 autres, sans savoir lesquelles sont en cause. Des témoins, gloses d'une autre entrée, sont glissés dans les lots : le premier lecteur en a signalé 1 033 sur 1 037, le second 89 sur 90, et `export` refuse une lecture qui en manque plus de 2 %. Parmi les 340 entrées que le premier lecteur ne signalait pas, le second a mis en cause 4 gloses : il reste donc des gloses trompeuses que cette lecture n'a pas vues.

Une ligne par glose, quatre colonnes séparées par des tabulations :

1. le numéro de l'entrée dans JMdict (`ent_seq`) ;
2. l'empreinte des sens anglais que les lecteurs ont vus (`english_digest` dans `complement.py`) ;
3. la glose, telle qu'elle est dans JMdict, aux espaces près ;
4. le motif donné par le premier lecteur, pour qui relit le fichier ; il n'est jamais affiché.

Au build (option `--rejected`), une ligne n'a d'effet que si les sens anglais de l'entrée ont toujours la même empreinte et si la glose est toujours là : une entrée que JMdict corrige retrouve toutes ses gloses. Un sens dont toutes les gloses sont écartées disparaît ; une entrée qui n'a plus de sens français est traitée comme une entrée sans français, et reçoit donc les définitions des trois fichiers ci-dessus si elle en a, ou s'affiche en anglais. Sur le JMdict du 31 décembre 2026, c'est le cas de 89 entrées : 23 reçoivent une définition du Wiktionnaire par les règles du build. Les 66 autres ont été jugées puis traduites le 2 janvier 2027, comme les autres mots sans français (sélection `complements/rejets.fre.tsv` de `tools/judge_prepare.py` et de `tools/translate.py`, dossiers `judge/rejected/` et `judge/model-rejected/`) : 22 ont une définition jugée, 43 une traduction `[ia]`, et une seule (四捨五入) reste en anglais.

## `alignement.fre.tsv`

Pour les entrées de JMdict qui ont moins de sens français que de sens anglais, les sens anglais que le français ne donne pas, selon deux modèles qui ont lu chaque entrée séparément. Le fichier ne contient aucune définition, et le build ne le lit pas encore. Il ne couvre que les 180 entrées du pilote, les plus fréquentes.

| Colonne | Contenu |
|---|---|
| 1 | Numéro de l'entrée dans JMdict (`ent_seq`) |
| 2 | Empreinte de ses sens anglais, comme dans `juge.fre.tsv` |
| 3 | Empreinte de ses sens français, calculée de la même façon |
| 4 | Numéros des sens anglais manquants, séparés par des virgules ; absente s'il n'en manque aucun |

```sh
python3 tools/align.py prepare JMdict.gz judge/align-2 3
# lecture des lots de judge/align-2/batches, chacun par deux lecteurs séparés, puis :
python3 tools/align.py export JMdict.gz judge/align-2 > complements/alignement.fre.tsv
```
