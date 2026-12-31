# Étude : couverture française par fréquence

**Résultat : avec le Wiktionnaire, 62,4 % des mots courants ont une définition française, contre 54,4 % avec JMdict seul. L'objectif de 90 % n'est atteint que pour les 1 000 mots les plus fréquents.** Le manque se concentre dans les mots de rang 6 000 et au-delà.

Mesure faite le 31 décembre 2026, sur le JMdict du même jour (219 593 entrées) et sur `complements/wiktionnaire.fre.tsv` (Wiktionnaire du 18 décembre 2026).

## Méthode

JMdict classe les 24 000 mots les plus fréquents d'un corpus de presse en 48 tranches de 500 mots, de `nf01` (les 500 premiers) à `nf48`. Une entrée est dite courante quand elle porte une des priorités `news1`, `ichi1`, `spec1` ou `gai1`.

Une entrée est comptée « avec le Wiktionnaire » quand elle n'a aucune définition française dans JMdict et que le build lui en donne une du Wiktionnaire, selon les règles de `complement.py` ([étude](wiktionnaire.md)).

La dernière ligne estime la part des mots rencontrés dans un texte : chaque entrée pèse 1/rang (loi de Zipf), avec le milieu de sa tranche pour rang. Cette estimation dépend de cette loi et ignore les mots sans priorité `nf`.

## Résultats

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

## Lecture

- Le français de JMdict couvre déjà bien les mots les plus fréquents : 89,1 % des 1 000 premiers. Le Wiktionnaire y ajoute peu (26 entrées).
- Le Wiktionnaire apporte surtout dans les rangs élevés, où JMdict est le plus pauvre en français.
- Il reste 7 881 entrées courantes sans définition française.
- Pondérée par la fréquence, la couverture est de 77,7 % : selon cette estimation, plus d'un mot rencontré sur cinq s'affiche encore en anglais seul.

La mesure se reproduit avec :

```sh
python3 tools/measure_frequency.py JMdict.gz complements/wiktionnaire.fre.tsv
```
