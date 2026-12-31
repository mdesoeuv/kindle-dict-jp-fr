# Feuille de route

La version 1 repose sur JMdict et JMnedict. Au 30 décembre 2026, ses étapes 2 à 5 sont réalisées ; l'étape 6 et l'étape 1, qui demande la Paperwhite et la publication du dépôt sur GitHub, restent à faire. Une phase d'[enrichissement](#enrichissement), décidée le 31 décembre 2026, ajoute des définitions françaises venues d'autres sources : ses étapes 1 et 2 sont réalisées.

## Décisions prises

| Sujet | Décision |
|---|---|
| Base du projet | Fork de jmdict-kindle, avec la langue en paramètre ([architecture](architecture.md)) |
| Sources de la version 1 | JMdict et JMnedict uniquement |
| Jibiki | Écarté : définitions datées ([étude](etudes/jibiki.md)) |
| Wiktionnaire francophone | Retenu le 31 décembre 2026, pour les entrées sans français dans JMdict, avec la marque `[wikt]` et l'anglais affiché après ([étude](etudes/wiktionnaire.md)). D'abord non retenu, le 30 décembre, pour gain faible |
| Objectif de couverture | Plus de 90 % du vocabulaire courant en français, la précision passant avant la couverture ; enrichissement en quatre paliers, avec une décision après chaque étape |
| Anglais quand le français existe | Masqué par défaut (`--english fallback`) |
| Redistribution | Oui : le fichier doit citer l'EDRDG et rester sous CC BY-SA 4.0 |
| Phrases d'exemple | Désactivées en version 1 |
| Titre | « JP-FR JMdict + JMnedict » : le sens de traduction, puis les sources ; le titre en toutes lettres est dans l'introduction |
| Notes d'usage (`misc`) | Traduites dans `labels.py`. Devant un sens français, seules les notes communes à tous les sens anglais de l'entrée sont affichées |

## Étapes de la version 1

Chaque étape se termine par un résultat vérifiable. La première lève les inconnues matérielles avant toute modification du code.

1. **Valider la chaîne sans rien changer.** Installer sur la Paperwhite le `combined.mobi` anglais publié par le projet d'origine, et vérifier un mot, un verbe conjugué et un nom propre. Publier le dépôt sur GitHub et obtenir un build vert dans GitHub Actions.
2. **Lire la langue des définitions.** `JMdict.gz`, attribut `xml:lang`, champ `lang` sur `Sense`, option `--lang`. Critère : avec `--lang eng`, les tests de référence passent sans mise à jour. *Réalisée.* Avec `--lang eng`, le build depuis `JMdict.gz` donne les mêmes fichiers, à l'octet près, que depuis `JMdict_e.gz`, sur l'extrait de test (`tests/test_lang.py`) comme sur les données complètes du 30 décembre 2026. Avec `--lang fre`, l'analyse lit 16 488 sens français dans 15 336 entrées, et l'index des formes fléchies est identique à celui du build anglais. La sortie affiche encore tous les sens lus : la sélection est l'étape 3.
3. **Sélection des sens.** `select_senses`, option `--english`, marqueur `[en]`, catégories grammaticales en tête d'entrée. Critère : tests unitaires des quatre cas. *Réalisée.* Les quatre cas sont testés dans `tests/test_dictionary.py`, et le rendu de 食べる, 食道 et d'un nom propre dans `tests/test_lang.py`, sur des builds français de l'extrait. Les catégories sont placées en tête du premier sens (voir l'[architecture](architecture.md#règle-de-sélection-des-sens)). Sur les données complètes du 30 décembre 2026, le dictionnaire combiné affiche 15 336 entrées en français, 204 254 en anglais marquées `[en]` et 743 712 noms. Un contrôle préliminaire n'y trouve aucun sens sans marque qui ne soit pas un sens français de JMdict. Les libellés restent en anglais jusqu'à l'étape 4.
4. **Sortie française.** `labels.py`, `DictionaryOutLanguage` à `fr`, introduction française, types de nom de JMnedict, notes d'usage. Critère : fichiers de référence français relus. *Réalisée.* `labels.py` contient les titres, les 26 types de nom et les 55 notes d'usage ; `Combined-Frontmatter.fr.html` est l'introduction. Le Makefile construit le français par défaut (`GLOSS_LANG`, `ENGLISH`, `SENTENCES ?= 0`). Sur les données complètes du 30 décembre 2026, aucun libellé ne manque, et les définitions sont identiques, fichier par fichier, à celles du build de l'étape 3 : seuls les libellés en italique ont changé. Les fichiers de référence `tests/golden/combined-fr.html` et `combined-fr.opf` sont créés ; ils ont été relus à la main, avec `labels.py` et l'introduction. Le titre est « JP-FR JMdict + JMnedict » : court, pour ne pas être tronqué dans les listes de la Kindle, et sans accent, parce que la police de la couverture n'a aucune lettre accentuée.
5. **Contrôles.** Décompte par langue et contrôle de fidélité sur le build complet. Critère : zéro écart. *Réalisée.* `make check` lance `fidelity.py`, qui compare chaque définition des fichiers générés aux fichiers sources, relus avec un autre analyseur XML que celui du générateur (voir l'[architecture](architecture.md#vérification)). Sur les données complètes du 30 décembre 2026, il trouve zéro écart et compte 15 336 entrées en français, 204 254 en anglais marquées `[en]` et 743 712 noms, en mode `fallback` comme en mode `always` ; le dictionnaire `jmdict` anglais du projet d'origine passe aussi le contrôle. Les textes sont comparés aux espaces près : comme pour l'anglais, l'analyse retire les espaces en bout de glose (« cité) » au lieu de « cité)␣ ») et la minification réduit les espaces doubles, ce que l'affichage HTML fait de toute façon. Le décompte n'est pas dans un fichier `coverage.py`, comme prévu, parce que ce nom masquerait le paquet `coverage` utilisé par les tests. L'intégration continue lance `make check` après le build ; elle n'a pas encore tourné, le dépôt n'étant pas publié (étape 1).
6. **Essai sur l'appareil.** Livre d'essai adapté, copie en MTP, vérification des quatre recherches types. *Livre d'essai prêt, essai à faire.* `make sample.mobi` construit maintenant `tests/device/sample.fr.html` : les phrases du livre d'essai d'origine, avec des notes en français qui citent les définitions affichées par le build complet du 30 décembre 2026, et une section pour les mots sans définition française (`[en]`), les notes d'usage et les codes de dialecte. Le livre n'a pas été compilé : il faut `kindlegen`, donc Linux ou GitHub Actions, dont le build le compile et le joint à l'artefact `mobi`, avec les dictionnaires. L'essai demande ensuite la Paperwhite, `combined.mobi` et `sample.mobi`.

## Enrichissement

Objectif fixé le 31 décembre 2026 : plus de 90 % du vocabulaire courant avec une définition française, sans perdre en précision. Quatre paliers ont été acceptés, du plus sûr au moins sûr. Ils sont menés par étapes, avec un arrêt pour décision après chacune.

| Palier | Source des définitions | État |
|---|---|---|
| 1 | Pages des mots japonais du Wiktionnaire francophone, règles strictes | Intégré |
| 2 | Tables de traductions du Wiktionnaire | Intégré pour le Wiktionnaire francophone |
| 3 | Définitions écrites par des personnes (Jibiki compris), acceptées ou rejetées une à une par un modèle utilisé comme juge | À décider |
| 4 | Traduction par un modèle des entrées restantes, avec une marque distincte et une vérification | À décider |

Jusqu'au palier 3 compris, la règle reste la même : aucune définition n'est rédigée ni reformulée, chaque texte vient tel quel de sa source. Le palier 4 serait la seule exception, et c'est pourquoi il vient en dernier.

1. **Mesures.** *Réalisée.* `tools/measure_frequency.py` mesure la couverture par tranche de fréquence ([étude](etudes/frequence.md)). Le français de JMdict couvre 89,1 % des 1 000 mots les plus fréquents, mais 31,5 % de ceux de rang 12 001 à 24 000.
2. **Paliers 1 et 2 : Wiktionnaire.** *Réalisée.* `tools/extract_wiktionnaire.py` extrait les définitions dans `complements/wiktionnaire.fre.tsv`, versionné ; `complement.py` les rattache aux entrées au build (option `--complement`, activée par défaut dans le Makefile) ; la sortie les marque `[wikt]` et affiche l'anglais après ; `make check` vérifie chaque définition ajoutée. Sur les données du 31 décembre 2026 : 9 583 entrées gagnées, dont 1 687 courantes, et zéro écart au contrôle. La couverture des mots courants passe de 54,4 % à 62,4 %, et la couverture pondérée par la fréquence de 73,5 % à 77,7 %. Sur un échantillon de 50 entrées courantes, aucune définition ne porte sur un autre mot ; trois sont partielles ou imprécises ([étude](etudes/wiktionnaire.md#fiabilité-1)). **L'objectif de 90 % n'est pas atteint** : il reste 7 881 entrées courantes sans français.
3. **Palier 3 : modèle utilisé comme juge.** *À décider.* Candidats : les définitions de Jibiki, écartées jusqu'ici parce que datées ([étude](etudes/jibiki.md)), les définitions du Wiktionnaire rejetées par les règles strictes (homographes, fiches multiples), et les traductions vers le japonais des autres Wiktionnaires. Le modèle ne rédige rien : il compare chaque candidat aux définitions anglaises de JMdict et l'accepte ou le rejette. Le gain est à mesurer avant d'intégrer.
4. **Palier 4 : traduction du résidu.** *À décider.* Seulement pour les entrées courantes encore sans français après le palier 3.

## Risques

| Risque | Conséquence | Réponse |
|---|---|---|
| Couverture française de 11,3 % (62,4 % des mots courants) avec le Wiktionnaire | Beaucoup de définitions en anglais | Marqueur `[en]` explicite ; paliers 3 et 4 de l'[enrichissement](#enrichissement) |
| Le Wiktionnaire n'est pas relié à JMdict | Une définition `[wikt]` peut être partielle, ou porter sur un autre mot | Règles strictes de rapprochement, anglais toujours affiché après, contrôle par `make check` |
| Sens français non alignés sur les sens anglais | Le français peut ne couvrir qu'une partie des sens d'un mot | Mode `--english always`, qui affiche aussi l'anglais |
| Firmware 5.20 et suivants ([ticket 35](https://github.com/jmdict-kindle/jmdict-kindle/issues/35) du projet d'origine) | La recherche des formes conjuguées ne fonctionne qu'en partie, quel que soit le dictionnaire | Essai sur l'appareil dès l'étape 1 ; aucun contournement connu |
| Comportement de la Paperwhite 2026 non testé | Recherche différente de l'attendu | Essai sur l'appareil dès l'étape 1 |
| `kindlegen` n'est plus maintenu et n'existe qu'en binaire Linux i386 | Pas de compilation directe sur Mac | Compilation dans GitHub Actions, comme le projet d'origine |
| Divergence avec le projet d'origine | Fusions difficiles | Sortie anglaise inchangée, modifications regroupées dans peu de fichiers |

## Questions ouvertes

- **Phrases d'exemple, après la version 1.** Tatoeba relie des phrases japonaises à des traductions françaises par son fichier de liens. Les phrases ajoutées devront être relues pour s'assurer qu'elles sont correctes ; le volume disponible et la méthode de relecture restent à étudier.
- **Paliers 3 et 4 de l'enrichissement.** À décider, l'un après l'autre (voir [Enrichissement](#enrichissement)).
- **Mise à jour de l'extrait du Wiktionnaire.** `complements/wiktionnaire.fre.tsv` se régénère à la main ; le rythme, et une éventuelle automatisation dans l'intégration continue, restent à décider.
- **Essai sur l'appareil.** Le livre d'essai cite maintenant des définitions `[wikt]` ; leur affichage reste à vérifier sur la Paperwhite, avec le reste de l'étape 6.
