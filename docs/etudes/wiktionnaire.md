# Étude : compléter JMdict avec le Wiktionnaire francophone

**Décision : non retenu pour la version 1.** Les définitions du Wiktionnaire sont actuelles et justes, mais le gain est faible : la couverture française passerait de 7,0 % à environ 9 % des entrées, et de 54,4 % à environ 60 % des mots courants. La question pourra être rouverte après la version 1.

Étude faite le 30 décembre 2026.

## La source

[Kaikki.org](https://kaikki.org/frwiktionary/) publie une extraction structurée du Wiktionnaire francophone. Le fichier des mots japonais est au format JSONL, un enregistrement par mot et par catégorie grammaticale.

Fichier étudié : `https://kaikki.org/frwiktionary/Japonais/kaikki.org-dictionary-Japonais.jsonl` (99 Mo).

Le Wiktionnaire est sous licence CC BY-SA, comme JMdict. La version exacte de la licence et sa compatibilité avec la CC BY-SA 4.0 de l'EDRDG restent à vérifier avant toute intégration.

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

## Conditions d'une intégration future

Si la question est rouverte, l'intégration devrait respecter ces règles pour ne pas affaiblir l'exigence de précision :

- ne garder que les graphies qui correspondent à une seule entrée JMdict et à une seule fiche du Wiktionnaire ;
- écarter les sens étiquetés `obsolete`, `dated` ou `archaic` ;
- afficher la source de chaque définition, et garder la définition anglaise de JMdict à côté ;
- citer le Wiktionnaire et respecter sa licence.

Le coût est un second analyseur, une logique de rapprochement et ses tests, pour environ 4 300 entrées, alors que 40 % des mots courants resteraient en anglais.

La mesure se reproduit avec `tools/measure_wiktionnaire.py`.
