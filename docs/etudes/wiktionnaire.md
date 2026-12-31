# Étude : compléter JMdict avec le Wiktionnaire francophone

**Décision : retenu le 31 décembre 2026, avec des règles strictes.** Le dictionnaire affiche une définition du Wiktionnaire, marquée `[wikt]` et suivie des définitions anglaises de JMdict, pour 9 583 entrées que JMdict ne définit qu'en anglais. La couverture française passe de 7,0 % à 11,3 % des entrées, et de 54,4 % à 62,4 % des mots courants.

La première étude, du 30 décembre 2026, concluait « non retenu pour la version 1 » : gain faible pour le coût. La décision a changé quand l'objectif est devenu de couvrir plus de 90 % du vocabulaire courant (voir la [feuille de route](../feuille-de-route.md#enrichissement)). Ses mesures sont conservées ci-dessous ; l'[intégration](#intégration-31-décembre-2026) est décrite à la fin.

## La source

[Kaikki.org](https://kaikki.org/frwiktionary/) publie une extraction structurée du Wiktionnaire francophone. Le fichier des mots japonais est au format JSONL, un enregistrement par mot et par catégorie grammaticale.

Fichier étudié : `https://kaikki.org/frwiktionary/Japonais/kaikki.org-dictionary-Japonais.jsonl` (99 Mo).

Le Wiktionnaire est sous licence CC BY-SA 4.0, la même que celle de l'EDRDG.

| Contenu du fichier | Enregistrements |
|---|---|
| Total | 35 873 |
| Fiches de sinogrammes (un caractère, pas un mot) | 12 790 |
| Formes fléchies de verbes et d'adjectifs (renvois, sans définition propre) | 9 058 |
| Enregistrements avec au moins une définition | 23 627 |
| Mots distincts avec au moins une définition | 21 928 |

Une grande partie du fichier est donc inutilisable ici. Les noms propres (environ 1 900 fiches) sont négligeables face aux 743 712 noms de JMnedict.

## Gain mesuré

La mesure rapproche chaque entrée JMdict sans français d'un enregistrement du Wiktionnaire ayant la même graphie, hors sinogrammes et formes fléchies. Trois critères de rapprochement ont été comparés, du plus strict au plus large.

| Critère de rapprochement | Entrées gagnées | Dont courantes | Couverture totale | Couverture des mots courants |
|---|---|---|---|---|
| JMdict seul | – | – | 7,0 % | 54,4 % |
| La graphie ne correspond qu'à une seule entrée JMdict | 4 336 | 1 033 | 9,0 % | 59,3 % |
| Idem, plus les homographes dont la lecture concorde | 4 918 | 1 173 | 9,2 % | 60,0 % |
| Toute correspondance de graphie | 5 559 | 1 206 | 9,5 % | 60,1 % |

Seul le premier critère est sûr. Pour un mot écrit en kana, la lecture concorde toujours ; elle ne départage donc pas les homographes.

Par ailleurs, 4 409 entrées JMdict qui ont déjà du français existent aussi dans le Wiktionnaire. Elles n'ajoutent pas de couverture.

## Fiabilité

Un échantillon aléatoire de 30 rapprochements donne le tableau suivant.

**Graphie sans homographe : définitions justes et actuelles.**

| Mot | JMdict (anglais) | Wiktionnaire |
|---|---|---|
| 食道 | esophagus | Œsophage |
| 上皇 | retired emperor | Empereur retiré, empereur émérite |
| 免疫療法 | immunotherapy | Immunothérapie |
| ブーブークッション | whoopee cushion | Coussin péteur |

**Homographes : erreurs fréquentes.** Le rapprochement se fait par graphie et non par sens, si bien que la définition peut appartenir à un autre mot :

| Mot | Sens de l'entrée JMdict | Définition du Wiktionnaire |
|---|---|---|
| カバ | cava (vin) | Hippopotame |
| 四月 | four months | Avril |
| 十六日 | fête d'Okinawa | Le seize |

**Plusieurs fiches pour une même graphie.** Même quand JMdict n'a qu'une entrée, le Wiktionnaire en a parfois plusieurs : pour メス, que JMdict définit comme « scalpel », il donne « Scalpel », « Femelle » et « Metz ». Choisir la bonne demande de comparer les sens, ce qui ne s'automatise pas de façon fiable.

**Sens partiels.** Le Wiktionnaire ne donne parfois qu'un des sens du mot. 今や a deux sens dans JMdict (« now », « any moment now ») et un seul ici (« D'ores et déjà, désormais ») ; 偶感 (« random thoughts ») devient « Impression ».

**Mise en forme.** Les définitions sont des phrases, parfois mêlées de notes d'usage (« Note d'usage : … »), et demanderaient un nettoyage.

Les sens vieillis sont étiquetés dans les données (`obsolete` 196 sens, `dated` 147, `archaic` 103) et peuvent être filtrés.

## Conditions fixées par la première étude

L'intégration devait respecter ces règles pour ne pas affaiblir l'exigence de précision :

- ne garder que les graphies qui correspondent à une seule entrée JMdict et à une seule fiche du Wiktionnaire ;
- écarter les sens étiquetés `obsolete`, `dated` ou `archaic` ;
- afficher la source de chaque définition, et garder la définition anglaise de JMdict à côté ;
- citer le Wiktionnaire et respecter sa licence.

Le coût est un second analyseur, une logique de rapprochement et ses tests, pour environ 4 300 entrées, alors que 40 % des mots courants resteraient en anglais.

Ces mesures se reproduisent avec `tools/measure_wiktionnaire.py`.

## Intégration (31 décembre 2026)

Fichier utilisé : `https://kaikki.org/frwiktionary/raw-wiktextract-data.jsonl.gz`, l'extraction complète du Wiktionnaire francophone, datée du 18 décembre 2026. Elle contient, en plus des pages des mots japonais, les pages des mots français avec leurs tables de traductions.

### Deux genres de définitions

- **Définition de la page du mot japonais** (genre `d`). Le texte est une définition rédigée : 食道 → « Œsophage ».
- **Traduction** (genre `t`). Le texte est un mot français dont la page donne le mot japonais comme traduction, suivi entre parenthèses du sens concerné quand la page le précise. 17 718 pages de mots français donnent 22 992 traductions vers 20 399 mots japonais.

`tools/extract_wiktionnaire.py` produit `complements/wiktionnaire.fre.tsv` : 30 044 lignes, dont 10 353 définitions de pages et 19 691 traductions. Il ne reformule rien.

### Règles

À l'extraction, sans regarder JMdict :

- un mot japonais n'est gardé que s'il a une seule fiche, qui n'est ni un nom propre, ni une forme d'un autre mot, ni une fiche de caractère ;
- chaque sens de la fiche doit avoir une seule définition, et aucune ne doit être signalée comme manquante ou à vérifier ;
- les sens et les traductions étiquetés `obsolete`, `dated` ou `archaic` sont écartés, comme les traductions encore « à trier » ;
- les traductions ne sont prises que sur les pages de noms communs, adjectifs, verbes, adverbes, interjections, conjonctions, locutions-phrases et onomatopées, hors formes fléchies.

Au build, avec le JMdict du jour (`complement.py`) :

- l'entrée n'a aucune définition française dans JMdict ;
- la graphie, ou la lecture, n'appartient qu'à une seule entrée de JMdict ;
- la catégorie grammaticale de la page concorde avec une de celles de l'entrée ;
- pour une définition de page, les lectures que la page donne comprennent une de celles de l'entrée ;
- les définitions de page passent avant les traductions, qui ne servent que s'il n'y en a pas ;
- les définitions anglaises de JMdict sont toujours affichées après, marquées `[en]`.

Ces règles répondent aux erreurs relevées par la première étude : カバ (le vin), 四月 et 十六日 sont écartés par la règle de la graphie unique ; メス l'est aussi, et ses trois fiches ne passent pas la règle de la fiche unique. Le contrôle des lectures écarte des erreurs réelles de rapprochement entre un mot en kanji et un homographe du Wiktionnaire.

### Gain mesuré

Sur le JMdict du 31 décembre 2026 (219 593 entrées, 204 257 sans français) :

| Genre | Entrées gagnées | Dont courantes |
|---|---|---|
| Définition de la page du mot japonais | 3 562 | 849 |
| Traduction | 6 021 | 838 |
| Total | 9 583 | 1 687 |

Ces entrées reçoivent 10 494 définitions marquées `[wikt]`. Le détail par tranche de fréquence est dans l'[étude de fréquence](frequence.md).

### Fiabilité

Un échantillon aléatoire de 50 entrées courantes gagnées (25 de chaque genre), comparé aux définitions anglaises de JMdict :

- aucune définition ne porte sur un autre mot ;
- deux ne donnent qu'une partie des sens : ジャンパー → « Blouson. » (JMdict a deux autres sens : « ski jumper » et « jumper lead »), ショート → « court-circuit » et « arrêt-court » (JMdict a trois autres sens, dont « short ») ;
- une est imprécise : レスリング → « catch (Sport) », pour « wrestling » dans JMdict.

Les sens partiels étaient déjà la faiblesse relevée par la première étude. C'est la raison pour laquelle l'anglais reste affiché après chaque définition du Wiktionnaire, et l'introduction du dictionnaire le dit.

`make check` vérifie le résultat : `fidelity.py` relit le fichier du Wiktionnaire, applique les mêmes règles avec son propre code, et exige que chaque entrée affiche exactement les définitions attendues. Sur le build complet du 31 décembre 2026, il trouve zéro écart.
