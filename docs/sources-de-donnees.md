# Sources de données

Le dictionnaire utilise JMdict pour le vocabulaire et JMnedict pour les noms propres, tous deux publiés par l'EDRDG, puis le Wiktionnaire francophone, Jibiki et les tables de traductions des Wiktionnaires japonais et anglais pour une partie des mots que JMdict ne définit qu'en anglais. Jibiki a d'abord été écarté en bloc ; seules ses définitions acceptées une à une par un modèle sont reprises, comme celles des tables de traductions. Les mots courants qui restent sans français après cela reçoivent une traduction de leurs sens anglais écrite par un modèle : ce n'est pas une source, mais un texte dérivé de JMdict, marqué `[ia]`.

| Source | Rôle | Décision |
|---|---|---|
| JMdict | Vocabulaire, définitions françaises et anglaises | Retenue |
| JMnedict | Noms propres | Retenue |
| Jibiki | Définitions françaises de mots courants ou fréquents encore sans français, acceptées une à une par un modèle, marquées `[jibiki]` | Écartée en bloc le 30 décembre 2026, retenue ainsi le 31 ([étude](etudes/jibiki.md)) |
| Wiktionnaire francophone | Définitions françaises des entrées sans français dans JMdict, marquées `[wikt]` | Retenue le 31 décembre 2026 ([étude](etudes/wiktionnaire.md)) |
| Wiktionnaires japonais et anglais | Mots français de leurs tables de traductions, pour des mots courants ou fréquents encore sans français, acceptés un à un par un modèle, marqués `[wikt]` | Retenues ainsi le 31 décembre 2026 |
| Traduction par un modèle | Traduction des sens anglais de JMdict, pour les mots courants ou fréquents encore sans français, vérifiée par un second modèle, marquée `[ia]` | Retenue le 31 décembre 2026, en dernier recours |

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

## Définitions jugées : Jibiki et Wiktionnaires

[Jibiki](https://jibiki.fr) est un dictionnaire japonais-français libre. Ses définitions viennent surtout d'un dictionnaire de 1940 numérisé par reconnaissance de caractères : elles ne peuvent pas être reprises en bloc ([étude](etudes/jibiki.md)). Le build n'en lit qu'une sélection, dans `complements/juge.fre.tsv`, versionné dans le dépôt : les définitions qu'un modèle, utilisé comme juge, a acceptées pour une entrée courante, ou à priorité `nf`, de JMdict en les comparant à ses sens anglais. Le fichier contient aussi, jugées de la même façon, des définitions du Wiktionnaire que les règles de rapprochement refusent (graphie partagée par plusieurs entrées, par exemple). Le modèle n'écrit rien et ne corrige rien ; la consigne, les garde-fous et les résultats sont dans la [feuille de route](feuille-de-route.md#enrichissement), le format du fichier dans [complements/README.md](../complements/README.md).

Chaque définition est liée à son entrée par le numéro `ent_seq` et à une empreinte des sens anglais lus par le juge : si JMdict modifie ces sens, la définition n'est plus affichée. Une entrée ne reçoit ses définitions que si l'une d'elles rend son premier sens anglais. Le fichier contient enfin des mots français pris dans les tables de traductions de deux autres Wiktionnaires, dans les extractions de kaikki.org : ceux que la page d'un mot japonais du Wiktionnaire japonais donne comme traductions (extraction du 19 décembre 2026), et ceux qu'une page du Wiktionnaire anglais donne comme traduction d'un sens qu'elle traduit aussi par le mot japonais (extraction du 30 octobre 2026). Dans ce second cas, le mot français et le mot japonais ne sont reliés que par un sens anglais : le juge en rejette 42 %.

Sur le JMdict du 31 décembre 2026, 6 316 entrées reçoivent ainsi 7 692 définitions (5 340 de Jibiki, 2 352 des Wiktionnaires) : 3 412 entrées courantes, ce qui porte à 78,7 % la part des mots courants qui ont une définition française, et 2 904 entrées à priorité `nf` non courantes (palier 5a), chacune acceptée par deux juges.

## Traductions par un modèle

Les 4 469 entrées courantes et les 3 583 autres entrées à priorité `nf` que tout ce qui précède laisse en anglais n'ont de définition française dans aucune source libre connue du projet. Leurs sens anglais ont été traduits par un modèle, puis chaque traduction a été vérifiée par un second modèle (voir la [feuille de route](feuille-de-route.md#enrichissement)). Le résultat est dans `complements/traduction.fre.tsv`, versionné : 10 534 traductions, liées comme les définitions jugées au numéro de l'entrée et à l'empreinte de ses sens anglais. C'est la seule partie du dictionnaire dont le texte n'a pas été écrit par une personne ; la marque `[ia]` et l'introduction le disent. Les sens anglais ne sont plus affichés après par défaut, depuis le 1er janvier 2027. Sur le JMdict du 31 décembre 2026, 7 745 entrées, dont 4 301 courantes, reçoivent 10 422 traductions : 99,2 % des mots courants ont alors une définition française, 99,1 % des entrées à priorité `nf`, et 17,8 % de toutes les entrées.

## Licences

| Source | Licence | Obligation pour le dictionnaire produit |
|---|---|---|
| JMdict, JMnedict | CC BY-SA 4.0 ([licence EDRDG](https://www.edrdg.org/edrdg/licence.html)) | Citer l'EDRDG ; redistribuer sous la même licence |
| Wiktionnaires francophone, japonais et anglais | CC BY-SA 4.0 | Citer le Wiktionnaire ; redistribuer sous la même licence |
| Jibiki | CC0 | Aucune ; la source est citée |
| Traductions `[ia]` | Dérivées de JMdict : CC BY-SA 4.0 | Celles de JMdict |
| Code de jmdict-kindle | MIT | Conserver la notice de copyright |
| `inflections.py` | GPL-2.0 ou ultérieure | Conserver la licence du fichier |

Le dictionnaire sera redistribué. La page d'introduction du fichier `.mobi` cite donc l'EDRDG, le Wiktionnaire et Jibiki, et indique la licence.

## Erreurs dans les définitions

Une définition anglaise fausse ou manquante se corrige à la source, sur [JMdictDB](https://www.edrdg.org/jmwsgi/srchform.py). La correction arrive dans le dictionnaire au build suivant.

Pour une glose française de JMdict, le canal n'est pas établi. D'après la documentation de l'EDRDG, lue le 2 janvier 2027, les gloses non anglaises ne sont pas entretenues par le projet : les françaises viennent de projets extérieurs (le dictionnaire de Jean-Marc Desperrier, en sommeil, et un projet de complément), et rien ne dit que le formulaire de JMdictDB les modifie. À vérifier auprès de l'EDRDG avant d'y signaler quoi que ce soit.

En attendant, une glose française fausse ou trompeuse d'une entrée courante est écartée au build par `complements/rejets.fre.tsv` : 695 gloses de 588 entrées, que deux modèles ont signalées séparément le 2 janvier 2027 (format et méthode dans [complements/README.md](../complements/README.md)). Le fichier ne se modifie pas à la main. Il peut servir de liste d'erreurs à signaler. Environ 5 % des entrées courantes qui ont du français dans JMdict sont touchées ; les entrées non courantes n'ont pas été lues. Les 89 entrées qui perdent ainsi tout leur français en reçoivent des autres sources, sauf une.

Une définition marquée `[wikt]` se corrige dans le [Wiktionnaire](https://fr.wiktionary.org/). La correction arrive quand `complements/wiktionnaire.fre.tsv` est régénéré à partir d'une extraction plus récente.

Une définition marquée `[jibiki]`, ou une définition `[wikt]` choisie par le modèle, qui se révèle fausse ne se corrige pas à la main : elle se retire en refaisant juger l'entrée, puis en régénérant `complements/juge.fre.tsv`.

Une traduction marquée `[ia]` qui se révèle fausse ne se corrige pas non plus à la main : elle se retire en refaisant traduire et vérifier son lot, puis en régénérant `complements/traduction.fre.tsv`. Le mieux est d'ajouter la définition française à JMdict : l'entrée n'a alors plus besoin de traduction.
