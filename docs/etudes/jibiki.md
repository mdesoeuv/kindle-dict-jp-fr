# Étude : compléter JMdict avec Jibiki

**Décision : source écartée en bloc.** Le 31 décembre 2026, une partie de ses définitions a été reprise autrement : celles qu'un modèle, utilisé comme juge, accepte une à une pour des mots courants ou fréquents encore sans français (5 340 définitions affichées, marquées `[jibiki]` ; voir la [feuille de route](../feuille-de-route.md#enrichissement)). Ce qui suit est l'étude d'origine. Jibiki multiplierait par quatre le nombre d'entrées en français, mais ses définitions viennent d'un dictionnaire de 1940 numérisé par reconnaissance de caractères. Les sens datés ne répondent pas au besoin du projet.

Étude faite le 30 décembre 2026.

## La source

[Jibiki](https://jibiki.fr) est un dictionnaire japonais-français libre (licence CC0), dirigé par Mathieu Mangeot-Nagata (LIG, Grenoble). Le volume japonais-français assemble trois origines :

- le dictionnaire Cesselin de 1940, numérisé par reconnaissance optique de caractères ;
- JMdict ;
- des titres d'articles Wikipédia.

Fichier étudié : `https://jibiki.fr/data/Jibiki.fr/jibiki.fr_jpn_fra.xml.gz` (18 Mo). Le projet [jibiki-apple-dictionary](https://github.com/kemar/jibiki-apple-dictionary) en tire un dictionnaire pour macOS.

| Mesure | Valeur |
|---|---|
| Articles | 153 403 |
| Articles avec une définition française | 111 988 |
| Articles avec une définition anglaise seulement (repris de JMdict) | 40 942 |
| Sens français | 140 609 |

## Gain mesuré

La mesure rapproche chaque entrée JMdict sans français d'un article Jibiki ayant exactement la même graphie et la même lecture.

| Mesure | JMdict seul | Avec Jibiki |
|---|---|---|
| Entrées en français | 15 336 (7,0 %) | 65 013 (29,6 %) |
| Entrées courantes en français | 11 411 (54,4 %) | 16 028 (76,4 %) |

Jibiki apporte 49 677 entrées, dont 4 617 courantes. Le rapprochement par graphie et lecture est peu ambigu : seules 822 de ces entrées partagent leur clé avec une autre entrée JMdict.

## Gisement restant (31 décembre 2026)

Mesuré sur le JMdict du 31 décembre 2026, parmi les entrées que le build du jour laisse sans français, les quatre sources comprises (voir la [mesure par fréquence](frequence.md)). Un article Jibiki avec exactement la même graphie et la même lecture en couvre :

| Catégorie | Entrées | Sens anglais | Candidat Jibiki | dont clé partagée |
|---|---|---|---|---|
| Courantes restantes | 168 | 245 | 45 (27 %) | 5 |
| À priorité `nf` non courantes restantes | 6 487 | 8 472 | 4 467 (69 %) | 14 |
| Sans priorité `nf` ni « courant » | 180 306 | 197 431 | 37 167 (21 %) | 656 |

La queue des priorités `nf` est donc le terrain le plus dense pour le palier 3 : un candidat pour deux entrées environ, contre un pour cinq dans le résidu sans priorité. Les clés partagées restent rares dans les deux premières catégories.

La mesure se reproduit avec :

```sh
python3 tools/measure_jibiki.py JMdict.gz jibiki.fr_jpn_fra.xml.gz \
  complements/wiktionnaire.fre.tsv complements/juge.fre.tsv complements/traduction.fre.tsv
```

(le fichier de Jibiki se télécharge depuis `https://jibiki.fr/data/Jibiki.fr/jibiki.fr_jpn_fra.xml.gz`).

## Fiabilité

Un échantillon aléatoire de 25 rapprochements montre trois défauts.

**Sens datés.** Le Cesselin décrit le japonais de 1940. Le sens moderne manque ou diffère :

| Mot | JMdict (anglais) | Jibiki |
|---|---|---|
| 無機 | inorganic; inorganic chemistry | Manque de structure organique |
| 可憐 | sweet; touchingly lovely; cute; pitiful | Compassion motivée. Affection qui s'explique |
| 計量 | measuring; weighing; metric | Mesurage, pesée |
| 装弾 | loading (a firearm) | Chargement d'un obus |

**Scories de numérisation.** Des suites de caractères parasites restent dans le texte, par exemple `kkifc ()1. Arracher un œil à un cheval vivant` ou `jgDIOm .' Tabac coupé fin`. Certains identifiants d'article ont perdu leurs kanji (`jpn.??.3759711`).

**Titres Wikipédia.** Les articles tirés de Wikipédia donnent un titre et non une définition, par exemple « Octopus (homonymie) » pour オクトパス.

Les définitions correctes existent aussi (私刑 → « Lynch, lynchage » ; 大過去 → « Plus-que-parfait »), mais rien dans les données ne permet de les distinguer automatiquement des définitions datées.

## Conclusion

Jibiki est la seule source libre qui donne une couverture française de cet ordre. Elle est écartée parce que le projet demande des définitions actuelles et exactes, et qu'un tri manuel de 50 000 entrées n'est pas envisageable.

La mesure se reproduit avec `tools/measure_jibiki.py`.
