# Sources de données

Le dictionnaire utilise trois sources : JMdict pour le vocabulaire et JMnedict pour les noms propres, tous deux publiés par l'EDRDG, et le Wiktionnaire francophone pour une partie des mots que JMdict ne définit qu'en anglais. Une autre source de définitions françaises, Jibiki, a été étudiée et écartée.

| Source | Rôle | Décision |
|---|---|---|
| JMdict | Vocabulaire, définitions françaises et anglaises | Retenue |
| JMnedict | Noms propres | Retenue |
| Jibiki | Définitions françaises supplémentaires | Écartée ([étude](etudes/jibiki.md)) |
| Wiktionnaire francophone | Définitions françaises des entrées sans français dans JMdict, marquées `[wikt]` | Retenue le 31 décembre 2026 ([étude](etudes/wiktionnaire.md)) |

Sauf mention contraire, les chiffres de cette page ont été mesurés le 30 décembre 2026 avec `tools/measure_coverage.py`, sur les fichiers de l'EDRDG datés du même jour.

## JMdict

Le fichier à utiliser est `JMdict.gz` (22 Mo), la version multilingue. Le projet d'origine télécharge `JMdict_e.gz`, qui ne contient que l'anglais.

| Mesure | Valeur |
|---|---|
| Entrées | 219 590, toutes avec une définition anglaise |
| Entrées avec une définition française | 15 336 (7,0 %) |
| Sens français | 16 488 |
| Entrées courantes (priorité `news1`, `ichi1`, `spec1` ou `gai1`) | 20 978 |
| Entrées courantes avec une définition française | 11 411 (54,4 %) |

La couverture française est donc faible sur l'ensemble, et moyenne sur le vocabulaire fréquent. C'est la contrainte principale du projet : la plupart des entrées s'afficheront en anglais.

### Structure des définitions françaises

Quatre faits, vérifiés dans le fichier, conditionnent le code :

- La langue d'une définition est portée par l'attribut `xml:lang` de l'élément `<gloss>`. Sans attribut, c'est de l'anglais. Le français porte le code `fre`.
- Les définitions françaises sont dans des éléments `<sense>` séparés, placés après les sens anglais. Aucun sens ne mélange deux langues, et les sens français ne sont pas alignés un à un sur les sens anglais.
- Aucun sens français ne porte de catégorie grammaticale (`<pos>`) ni de note d'usage (`<misc>`). Ces informations n'existent que sur les sens anglais de la même entrée.
- Le fichier contient 42 éléments `<sense>` vides, absents de `JMdict_e.gz`. L'élément `<lsource>` (langue d'origine d'un emprunt, 4 314 fois) porte lui aussi un attribut `xml:lang`, qui ne dit rien de la langue des définitions : seul celui de `<gloss>` compte.

Exemple, l'entrée 猫 (ねこ), abrégée :

```xml
<sense><pos>&n;</pos><gloss>cat (esp. the domestic cat, Felis catus)</gloss><gloss>feline</gloss></sense>
<sense><pos>&n;</pos><gloss>shamisen</gloss></sense>
<sense><pos>&n;</pos><gloss>geisha</gloss></sense>
<!-- trois autres sens anglais -->
<sense><gloss xml:lang="fre">chat</gloss></sense>
```

L'exemple montre aussi la limite du français dans JMdict : six sens en anglais, un seul en français.

## JMnedict

Le fichier est `JMnedict.xml.gz` (12 Mo). Il contient 743 712 noms propres, répartis en 25 types (nom de famille, prénom, lieu, gare, entreprise, etc.). Le fichier en déclare 26 : le type « autre » (`oth`) n'est porté par aucun nom.

Il n'y a pas de définitions à traduire : chaque nom porte une lecture en kana, une romanisation et un type. Seuls les libellés de type sont en anglais ; les 26 sont traduits dans `labels.py`.

## Wiktionnaire francophone

Le build ne télécharge pas le Wiktionnaire. Il lit `complements/wiktionnaire.fre.tsv`, un extrait versionné dans le dépôt (1,5 Mo, 30 044 définitions), produit par `tools/extract_wiktionnaire.py` à partir de l'extraction structurée que publie [kaikki.org](https://kaikki.org/frwiktionary/). Le fichier actuel vient du Wiktionnaire du 18 décembre 2026 ; son format est décrit dans [complements/README.md](../complements/README.md).

Les mots du Wiktionnaire ne sont pas reliés aux entrées de JMdict. Le rapprochement se fait au build, par graphie, avec des règles strictes décrites dans l'[étude](etudes/wiktionnaire.md). Sur le JMdict du 31 décembre 2026, 9 583 entrées sans français reçoivent ainsi une définition, dont 1 687 entrées courantes : 62,4 % des mots courants ont alors une définition française ([détail par fréquence](etudes/frequence.md)).

## Licences

| Source | Licence | Obligation pour le dictionnaire produit |
|---|---|---|
| JMdict, JMnedict | CC BY-SA 4.0 ([licence EDRDG](https://www.edrdg.org/edrdg/licence.html)) | Citer l'EDRDG ; redistribuer sous la même licence |
| Wiktionnaire francophone | CC BY-SA 4.0 | Citer le Wiktionnaire ; redistribuer sous la même licence |
| Code de jmdict-kindle | MIT | Conserver la notice de copyright |
| `inflections.py` | GPL-2.0 ou ultérieure | Conserver la licence du fichier |

Le dictionnaire sera redistribué. La page d'introduction du fichier `.mobi` cite donc l'EDRDG et le Wiktionnaire, et indique la licence.

## Erreurs dans les définitions

Une définition fausse ou manquante se corrige à la source, sur [JMdictDB](https://www.edrdg.org/jmwsgi/srchform.py). La correction arrive dans le dictionnaire au build suivant.

Une définition marquée `[wikt]` se corrige dans le [Wiktionnaire](https://fr.wiktionary.org/). La correction arrive quand `complements/wiktionnaire.fre.tsv` est régénéré à partir d'une extraction plus récente.
