# Étude : couverture française par fréquence

**Résultat : avec tous les compléments, 99,2 % des mots courants ont une définition française, et 99,6 % en pondéré par la fréquence. Les entrées à priorité `nf` sont couvertes à 99,1 % : le manque tient presque entièrement dans les 180 306 entrées sans priorité, que cette mesure ne voit pas.**

Mesures faites le 31 décembre 2026, sur le JMdict du même jour (219 593 entrées) et les trois fichiers de `complements/` (extrait du Wiktionnaire du 18 décembre, jugement et traduction du 31). La mesure du matin, après le palier 2 seul, est gardée en fin d'étude.

## Mesure sur des livres (1er janvier 2027)

**Résultat : dans les livres, environ 92 % des occurrences de mots qui ont une entrée dans JMdict tombent sur une entrée avec une définition française. Les 8 % restants se répartissent sur près de 78 000 entrées sans priorité : aucun petit lot ne les résorbe.**

Les priorités `nf` viennent d'un corpus de presse. Cette mesure utilise à la place les listes de fréquence du *Balanced Corpus of Contemporary Written Japanese* (BCCWJ, NINJAL, 104 millions de mots), qui comptent chaque mot par registre : ici les livres (registres PB, livres publiés, et LB, livres des bibliothèques) et les best-sellers (OB). Ce sont des livres de tous genres, pas seulement des romans. Les listes sont libres pour la recherche et l'enseignement, et leur redistribution est interdite : elles restent hors du dépôt, comme la liste des entrées en anglais seul qui en est tirée. Source : 『現代日本語書き言葉均衡コーパス』長単位語彙表 ver.1.0 et 短単位語彙表 ver.1.0.

`tools/measure_books.py` rattache chaque mot d'une liste (un lemme d'UniDic et sa lecture) à une entrée de JMdict, et écarte les particules, les auxiliaires et les noms propres. Mesure sur le JMdict du 31 décembre 2026 et les trois fichiers de `complements/` :

| Liste, registre | Occurrences | Avec français | dont JMdict | Wiktionnaire | jugées | `[ia]` | Anglais seul | Hors JMdict |
|---|---|---|---|---|---|---|---|---|
| Unités longues, livres | 23,0 M | 83,6 % | 74,4 % | 3,2 % | 3,2 % | 2,8 % | 7,4 % | 9,0 % |
| Unités longues, best-sellers | 1,5 M | 87,6 % | 79,2 % | 2,9 % | 2,9 % | 2,5 % | 6,6 % | 5,9 % |
| Unités courtes, livres | 33,1 M | 93,8 % | 84,4 % | 2,8 % | 4,1 % | 2,5 % | 5,1 % | 1,1 % |
| Unités courtes, best-sellers | 2,0 M | 94,8 % | 86,7 % | 2,3 % | 3,8 % | 2,0 % | 4,5 % | 0,7 % |

Les unités longues sont des mots entiers (自然体), tels qu'un lecteur les cherche ; c'est la mesure à retenir. Leur part « hors JMdict » est faite de composés libres, dont les éléments ont une entrée (自分達, 二年, 理解出来る, 患者さん). Les unités courtes découpent ces composés (自然 et 体) : elles comptent comme des mots des affixes d'un kanji qu'on ne cherche pas seuls, et donnent une borne haute. Parmi les occurrences rattachées à une entrée, la part avec français est de 91,9 % dans les livres et de 93,0 % dans les best-sellers (unités longues).

Ce qui reste en anglais, dans les livres (unités longues) :

- 77 883 entrées, dont 130 courantes et 127 à priorité `nf` ; les autres n'ont aucune priorité, et portent presque tout le poids (7,3 points sur 7,4) ;
- les plus fréquentes sont des formes potentielles qui ont leur propre entrée (言える, 行ける, 思える, 使える), des mots du récit (御座る, 儂, 窺う, 斯く) et des composés réguliers (作り方, 十年, 三十分) ;
- le gain est lent : donner une définition française aux 500 entrées les plus fréquentes ferait passer la couverture de 83,6 % à 84,8 %, aux 5 000 premières à 87,1 %, aux 20 000 premières à 89,4 %, et à toutes à 91,0 %.

Limites : le rattachement d'un lemme à une entrée se fait par graphie, lecture et catégorie, et choisit l'entrée la plus prioritaire en cas d'homographes ; BCCWJ compte environ 2 % d'erreurs d'analyse ; les livres du corpus datent de 1976 à 2005.

```sh
python3 tools/measure_books.py JMdict.gz cache/bccwj/luw2.zip complements/wiktionnaire.fre.tsv \
  complements/juge.fre.tsv complements/traduction.fre.tsv cache/bccwj/anglais-seul.tsv
```

## Méthode

JMdict classe les 24 000 mots les plus fréquents d'un corpus de presse en 48 tranches de 500 mots, de `nf01` (les 500 premiers) à `nf48`. Une entrée est dite courante quand elle porte une des priorités `news1`, `ichi1`, `spec1` ou `gai1`.

Une entrée est comptée couverte par une source quand le build lui donne une définition de cette source, selon les règles de `complement.py` telles que `fidelity.py` les vérifie. Les sources s'appliquent dans l'ordre du build : un sens français de JMdict, puis une définition du Wiktionnaire, puis une définition jugée, puis une traduction par modèle ; une entrée servie par une source n'est pas offerte à la suivante.

La ligne pondérée estime la part des mots rencontrés dans un texte : chaque entrée pèse 1/rang (loi de Zipf), avec le milieu de sa tranche pour rang. Cette estimation dépend de cette loi et ne voit que les entrées à priorité `nf` — un corpus de presse, et non les livres que ce dictionnaire sert. Elle sature dès que ces entrées sont toutes couvertes : une liste de fréquence tirée de romans dirait ce que pèsent réellement les autres entrées, et elle reste à trouver.

## Résultats après le palier 5b (31 décembre 2026)

Le palier 5b a traduit par un modèle ce que le palier 5a laissait en anglais. Seules les lignes qui changent de façon visible sont reprises.

| Groupe | Entrées | Avec français | dont JMdict | Wiktionnaire | jugées | traduites `[ia]` |
|---|---|---|---|---|---|---|
| Toutes les entrées | 219 593 | 38 980 (17,8 %) | 7,0 % | 4,4 % | 2,9 % | 3,5 % |
| Entrées avec une priorité `nf` | 22 430 | 22 233 (99,1 %) | 46,6 % | 6,2 % | 21,4 % | 24,8 % |
| Rangs 12 001 à 24 000 (`nf25`–`nf48`) | 10 751 | 10 610 (98,7 %) | 31,5 % | 7,2 % | 27,6 % | 32,4 % |
| Pondéré par 1/rang | – | 99,6 % | | | | |

Il reste 180 613 entrées sans français : 168 courantes, 139 à priorité `nf` non courantes, 180 306 sans priorité. L'estimation pondérée est saturée : elle ne dira plus rien des paliers suivants.

## Résultats après le palier 5a (31 décembre 2026, avant le palier 5b)

Le palier 5a a fait passer par le juge les entrées à priorité `nf` non courantes. Seules les lignes qui changent de façon visible sont reprises ; les autres sont celles du tableau suivant.

| Groupe | Entrées | Avec français | dont JMdict | Wiktionnaire | jugées | traduites `[ia]` |
|---|---|---|---|---|---|---|
| Toutes les entrées | 219 593 | 35 536 (16,2 %) | 7,0 % | 4,4 % | 2,9 % | 2,0 % |
| Entrées avec une priorité `nf` | 22 430 | 18 789 (83,8 %) | 46,6 % | 6,2 % | 21,4 % | 9,5 % |
| Rangs 12 001 à 24 000 (`nf25`–`nf48`) | 10 751 | 7 172 (66,7 %) | 31,5 % | 7,2 % | 27,6 % | 0,4 % |
| Pondéré par 1/rang | – | 96,1 % | | | | |

Il reste 184 057 entrées sans français : 168 courantes, 3 583 à priorité `nf` non courantes, 180 306 sans priorité.

## Résultats après les paliers 3 et 4 (31 décembre 2026, avant le palier 5a)

| Groupe | Entrées | Avec français | dont JMdict | Wiktionnaire | jugées | traduites `[ia]` |
|---|---|---|---|---|---|---|
| Toutes les entrées | 219 593 | 32 632 (14,9 %) | 7,0 % | 4,4 % | 1,6 % | 2,0 % |
| Entrées courantes | 20 979 | 20 811 (99,2 %) | 54,4 % | 8,0 % | 16,3 % | 20,5 % |
| Entrées avec une priorité `nf` | 22 430 | 15 885 (70,8 %) | 46,6 % | 6,2 % | 8,5 % | 9,5 % |
| Rangs 1 à 1 000 (`nf01`–`nf02`) | 993 | 991 (99,8 %) | 89,1 % | 2,6 % | 4,4 % | 3,6 % |
| Rangs 1 001 à 2 000 (`nf03`–`nf04`) | 984 | 983 (99,9 %) | 81,4 % | 3,6 % | 6,7 % | 8,2 % |
| Rangs 2 001 à 4 000 (`nf05`–`nf08`) | 1 961 | 1 953 (99,6 %) | 72,6 % | 4,1 % | 10,2 % | 12,6 % |
| Rangs 4 001 à 6 000 (`nf09`–`nf12`) | 1 958 | 1 948 (99,5 %) | 61,1 % | 6,2 % | 15,4 % | 16,8 % |
| Rangs 6 001 à 12 000 (`nf13`–`nf24`) | 5 783 | 5 741 (99,3 %) | 47,8 % | 6,2 % | 21,2 % | 24,1 % |
| Rangs 12 001 à 24 000 (`nf25`–`nf48`) | 10 751 | 4 269 (39,7 %) | 31,5 % | 7,2 % | 0,6 % | 0,4 % |
| Pondéré par 1/rang | – | 93,2 % | | | | |

## Lecture (avant le palier 5a)

- Les rangs jusqu'à 12 000 sont quasi couverts (99,3 % et plus). Tout le résidu à priorité `nf` tient dans la bande des rangs 12 001 à 24 000 : 6 482 entrées sans français, presque toutes non courantes.
- Il reste 186 961 entrées sans français : 168 courantes, 6 487 à priorité `nf` non courantes, 180 306 sans priorité `nf` ni « courant ».
- Sur ces restes, Jibiki offrirait un candidat à 4 467 des 6 487 entrées `nf` (69 %) et à 37 167 des 180 306 autres (21 %), pour 8 472 et 197 431 sens anglais à traduire ([étude Jibiki](jibiki.md)).
- Le passage de 93,2 % à 100 % en pondéré saturerait surtout l'estimateur : les rangs `nf` viennent d'un corpus de presse. Le poids réel des 180 306 entrées sans priorité dans la lecture de livres ne se mesure qu'avec une liste de fréquence tirée de romans.

La mesure se reproduit avec :

```sh
python3 tools/measure_frequency.py JMdict.gz complements/wiktionnaire.fre.tsv \
  complements/juge.fre.tsv complements/traduction.fre.tsv
```

## Première mesure (31 décembre 2026, après le palier 2 seul)

**Avec le Wiktionnaire, 62,4 % des mots courants ont une définition française, contre 54,4 % avec JMdict seul. L'objectif de 90 % n'est atteint que pour les 1 000 mots les plus fréquents.** Le manque se concentre dans les mots de rang 6 000 et au-delà.

Mesure faite le 31 décembre 2026 sur le même JMdict, avant les paliers 3 et 4 ; les règles sont celles du paragraphe « Méthode » avec le seul fichier du Wiktionnaire.

| Groupe | Entrées | Français de JMdict | Wiktionnaire | Les deux |
|---|---|---|---|---|
| Toutes les entrées | 219 593 | 15 336 (7,0 %) | 9 583 (4,4 %) | 24 919 (11,3 %) |
| Entrées courantes | 20 979 | 11 411 (54,4 %) | 1 687 (8,0 %) | 13 098 (62,4 %) |
| Entrées avec une priorité `nf` | 22 430 | 10 460 (46,6 %) | 1 397 (6,2 %) | 11 857 (52,9 %) |
| Rangs 1 à 1 000 (`nf01`–`nf02`) | 993 | 885 (89,1 %) | 26 (2,6 %) | 911 (91,7 %) |
| Rangs 1 001 à 2 000 (`nf03`–`nf04`) | 984 | 801 (81,4 %) | 35 (3,6 %) | 836 (85,0 %) |
| Rangs 2 001 à 4 000 (`nf05`–`nf08`) | 1 961 | 1 424 (72,6 %) | 81 (4,1 %) | 1 505 (76,7 %) |
| Rangs 4 001 à 6 000 (`nf09`–`nf12`) | 1 958 | 1 196 (61,1 %) | 121 (6,2 %) | 1 317 (67,3 %) |
| Rangs 6 001 à 12 000 (`nf13`–`nf24`) | 5 783 | 2 764 (47,8 %) | 358 (6,2 %) | 3 122 (54,0 %) |
| Rangs 12 001 à 24 000 (`nf25`–`nf48`) | 10 751 | 3 390 (31,5 %) | 776 (7,2 %) | 4 166 (38,7 %) |
| Pondéré par 1/rang | – | 73,5 % | – | 77,7 % |

La mesure se reproduit avec :

```sh
python3 tools/measure_frequency.py JMdict.gz complements/wiktionnaire.fre.tsv
```
