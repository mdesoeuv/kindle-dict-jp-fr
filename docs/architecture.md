# Architecture

Le projet produit un seul fichier, `combined.mobi` : un dictionnaire japonais-français pour Kindle e-ink. Il l'obtient en ajoutant un paramètre de langue à [jmdict-kindle](https://github.com/jmdict-kindle/jmdict-kindle), sans réécrire de générateur.

Ce document décrit la cible de la version 1, construite sur le code du projet d'origine (version 3.0, commit `1b3b7f4`). La lecture de la langue des définitions, la sélection des sens et la sortie française (étapes 2, 3 et 4 de la [feuille de route](feuille-de-route.md)) sont réalisées, ainsi que le contrôle de fidélité et le décompte par langue (étape 5). Depuis le 31 décembre 2026, le dictionnaire complète JMdict par des définitions du Wiktionnaire francophone, par des définitions de Jibiki et des Wiktionnaires qu'un modèle a acceptées une à une et, pour les mots courants ou fréquents qui restent, par des traductions écrites par un modèle (phase d'[enrichissement](feuille-de-route.md#enrichissement)).

## Exigences

- **Aucune traduction générée, sauf une exception marquée.** Chaque définition française vient telle quelle de JMdict ou, pour une entrée que JMdict ne définit qu'en anglais, du Wiktionnaire ou de Jibiki. Un modèle peut choisir une définition parmi celles de ces sources ; il n'en écrit aucune. La source d'une définition qui ne vient pas de JMdict est marquée. La seule exception, acceptée le 31 décembre 2026 pour atteindre l'objectif de couverture, porte sur les mots courants, puis sur les mots à priorité `nf` (palier 5b), qu'aucune source ne définit en français : un modèle traduit leurs sens anglais, un second vérifie chaque traduction, et le dictionnaire les marque `[ia]`.
- **Noms propres.** Les noms de JMnedict sont dans le même fichier que le vocabulaire.
- **Formes conjuguées.** Un verbe ou un adjectif fléchi renvoie à son entrée.
- **Repli explicite.** Une entrée sans définition française affiche la définition anglaise, marquée comme telle, plutôt que de disparaître.

Hors périmètre de la version 1 : les applications Kindle Android et iOS, la publication sur le Kindle Store, les phrases d'exemple, et toute source de définitions autre que JMdict, les Wiktionnaires et Jibiki (voir les études sur le [Wiktionnaire](etudes/wiktionnaire.md) et sur [Jibiki](etudes/jibiki.md)).

## Code existant

jmdict-kindle est un ensemble de scripts Python d'environ 1 900 lignes, piloté par un Makefile. Il transforme les fichiers XML de l'EDRDG en HTML indexé, puis appelle `kindlegen` pour produire le `.mobi`. Le fichier [AGENTS.md](../AGENTS.md) en donne la description détaillée, en anglais.

La langue de sortie n'est paramétrée nulle part. Elle est fixée dans chaque fichier marqué « Oui » ci-dessous.

| Fichier | Rôle | Dépend de la langue |
|---|---|---|
| `Makefile` | Télécharge les données et `kindlegen`, enchaîne les étapes | Oui : télécharge `JMdict_e.gz` |
| `jmdict.py` | Analyse XML (`JMdictParser`, `JMnedictParser`), options, point d'entrée | Oui : l'attribut `xml:lang` est ignoré ; titres en anglais |
| `dictionary.py` | Modèle (`Entry`, `Sense`, `Ortho`), écriture du HTML et du fichier OPF | Oui : `DictionaryOutLanguage` vaut `en`, libellé « Examples: » |
| `inflections.py` | Calcule les formes fléchies à partir de la catégorie grammaticale | Non |
| `pronunciation.py`, `pronunciation/` | Accent de hauteur | Non |
| `kana.py` | Détection des hiragana et katakana | Non |
| `exampleSentences.py` | Phrases Tatoeba, en paires japonais-anglais | Oui : la traduction est toujours anglaise |
| `cover.py` | Image de couverture | Titre seulement |
| `*-Frontmatter.html` | Pages d'introduction du dictionnaire | Oui : texte anglais |
| `tests/` | Tests unitaires, fichiers de référence (`tests/golden`), livre d'essai pour l'appareil | Données anglaises seulement |

Quatre comportements du code existant sont à conserver :

- **Flexions calculées à l'analyse.** `parse_entry` réunit les catégories grammaticales de tous les sens, puis appelle `inflect` pour chaque graphie. Le résultat est écrit en balises `idx:iform`.
- **Dictionnaire combiné.** Avec l'option `-d c`, les entrées de JMdict et de JMnedict sont réunies dans un seul fichier, le vocabulaire avant les noms.
- **Filtrage des graphies rares.** Une graphie non courante est retirée si elle est aussi la graphie courante d'une autre entrée.
- **Tests de référence.** `tests/test_golden.py` compare la sortie complète à des fichiers enregistrés, ce qui détecte toute modification involontaire.

## Principe : la langue devient un paramètre

Le fork ajoute un paramètre de langue au lieu de remplacer l'anglais. Avec `--lang eng`, la sortie reste identique à celle du projet d'origine. Les tests de référence existants restent donc valides, et les fusions depuis le projet d'origine restent simples.

```mermaid
flowchart LR
    A[JMdict.gz] --> B[Analyse XML<br/>sens anglais et français]
    B --> C[Flexions<br/>depuis les sens anglais]
    C --> W[Compléments<br/>complement.py]
    T[wiktionnaire.fre.tsv] --> W
    J[juge.fre.tsv] --> W
    M[traduction.fre.tsv] --> W
    W --> D[Sélection des sens<br/>select_senses]
    N[JMnedict.xml.gz] --> E[Analyse XML<br/>noms propres]
    D --> F[Écriture HTML et OPF]
    E --> F
    L[labels.py<br/>libellés français] --> F
    F --> G[kindlegen]
    G --> H[combined.mobi]
    A --> R[Contrôle de fidélité<br/>fidelity.py]
    N --> R
    T --> R
    J --> R
    M --> R
    F --> R
```

Les noms de JMnedict rejoignent le pipeline à l'écriture : ils ne passent ni par les flexions ni par la sélection des sens.

## Règle de sélection des sens

1. L'analyse ne garde que les sens anglais et ceux de la langue cible. Les autres langues de JMdict, et les sens vides, sont écartés dès la lecture.
2. Les catégories grammaticales et les flexions sont calculées à partir des sens anglais, avant toute sélection. C'est obligatoire : les sens français n'ont pas de catégorie (voir [Sources de données](sources-de-donnees.md)).
3. Si l'entrée a des sens français, ils sont affichés, seuls par défaut (voir l'option `--english` plus bas). Les catégories grammaticales, réunies depuis les sens anglais, sont affichées une fois, en tête du premier sens. Elles sont suivies des dialectes et des notes d'usage que **tous** les sens anglais portent : les sens français ne sont pas alignés sur les sens anglais, donc une note portée par une partie des sens anglais seulement pourrait ne pas s'appliquer au sens français.
4. Sinon, les sens anglais sont affichés, chacun précédé du marqueur `[en]` et suivi, comme dans le projet d'origine, de ses propres catégories et notes.
5. Si une entrée sans sens français a reçu des définitions du Wiktionnaire (voir [Compléments](#compléments-du-wiktionnaire)), elles sont affichées d'abord, chacune précédée du marqueur `[wikt]`, seules dans le mode par défaut (`fallback`), suivies de tous les sens anglais comme au point 4 dans les modes `partial` et `always`. Les catégories et les notes communes sont alors en tête de la première, comme au point 3. Il en va de même des définitions jugées (voir [Définitions jugées](#définitions-jugées)), précédées de `[jibiki]` ou de `[wikt]`, et des traductions par un modèle (voir [Traductions par un modèle](#traductions-par-un-modèle)), précédées de `[ia]`.
6. Les noms de JMnedict ne passent pas par cette sélection et ne portent pas de marqueur : ils n'ont pas de définition, seulement une transcription et un type, dont le libellé est en français.

L'option `--english` règle le sort de l'anglais quand le français existe :

- `fallback` (valeur par défaut) le masque toujours ;
- `partial` l'ajoute après le français quand l'entrée a moins de sens français que de sens anglais, et le masque sinon ;
- `always` l'ajoute après le français dans toutes les entrées.

Le mode `partial` a été le défaut quelques heures, le 1er janvier 2027 : à l'essai sur la Kindle, l'anglais après le français gênait la lecture, et `fallback` est redevenu le défaut.

L'anglais ajouté est complet, toujours marqué `[en]`, chaque sens avec ses catégories. Il compense le fait que le français de JMdict ne couvre pas toujours tous les sens d'un mot : 違う a quatre sens anglais et un seul sens français, « être différent; différer ». Comme les sens français ne sont pas alignés sur les sens anglais, rien ne dit lesquels manquent : le mode `partial` compare seulement leur nombre. Il ajoute donc parfois l'anglais à une entrée dont l'unique sens français réunit tous les sens anglais, et il ne voit pas un sens manquant dans une entrée qui a autant de sens dans les deux langues. Sur les données du 31 décembre 2026, il ajoute l'anglais à 5 300 entrées, dont 4 633 courantes, et 1,2 Mo de HTML (0,5 %).

Rendu de 食べる, dont JMdict donne deux sens anglais et un sens français, une ligne par sens (sans l'accent de hauteur, souligné dans le fichier). Les catégories sont placées dans le premier sens plutôt que sur une ligne à part, parce que la fenêtre de définition de la Kindle n'affiche que quelques lignes. Les définitions sont celles du fichier source.

| Mode | Rendu |
|---|---|
| `fallback` | **たべる【食べる;喰べる】**<br>_v1, vt_ manger |
| `partial`, `always` | **たべる【食べる;喰べる】**<br>_v1, vt_ manger<br>[en] _v1, vt_ to eat<br>[en] _v1, vt_ to live on (e.g. a salary); to live off; to subsist on |

Une entrée sans français, comme 食道, donne dans les trois modes : **しょくどう【食道】**, puis [en] _n_ esophagus; oesophagus; gullet.

Les deux sens anglais de 下さる portent les notes « honorific or respectful (sonkeigo) language » et « word usually written using kana alone ». Son sens français les reçoit donc, avec leur libellé français : _v5aru, vt, honorifique (sonkeigo), s'écrit en général en kana_ donner (hum.). Sur les données du 30 décembre 2026, 1 237 des 15 336 entrées en français affichent ainsi au moins une note. 1 106 autres ont des notes sur une partie de leurs sens anglais seulement : elles ne sont visibles que si les sens anglais sont affichés.

## Compléments du Wiktionnaire

Avec l'option `--complement`, `complement.py` ajoute aux entrées sans sens français des définitions lues dans `complements/wiktionnaire.fre.tsv`, un extrait du Wiktionnaire francophone versionné dans le dépôt. Le Makefile passe cette option par défaut (variable `COMPLEMENT`, à vider pour s'en passer). L'étape vient après l'analyse, donc après le calcul des flexions, qui ne change pas.

Le fichier associe des définitions à des mots japonais, pas à des entrées de JMdict. Une définition n'est rattachée à une entrée que si :

- l'entrée n'a aucun sens français ;
- le mot est une graphie ou une lecture de cette entrée et d'aucune autre ;
- la catégorie grammaticale de la page du Wiktionnaire concorde avec une des catégories de l'entrée ;
- les lectures données par la page du mot japonais, s'il y en a, comprennent une de celles de l'entrée.

Les définitions de la page du mot japonais passent avant les mots français qui le donnent comme traduction. Quand plusieurs graphies d'une entrée ont des définitions, celles d'une seule sont prises. Le texte n'est jamais modifié ; seul le registre (« familier », « argot »…) reçoit un libellé de `labels.py`.

Rendu de スマホ, après le titre de l'entrée : [wikt] _n, abréviation_ Smartphone. Dans les modes `partial` et `always` : [wikt] Smartphone., puis [en] _n, abréviation_ smartphone; smart phone. Le rapprochement se fait par graphie et non par sens : la définition du Wiktionnaire peut ne couvrir qu'une partie des sens du mot. Jusqu'au 1er janvier 2027, l'anglais suivait toujours pour cette raison ; il a été retiré du mode par défaut après l'essai sur la Kindle, où il gênait la lecture. Les chiffres et la fiabilité mesurée sont dans l'[étude](etudes/wiktionnaire.md).

## Définitions jugées

Avec l'option `--judged`, `complement.py` ajoute ensuite, aux entrées qui n'ont toujours aucun sens français, les définitions de `complements/juge.fre.tsv` : des définitions de Jibiki et du Wiktionnaire francophone, et des mots français des tables de traductions des Wiktionnaires japonais et anglais, qu'un modèle a acceptés pour cette entrée, en les comparant à ses sens anglais (voir la [feuille de route](feuille-de-route.md#enrichissement)). Le Makefile passe cette option par défaut (variable `JUDGED`, à vider pour s'en passer).

Ici, la définition est liée à l'entrée par son numéro `ent_seq`, que l'analyse lit désormais. Une entrée reçoit toutes ses définitions du fichier, dans l'ordre, si :

- elle n'a aucun sens français, ni de JMdict ni du Wiktionnaire par les règles ci-dessus ;
- ses sens anglais sont ceux que le juge a lus : le fichier porte une empreinte de ces sens, recalculée au build (`english_digest`) ;
- une des définitions rend son premier sens anglais, le sens principal. Une définition d'un sens secondaire, seule, tromperait.

Chaque définition porte la marque de sa source, `[jibiki]` ou `[wikt]`, et les sens anglais suivent. Les textes ne sont pas modifiés ; ceux de Jibiki gardent leurs marques de genre (`{m.}`, `{f.}`), que l'introduction du dictionnaire explique.

## Gloses de JMdict écartées

Avec l'option `--rejected`, `complement.py` retire d'abord, avant les trois étapes ci-dessus, les gloses françaises de JMdict listées dans `complements/rejets.fre.tsv` : celles que deux modèles, lisant séparément, ont trouvées fausses ou trompeuses (voir [complements/README.md](../complements/README.md)). Le Makefile passe cette option par défaut (variable `REJECTED`, à vider pour afficher toutes les gloses). C'est la seule exception à la règle « toutes les définitions de JMdict sont affichées », acceptée le 2 janvier 2027.

Chaque ligne désigne une glose par le numéro de l'entrée, l'empreinte de ses sens anglais et le texte de la glose ; elle n'a d'effet que tant que les trois concordent. Un sens sans glose restante disparaît, et une entrée sans sens français restant suit le chemin des entrées sans français. `fidelity.py` relit le fichier et applique la même règle avec son propre code : une glose écartée qui est affichée, ou une autre qui manque, fait échouer `make check`.

## Traductions par un modèle

Avec l'option `--translated`, `complement.py` ajoute enfin, aux entrées qui n'ont toujours aucun sens français, les traductions de `complements/traduction.fre.tsv` : des traductions des sens anglais de l'entrée, écrites par un modèle et acceptées une à une par un second (voir la [feuille de route](feuille-de-route.md#enrichissement)). Le Makefile passe cette option par défaut (variable `TRANSLATED`, à vider pour s'en passer). C'est la seule étape qui affiche un texte qu'aucune personne n'a écrit.

Chaque ligne du fichier est la traduction d'un sens anglais, désigné par le numéro de l'entrée et celui du sens. Une entrée reçoit toutes ses traductions, dans l'ordre des sens, si :

- elle n'a aucun sens français, ni de JMdict, ni du Wiktionnaire, ni des définitions jugées ;
- ses sens anglais sont ceux que le modèle a traduits (même empreinte que pour les définitions jugées) ;
- son premier sens anglais a une traduction.

Chaque traduction porte la marque `[ia]`. Dans le mode par défaut, les sens anglais ne sont pas affichés : un sens dont la traduction a été rejetée n'apparaît pas, et rien à l'écran ne permet de vérifier une traduction. Dans les modes `partial` et `always`, tous les sens anglais suivent, avec leurs catégories et leurs notes.

## Modifications par fichier

| Fichier | Modification |
|---|---|
| `Makefile` | Variables `GLOSS_LANG ?= fre` et `ENGLISH ?= fallback` ; `combined.opf` dépend de `JMdict.gz` (cible déjà ajoutée) à la place de `JMdict_e.gz` ; `SENTENCES ?= 0`. La variable ne peut pas s'appeler `LANG` : c'est la variable d'environnement de la locale, et `?=` laisserait sa valeur (`fr_FR.UTF-8` par exemple) l'emporter |
| `jmdict.py` | `parse_sense` lit `xml:lang` (absent = `eng`) ; options `--lang`, `--english`, `--rejected`, `--complement`, `--judged` et `--translated` ; titres pris dans `labels.py` |
| `dictionary.py` | Champs `lang` et `source` sur `Sense` ; fonction pure `select_senses` ; `write_index` reçoit la langue de sortie, écrit `DictionaryOutLanguage` et les marqueurs `[en]`, `[wikt]`, `[jibiki]` et `[ia]` ; `Entry` garde le numéro `ent_seq` |
| `labels.py` (nouveau) | Textes fixes en français : titres, textes de la couverture, les 26 types de nom de JMnedict, les 55 notes d'usage de JMdict, les 11 registres du Wiktionnaire |
| `complement.py` (nouveau) | Rattache les définitions du Wiktionnaire aux entrées sans sens français, puis les définitions jugées aux entrées qui restent, puis les traductions par un modèle à celles qui restent encore |
| `complements/` (nouveau) | `wiktionnaire.fre.tsv`, l'extrait du Wiktionnaire, produit par `tools/extract_wiktionnaire.py` ; `juge.fre.tsv`, les définitions acceptées par le juge, produit par `tools/judge_export.py` ; `traduction.fre.tsv`, les traductions écrites par un modèle et acceptées par un second, produit par `tools/translate.py` |
| `fidelity.py` (nouveau) | Compare chaque définition des fichiers générés aux fichiers sources, et compte les entrées affichées en français, en anglais, avec le Wiktionnaire, avec des définitions jugées, avec des traductions par un modèle, et les noms (`make check`) |
| `Combined-Frontmatter.fr.html` (nouveau) | Introduction en français, attribution de l'EDRDG, du Wiktionnaire et de Jibiki, licence, légende des marqueurs `[en]`, `[wikt]`, `[jibiki]` et `[ia]` et des codes grammaticaux |
| `tests/` | Extrait multilingue de JMdict, fichiers de référence français, tests unitaires de `select_senses` |
| `inflections.py`, `pronunciation.py`, `kana.py`, `cover.py` | Aucune |

`labels.py` et l'introduction sont, avec les traductions marquées `[ia]`, les seuls textes français qui ne viennent ni de l'EDRDG, ni du Wiktionnaire, ni de Jibiki. Ils ne contiennent que des libellés d'interface, pas de définitions : l'exigence « aucune traduction générée » porte sur les définitions. Un type ou une note sans libellé (ajouté à JMdict après coup, par exemple) garde son texte anglais, et le build l'annonce par un avertissement.

Les codes grammaticaux (`n`, `v5r`, `adj-i`) et les codes de dialecte (`ksb`) restent ceux de JMdict ; l'introduction en donne la légende. Les notes d'usage (`misc`) forment une liste fermée : elles sont affichées avec leur libellé français, y compris devant les sens anglais marqués `[en]`. Les précisions libres (`s_inf`, entre 《 》) sont du texte anglais attaché à un sens anglais ; elles ne sont affichées qu'avec lui. Dans la sortie française, les catégories et les notes sont séparées par une virgule et une espace, parce que les libellés contiennent des espaces.

Le titre du dictionnaire est court et commence par le sens de traduction : « JP-FR JMdict + JMnedict ». Les listes de la Kindle tronquent les titres longs. La couverture porte « JP-FR » en grand et « JMdict + JMnedict » en dessous ; elle est dessinée avec la police fournie avec Pillow, qui n'a aucune lettre accentuée, donc ses textes n'en ont pas. Le titre en toutes lettres, « Dictionnaire japonais-français JMdict et noms propres japonais JMnedict », est en tête de l'introduction.

Les phrases d'exemple sont désactivées dans la version 1 : l'index Tatoeba utilisé par le projet d'origine relie chaque phrase japonaise à une traduction anglaise seulement.

## Build

Le build se fait en deux temps, parce que le binaire `kindlegen` téléchargé par le Makefile est un exécutable Linux i386, qui ne tourne pas sur un Mac Apple Silicon.

1. `make JMdict.gz JMnedict.xml.gz` télécharge les deux sources depuis www.edrdg.org (34 Mo au total).
2. `python3 jmdict.py -d c --lang fre -p -i` produit `combined.opf`, un fichier HTML par syllabe initiale, la couverture et le rapport de couverture.
3. `kindlegen combined.opf -c1` compile le tout en `combined.mobi`.
4. `make test` lance les tests ; `make sample.mobi` construit le livre d'essai pour l'appareil.

Les commandes à lancer et le détail de la CI sont dans [Build et CI](build-et-ci.md).

| Environnement | Usage | État |
|---|---|---|
| macOS arm64, Python 3.15, uv | Étapes 1, 2 et 4 | Disponible |
| GitHub Actions, Ubuntu | Toutes les étapes, à chaque push (workflow `build.yml`) | En service |
| Docker, image `linux/386` | Étape 3 en local | Docker est installé ; l'exécution de `kindlegen` en émulation reste à vérifier |
| Kindle Previewer 3 pour macOS | Étape 3 en local, avec le `kindlegen` qu'il embarque | Non installé ; compatibilité à vérifier |

## Contraintes Kindle

La Kindle ne déconjugue rien à partir du dictionnaire : elle cherche le texte sélectionné dans son index. Tout ce qui doit être trouvé doit donc figurer dans l'index, graphie par graphie et forme par forme.

- **Langues déclarées.** Le fichier OPF déclare `DictionaryInLanguage` à `ja` et `DictionaryOutLanguage` à `fr`. La Kindle propose alors le dictionnaire pour les livres en japonais.
- **Un dictionnaire par défaut par langue.** D'où le fichier combiné : avec deux fichiers, la recherche d'un nom propre demanderait de changer de dictionnaire à la main.
- **Flexions.** Chaque graphie est une balise `idx:orth`, chaque forme fléchie une balise `idx:iform`. Ce mécanisme n'existe que sur les Kindle e-ink.
- **Firmware 5.20 et suivants.** D'après le [ticket 35](https://github.com/jmdict-kindle/jmdict-kindle/issues/35) du projet d'origine, une sélection manuelle contenant des kana ne trouve plus rien, quel que soit le dictionnaire. L'appui long trouve les formes du dictionnaire, et les formes conjuguées seulement quand l'analyseur de la Kindle les découpe bien. Aucun contournement n'est connu côté dictionnaire.
- **Taille.** `kindlegen` refuse un livre de plus de 325 Mio de texte environ. Le dictionnaire combiné anglais en fait 163 Mio avec les phrases d'exemple ; la version française, sans phrases, sera plus petite.
- **Compression.** `-c1` par défaut. `-c2` donne un fichier plus petit, mais la compilation est beaucoup plus lente.
- **Installation.** Le fichier se copie dans `documents/dictionaries`. Les Kindle récentes se connectent en MTP : sur macOS il faut un client MTP, et le script `tests/device/upload.sh` ne fonctionne que sous Linux.

## Vérification

La précision se vérifie à trois niveaux : la sortie anglaise ne change pas, chaque définition française affichée existe dans sa source, et les recherches aboutissent sur l'appareil.

| Niveau | Contrôle | Critère de réussite |
|---|---|---|
| Non-régression | `make test` avec `--lang eng` | Les fichiers de référence existants passent sans mise à jour |
| Sélection des sens | Tests unitaires de `select_senses` : entrée avec et sans français, modes `fallback`, `partial` et `always` | Chaque cas donne le rendu décrit plus haut |
| Flexions | Test sur un verbe ayant des sens français | Les balises `idx:iform` sont identiques à celles de la version anglaise |
| Fidélité | `make check` sur le build complet : les définitions non marquées `[en]` d'une entrée sont exactement les sens français d'une entrée de JMdict qui a les mêmes graphies, dans le même ordre | Zéro écart |
| Compléments | `make check` : les définitions marquées `[wikt]` d'une entrée sont exactement celles que les règles donnent, recalculées par `fidelity.py` à partir de l'extrait du Wiktionnaire ; de même pour les définitions jugées, à partir de `juge.fre.tsv`, et pour les traductions marquées `[ia]`, à partir de `traduction.fre.tsv` | Zéro écart |
| Couverture | Décompte de `make check` | 15 336 entrées en français sur les données du 30 décembre 2026 (le filtrage des graphies rares n'en retire aucune) ; 9 583 avec le Wiktionnaire, 6 316 avec des définitions jugées et 7 745 avec des traductions par un modèle sur celles du 31 décembre |
| Référence française | Fichiers `tests/golden/combined-fr.*`, relus à la main à leur création | Tout changement ultérieur apparaît dans le diff |
| Appareil | Livre d'essai `sample.mobi` (`tests/device/sample.fr.html`), ouvert sur la Paperwhite | Un mot courant, un verbe conjugué, un mot sans français et un nom propre donnent chacun le résultat attendu, dans les limites du firmware |

Le contrôle de fidélité est la garantie directe de l'exigence « pas de mots inventés » : il échoue si une définition française affichée ne vient pas du fichier source. Pour les traductions marquées `[ia]`, il garantit seulement qu'elles sont celles du fichier versionné, à leur place et avec leur marque : leur justesse repose sur la vérification par le second modèle.

`fidelity.py` relit les fichiers `entry-*.html` générés et les deux fichiers sources. Il lit les sources avec un autre analyseur XML que celui du générateur (ElementTree), pour qu'une erreur du générateur ne se répète pas dans son contrôle. Chaque entrée générée doit correspondre à une entrée source qui a toutes ses graphies et lectures, dans l'un de ces trois cas :

- une entrée de JMdict qui a des sens français : tous ses sens français, sans marque et dans l'ordre, suivis de tous ses sens anglais marqués `[en]` ou d'aucun, selon le mode `--english` que `make check` transmet (sans cette option, les deux sont acceptés) ;
- une entrée de JMdict sans sens français : tous ses sens anglais, marqués `[en]` (ou aucun, dans le mode `fallback`, si elle reçoit des définitions d'une autre source), précédés des définitions du Wiktionnaire qui lui reviennent, marquées `[wikt]`, s'il y en a, ou sinon des définitions jugées qui lui reviennent, marquées `[jibiki]` ou `[wikt]`, ou sinon des traductions qui lui reviennent, marquées `[ia]` ;
- une entrée de JMnedict : toutes ses transcriptions, sans marque.

Le contrôle couvre donc aussi les définitions anglaises et les noms, et il détecte un sens français manquant ou une entrée française affichée en anglais. Les textes sont comparés aux espaces près : le générateur retire les espaces en bout de glose et la minification réduit les espaces doubles. Les libellés en italique et les précisions entre 《 》 ne sont pas des définitions et ne sont pas contrôlés.

Pour les définitions du Wiktionnaire, `fidelity.py` relit l'extrait et applique les règles de rattachement avec son propre code, sans rien importer de `complement.py`. Une définition `[wikt]` en trop, manquante, modifiée ou placée sur une entrée qui a du français est un écart. L'extrait lui-même n'est pas comparé au Wiktionnaire à chaque build : il se régénère avec `tools/extract_wiktionnaire.py`, qui ne reformule rien.

Pour les définitions jugées, `fidelity.py` relit `juge.fre.tsv` et applique les trois conditions avec son propre code : numéro de l'entrée, empreinte des sens anglais recalculée à partir du fichier source, premier sens. Il vérifie le texte, l'ordre et la marque de chaque définition. Il ne vérifie pas le jugement lui-même, c'est-à-dire que la définition rend bien le sens : c'est le rôle des témoins et de la relecture d'échantillons décrits dans la feuille de route.

Pour les traductions par un modèle, `fidelity.py` relit `traduction.fre.tsv` et applique de même ses conditions avec son propre code : une traduction `[ia]` en trop, manquante, modifiée, dans le désordre, ou placée sur une entrée qui a une définition d'une autre origine est un écart. Il ne vérifie pas la traduction elle-même.

Le fichier prévu à l'origine s'appelait `coverage.py`. Ce nom masquerait le paquet `coverage` dont `pytest-cov` a besoin, et le décompte se fait sur les mêmes fichiers que le contrôle : les deux sont réunis dans `fidelity.py`. La génération affiche aussi, à chaque build, le nombre d'entrées qui ont des sens français et le nombre de celles qui n'en ont pas.
