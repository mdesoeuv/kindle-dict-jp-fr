# Feuille de route

La version 1 repose sur JMdict et JMnedict seuls. Au 30 décembre 2026, les étapes 2 et 3 sont réalisées ; l'étape 1, qui demande la Paperwhite et la publication du dépôt sur GitHub, reste à faire.

## Décisions prises

| Sujet | Décision |
|---|---|
| Base du projet | Fork de jmdict-kindle, avec la langue en paramètre ([architecture](architecture.md)) |
| Sources de la version 1 | JMdict et JMnedict uniquement |
| Jibiki | Écarté : définitions datées ([étude](etudes/jibiki.md)) |
| Wiktionnaire francophone | Non retenu pour la version 1 : gain faible ([étude](etudes/wiktionnaire.md)) |
| Anglais quand le français existe | Masqué par défaut (`--english fallback`) |
| Redistribution | Oui : le fichier doit citer l'EDRDG et rester sous CC BY-SA 4.0 |
| Phrases d'exemple | Désactivées en version 1 |

## Étapes de la version 1

Chaque étape se termine par un résultat vérifiable. La première lève les inconnues matérielles avant toute modification du code.

1. **Valider la chaîne sans rien changer.** Installer sur la Paperwhite le `combined.mobi` anglais publié par le projet d'origine, et vérifier un mot, un verbe conjugué et un nom propre. Publier le dépôt sur GitHub et obtenir un build vert dans GitHub Actions.
2. **Lire la langue des définitions.** `JMdict.gz`, attribut `xml:lang`, champ `lang` sur `Sense`, option `--lang`. Critère : avec `--lang eng`, les tests de référence passent sans mise à jour. *Réalisée.* Avec `--lang eng`, le build depuis `JMdict.gz` donne les mêmes fichiers, à l'octet près, que depuis `JMdict_e.gz`, sur l'extrait de test (`tests/test_lang.py`) comme sur les données complètes du 30 décembre 2026. Avec `--lang fre`, l'analyse lit 16 488 sens français dans 15 336 entrées, et l'index des formes fléchies est identique à celui du build anglais. La sortie affiche encore tous les sens lus : la sélection est l'étape 3.
3. **Sélection des sens.** `select_senses`, option `--english`, marqueur `[en]`, catégories grammaticales en tête d'entrée. Critère : tests unitaires des quatre cas. *Réalisée.* Les quatre cas sont testés dans `tests/test_dictionary.py`, et le rendu de 食べる, 食道 et d'un nom propre dans `tests/test_lang.py`, sur des builds français de l'extrait. Les catégories sont placées en tête du premier sens (voir l'[architecture](architecture.md#règle-de-sélection-des-sens)). Sur les données complètes du 30 décembre 2026, le dictionnaire combiné affiche 15 336 entrées en français, 204 254 en anglais marquées `[en]` et 743 712 noms. Un contrôle préliminaire n'y trouve aucun sens sans marque qui ne soit pas un sens français de JMdict. Les libellés restent en anglais jusqu'à l'étape 4.
4. **Sortie française.** `labels.py`, `DictionaryOutLanguage` à `fr`, introduction française, types de nom de JMnedict. Critère : fichiers de référence français relus.
5. **Contrôles.** `coverage.py` et contrôle de fidélité sur le build complet. Critère : zéro écart. Le contrôle doit comparer les textes aux espaces près : comme pour l'anglais, l'analyse retire les espaces en bout de glose (« cité) » au lieu de « cité)␣ ») et la minification réduit les espaces doubles, ce que l'affichage HTML fait de toute façon.
6. **Essai sur l'appareil.** Livre d'essai adapté, copie en MTP, vérification des quatre recherches types.

## Risques

| Risque | Conséquence | Réponse |
|---|---|---|
| Couverture française de 7,0 % (54,4 % des mots courants) | Beaucoup de définitions en anglais | Marqueur `[en]` explicite ; pas de seconde source en version 1 |
| Sens français non alignés sur les sens anglais | Le français peut ne couvrir qu'une partie des sens d'un mot | Mode `--english always`, qui affiche aussi l'anglais |
| Firmware 5.20 et suivants ([ticket 35](https://github.com/jmdict-kindle/jmdict-kindle/issues/35) du projet d'origine) | La recherche des formes conjuguées ne fonctionne qu'en partie, quel que soit le dictionnaire | Essai sur l'appareil dès l'étape 1 ; aucun contournement connu |
| Comportement de la Paperwhite 2026 non testé | Recherche différente de l'attendu | Essai sur l'appareil dès l'étape 1 |
| `kindlegen` n'est plus maintenu et n'existe qu'en binaire Linux i386 | Pas de compilation directe sur Mac | Compilation dans GitHub Actions, comme le projet d'origine |
| Divergence avec le projet d'origine | Fusions difficiles | Sortie anglaise inchangée, modifications regroupées dans peu de fichiers |

## Questions ouvertes

- **Notes d'usage (`misc`).** Les laisser en anglais avec les sens anglais, ou traduire leur liste fermée dans `labels.py` ?
- **Phrases d'exemple, après la version 1.** Tatoeba relie des phrases japonaises à des traductions françaises par son fichier de liens. Les phrases ajoutées devront être relues pour s'assurer qu'elles sont correctes ; le volume disponible et la méthode de relecture restent à étudier.
- **Wiktionnaire, après la version 1.** À rouvrir seulement si la couverture des mots courants se révèle insuffisante à l'usage ; les conditions d'une intégration sûre sont dans l'[étude](etudes/wiktionnaire.md).
