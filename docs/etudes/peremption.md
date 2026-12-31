# Étude : péremption des définitions jugées et des traductions

**Résultat : les nouvelles éditions de JMdict font perdre leurs compléments à environ 0,3 % des entrées servies par mois, soit une trentaine sur 10 600, et à 4,0 % en un an. Un mois a fait quatre fois plus (décembre 2026 : 127 entrées). Une reprise par trimestre suffit, à raison d'un à quelques lots.**

## Pourquoi des entrées se perdent

Une définition jugée ou une traduction n'est affichée que si les sens anglais de son entrée sont ceux qui ont été lus ou traduits ([architecture](../architecture.md#définitions-jugées)). Quand JMdict les modifie, l'entrée revient à l'anglais seul jusqu'à un nouveau jugement ou une nouvelle traduction. Les définitions de JMdict et celles de `wiktionnaire.fre.tsv` n'ont pas cette empreinte et ne sont pas concernées.

## Méthode

Les fichiers datent du 31 décembre 2026 : ils n'ont encore rien perdu. `tools/measure_decay.py` regarde donc en arrière : parmi les entrées servies aujourd'hui, combien avaient d'autres sens anglais dans une édition plus ancienne. Si JMdict évolue au même rythme, c'est ce que les fichiers perdront sur la même durée.

Les anciennes éditions viennent de [jmdict-simplified](https://github.com/scriptin/jmdict-simplified/releases), qui publie JMdict chaque semaine en JSON avec les mêmes numéros d'entrée. Treize éditions ont été lues, du 29 décembre 2025 au 28 décembre 2026. Sur la dernière, 6 312 des 6 316 entrées jugées et 4 300 des 4 301 entrées traduites ont la même empreinte qu'avec le JMdict du 31 décembre : les deux formats concordent.

Limite : les entrées supprimées ou fusionnées avant le 31 décembre ne sont pas dans les fichiers, et ne sont donc pas comptées. La perte réelle est un peu plus forte.

## Résultats

Entrées modifiées d'une édition à la suivante, sur environ 10 600 :

| Période | Jours | Entrées modifiées |
|---|---|---|
| 29 décembre 2025 – 26 janvier 2026 | 28 | 32 (0,30 %) |
| 26 janvier – 23 février | 28 | 38 (0,36 %) |
| 23 février – 30 mars | 35 | 34 (0,32 %) |
| 30 mars – 27 avril | 28 | 30 (0,28 %) |
| 27 avril – 25 mai | 28 | 34 (0,32 %) |
| 25 mai – 29 juin | 35 | 17 (0,16 %) |
| 29 juin – 27 juillet | 28 | 41 (0,39 %) |
| 27 juillet – 31 août | 35 | 39 (0,37 %) |
| 31 août – 28 septembre | 28 | 14 (0,13 %) |
| 28 septembre – 26 octobre | 28 | 10 (0,09 %) |
| 26 octobre – 23 novembre | 28 | 20 (0,19 %) |
| 23 novembre – 28 décembre | 35 | 127 (1,20 %) |

Écart avec l'édition du 28 décembre 2026 :

| Ancienneté | Définitions jugées | Traductions `[ia]` | Ensemble |
|---|---|---|---|
| 3 mois | 1,5 % | 1,4 % | 1,5 % (154) |
| 6 mois | 2,4 % | 2,2 % | 2,3 % (246) |
| 12 mois | 4,4 % | 3,5 % | 4,0 % (428) |

## Lecture

- Décembre 2026 n'est pas un artefact : 112 des 129 entrées des deux fichiers modifiées ce mois-là ont gagné des sens, souvent des mots en katakana (オペレーション, シール). Rien ne dit si ce rythme va durer.
- L'empreinte joue son rôle : beaucoup de ces changements rendent l'ancienne définition incomplète.
- Dans 35 % des entrées modifiées en un an, les gloses du premier sens n'ont pas bougé. Une empreinte par sens en sauverait donc au plus un tiers, au prix d'un format et de règles de contrôle plus compliqués : elle n'est pas retenue.
- Au rythme ordinaire, le palier 6 (environ 20 000 entrées de plus) ajouterait une soixantaine d'entrées à reprendre par mois, si les mots rares changent autant que les autres, ce qui n'est pas mesuré.

Ces mesures ont été faites avant le palier 5b, qui a ajouté 3 444 entrées traduites : au même rythme, la perte ordinaire passe d'une trentaine à une quarantaine d'entrées par mois.

## Suivi au build

`jmdict.py` affiche, pour chacun des deux fichiers, le nombre d'entrées dont les sens anglais ont changé et le nombre de celles que JMdict n'a plus.

La mesure se reproduit avec :

```sh
python3 tools/measure_decay.py complements/juge.fre.tsv complements/traduction.fre.tsv \
  jmdict-eng-*.json.tgz
```
