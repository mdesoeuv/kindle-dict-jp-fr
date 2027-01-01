# Dictionnaire japonais-français pour Kindle

Un dictionnaire japonais-français pour les liseuses Kindle e-ink, avec recherche des noms propres et des formes conjuguées. C'est un fork de [jmdict-kindle](https://github.com/jmdict-kindle/jmdict-kindle), qui produit le même dictionnaire en japonais-anglais.

> **État du projet (31 décembre 2026) : le dictionnaire français se construit et GitHub Actions compile `combined.mobi` ; il reste l'essai complet sur la Kindle et la relecture, par une personne, d'un échantillon des traductions écrites par un modèle.** `make check` vérifie que chaque définition affichée est celle de son fichier source. La phase d'enrichissement est terminée pour les mots courants et pour les mots fréquents (priorité `nf` de JMdict) : 99,2 % des premiers et 99,1 % des seconds ont une définition française, dont 78,7 % des mots courants par un texte écrit par une personne. Sur l'ensemble de JMdict, 17,8 % des entrées ont une définition française ; les autres s'affichent en anglais. Les étapes et les décisions sont dans la [feuille de route](docs/feuille-de-route.md).

## Ce que contient le dictionnaire

- **Des définitions reprises telles quelles, sauf une exception signalée.** Chaque définition française vient telle quelle de [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html), du [Wiktionnaire](https://fr.wiktionary.org/) ou de [Jibiki](https://jibiki.fr), sauf celles qui portent la marque `[ia]`, traduites de l'anglais par un modèle (voir plus bas). Un contrôle automatique, `make check`, le vérifie sur le dictionnaire complet : il échoue si une définition affichée ne se retrouve pas, avec sa marque, dans le fichier dont elle vient. Seuls les libellés (types de nom, notes d'usage, registres) et la page d'introduction sont écrits en français, dans `labels.py` et `Combined-Frontmatter.fr.html`.
- **Sens manquants affichés en anglais.** Le français de JMdict ne couvre pas toujours tous les sens d'un mot. Quand une entrée a moins de sens français que de sens anglais (5 300 entrées), tous ses sens anglais suivent le français, marqués `[en]`.
- **Complément du Wiktionnaire, signalé.** JMdict n'a une définition française que pour 7,0 % de ses entrées (54,4 % des mots courants). Pour 9 583 autres entrées, le dictionnaire affiche une définition du Wiktionnaire, précédée du marqueur `[wikt]` et suivie des définitions anglaises de JMdict. 62,4 % des mots courants ont ainsi une définition française.
- **Définitions choisies par un modèle, signalées.** Pour 6 316 mots courants ou fréquents encore sans français, le dictionnaire affiche des définitions de Jibiki, marquées `[jibiki]`, ou des Wiktionnaires francophone, japonais et anglais, marquées `[wikt]`, qu'un modèle a acceptées une à une en les comparant aux définitions anglaises de JMdict. Le modèle choisit, il n'écrit rien : chaque texte est celui de sa source. Les définitions anglaises suivent toujours. 78,7 % des mots courants ont alors une définition française.
- **Traductions par un modèle, signalées.** Pour 7 745 mots courants ou fréquents qui restaient sans français, le dictionnaire affiche une traduction des sens anglais de JMdict écrite par un modèle, précédée du marqueur `[ia]`. C'est la seule exception à la règle des définitions reprises telles quelles. Un second modèle, qui n'a pas vu le travail du premier, a vérifié chaque traduction et rejeté celles dont il doutait ; une personne n'en a relu que 20, tirées au hasard, toutes justes. Les définitions anglaises, qui restent la référence, suivent toujours. 99,2 % des mots courants ont alors une définition française (17,8 % de toutes les entrées de JMdict).
- **Repli sur l'anglais, signalé.** Les autres entrées, 82,2 % de JMdict et surtout des mots rares, affichent la définition anglaise, précédée du marqueur `[en]`.
- **Noms propres.** Les 743 712 noms de [JMnedict](https://www.edrdg.org/enamdict/enamdict_doc.html) sont dans le même fichier que le vocabulaire, pour qu'un nom rencontré dans un livre donne sa lecture sans changer de dictionnaire.
- **Formes conjuguées.** Un verbe ou un adjectif fléchi renvoie à son entrée, comme dans le projet d'origine.
- **Un seul fichier.** Le build produit `combined.mobi`, à copier sur la liseuse.

## Ce qui reste à faire

- **Essai complet sur la Kindle.** Le livre d'essai `sample.mobi` a une ligne par cas à vérifier (formes conjuguées, noms propres, ordre des entrées, marques `[en]`, `[wikt]`, `[jibiki]` et `[ia]`), avec ce que la recherche doit afficher. Seules quelques recherches ont été vérifiées sur l'appareil.
- **Relecture des traductions `[ia]`.** Le 1er janvier 2027, une personne a relu 20 des 10 422 traductions affichées, tirées au hasard par `tools/sample_translations.py` : toutes sont justes. La relecture s'est arrêtée là : elle dit que le taux d'erreur est probablement sous 14 %, pas davantage.
- **Mise à jour des compléments.** Une définition jugée ou une traduction n'est affichée que tant que les sens anglais de son entrée n'ont pas changé dans JMdict : environ 0,3 % des entrées servies se perdent chaque mois ([étude](docs/etudes/peremption.md)). Le build en affiche le nombre ; le rythme des nouveaux jugements reste à décider.
- **Mots sans priorité de fréquence.** Environ 180 000 entrées restent en anglais. La suite (une liste de fréquence tirée de romans, puis un pilote sur les définitions de Jibiki) est décrite dans la [feuille de route](docs/feuille-de-route.md#questions-ouvertes).

## Documentation

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture.md) | Code existant, langue en paramètre, règle de choix entre français et anglais, compléments, build, contraintes Kindle, vérification |
| [Build et CI](docs/build-et-ci.md) | Obtenir le `.mobi` par GitHub Actions ou en local, workflows, publication d'une version, échecs courants |
| [Sources de données](docs/sources-de-donnees.md) | Contenu et couverture mesurée de JMdict et JMnedict, extrait du Wiktionnaire, définitions jugées, traductions par un modèle, licences |
| [Feuille de route](docs/feuille-de-route.md) | Étapes de la version 1 et de l'enrichissement, décisions prises, risques, questions ouvertes |
| [Étude : Jibiki](docs/etudes/jibiki.md) | Source écartée en bloc, puis reprise définition par définition : gain mesuré et défauts |
| [Étude : Wiktionnaire](docs/etudes/wiktionnaire.md) | Source retenue : règles de rapprochement, gain mesuré et fiabilité |
| [Étude : fréquence](docs/etudes/frequence.md) | Couverture française par tranche de fréquence, après chaque palier de l'enrichissement |
| [Étude : péremption](docs/etudes/peremption.md) | Entrées qui perdent leurs définitions jugées ou leurs traductions quand JMdict change |
| [Compléments](complements/README.md) | Format et régénération de l'extrait du Wiktionnaire, du fichier des définitions jugées et de celui des traductions |
| [AGENTS.md](AGENTS.md) | Vue d'ensemble du code et des commandes, en anglais (fichier du projet d'origine) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Règles de contribution du projet d'origine, en anglais |

## Appareils

Le dictionnaire vise la Kindle Paperwhite 2026. Un premier essai y est concluant ; l'essai complet, avec le livre d'essai, reste à faire.

Deux limites sont connues :

- **Firmware 5.20 et suivants.** Le projet d'origine signale que la sélection manuelle d'un mot contenant des kana ne trouve plus rien, quel que soit le dictionnaire, ceux d'Amazon compris ([ticket 35](https://github.com/jmdict-kindle/jmdict-kindle/issues/35)). L'appui long fonctionne pour les formes du dictionnaire, et seulement en partie pour les formes conjuguées. Les mots écrits uniquement en kanji, dont la plupart des noms propres, ne sont pas touchés.
- **Applications Kindle Android et iOS.** Elles ignorent les formes conjuguées. Le dictionnaire n'est pas prévu pour elles.

## Construire le dictionnaire

Ces commandes construisent le dictionnaire japonais-français. Avec `GLOSS_LANG=eng SENTENCES=5`, elles construisent les dictionnaires japonais-anglais du projet d'origine.

Le plus simple est de laisser GitHub Actions le faire : chaque push compile le dictionnaire, et l'artefact `mobi` de l'exécution contient `combined.mobi` et le livre d'essai `sample.mobi`. En local, il faut [uv](https://docs.astral.sh/uv/), `make` et `wget` (`brew install uv wget` sur macOS) :

```sh
uv sync                         # environnement Python
uv run make test                # tests sur les extraits de tests/data, sans téléchargement
uv run make combined.opf        # génération Python seule (HTML, couverture, OPF)
uv run make check               # contrôle des définitions générées et décompte par langue
uv run make combined.mobi       # génération puis compilation kindlegen (Linux seulement)
uv run make sample.mobi         # livre d'essai pour l'appareil (Linux seulement)
```

`kindlegen` est un exécutable Linux i386 : sur un Mac, tout fonctionne sauf les deux dernières commandes. [Build et CI](docs/build-et-ci.md) détaille le lancement à la main, le téléchargement du résultat, la publication d'une version et les échecs courants.

Les options du build (langue des définitions, anglais affiché ou non à côté du français, compression, prononciation, phrases d'exemple) sont décrites en tête du `Makefile`. Par défaut, les sens anglais suivent la définition française de JMdict quand elle a moins de sens qu'eux ; `make combined.opf ENGLISH=always` les affiche dans toutes les entrées, et `ENGLISH=fallback` seulement dans celles qui n'ont pas de français. De même, `make combined.opf TRANSLATED=` construit le dictionnaire sans les traductions écrites par un modèle, et `make combined.opf COMPLEMENT= JUDGED= TRANSLATED=` sans aucun complément à JMdict.

## Installer sur la Kindle

1. Brancher la Kindle en USB. Les modèles récents se connectent en MTP et non comme un disque : sur macOS, il faut un client MTP, par exemple [OpenMTP](https://openmtp.ganeshrvel.com/), gratuit et sans compte (`brew install --cask openmtp`). Déverrouiller la Kindle, et fermer les autres applications qui l'utilisent.
2. Copier `combined.mobi` dans le dossier `documents/dictionaries`.
3. Débrancher, puis attendre la fin de l'indexation : les recherches ne sont fiables qu'ensuite.
4. Dans _Paramètres > Langue et dictionnaires > Dictionnaires_, choisir le dictionnaire comme dictionnaire par défaut pour le japonais.

Pour l'essai, copier aussi `sample.mobi` dans `documents`. Sous Linux, `tests/device/upload.sh combined` copie les deux fichiers par MTP (avec `gio`) et supprime les dossiers `.sdr` des anciennes copies, pour que la Kindle les réindexe.

## Mesures

Les chiffres de couverture cités dans la documentation sont reproductibles avec les scripts du dossier [tools/](tools/), sur les fichiers téléchargés depuis leurs sources :

```sh
python3 tools/measure_coverage.py JMdict.gz JMnedict.xml.gz
python3 tools/measure_jibiki.py JMdict.gz jibiki.fr_jpn_fra.xml.gz
python3 tools/measure_wiktionnaire.py JMdict.gz kaikki.org-dictionary-Japonais.jsonl
python3 tools/measure_frequency.py JMdict.gz complements/wiktionnaire.fre.tsv complements/juge.fre.tsv complements/traduction.fre.tsv
python3 tools/measure_decay.py complements/juge.fre.tsv complements/traduction.fre.tsv jmdict-eng-*.json.tgz
```

Les autres scripts de `tools/` produisent les fichiers de `complements/` : `extract_wiktionnaire.py` pour l'extrait du Wiktionnaire, `judge_*.py` pour les définitions jugées, `translate.py` pour les traductions. Les étapes sont dans [complements/README.md](complements/README.md).

## Synchroniser avec le projet d'origine

Le dépôt distant `upstream` pointe sur jmdict-kindle. La branche `main` part de son commit `1b3b7f4` (version 3.0, 6 décembre 2026).

```sh
git fetch upstream
git merge upstream/main
```

## Licences

- **Données.** JMdict et JMnedict appartiennent à l'[EDRDG](https://www.edrdg.org/edrdg/licence.html) et sont distribués sous licence CC BY-SA 4.0. Les définitions de `complements/wiktionnaire.fre.tsv` viennent du [Wiktionnaire](https://fr.wiktionary.org/) francophone, sous la même licence ; celles de `complements/juge.fre.tsv` viennent de [Jibiki](https://jibiki.fr) (CC0) et des Wiktionnaires francophone, [japonais](https://ja.wiktionary.org/) et [anglais](https://en.wiktionary.org/) (CC BY-SA 4.0). Les traductions de `complements/traduction.fre.tsv` sont dérivées des définitions anglaises de JMdict. Le dictionnaire produit sera redistribué : il doit citer l'EDRDG et le Wiktionnaire, et rester sous cette licence.
- **Code.** Licence MIT (voir [LICENSE](LICENSE)), sauf `inflections.py`, sous GPL-2.0 ou ultérieure.
- **Prononciation.** Les données d'accent de hauteur viennent de [nhk-pronunciation](https://github.com/javdejong/nhk-pronunciation) et de [kanjium](https://github.com/mifunetoshiro/kanjium).

## Crédits

- José Fonseca et les contributeurs de [jmdict-kindle](https://github.com/jmdict-kindle/jmdict-kindle), dont ce projet reprend le code.
- Jim Breen et l'[EDRDG](https://www.edrdg.org/) pour JMdict et JMnedict, ainsi que les contributeurs des définitions françaises.
- Les contributeurs du [Wiktionnaire](https://fr.wiktionary.org/) francophone, et ceux des Wiktionnaires japonais et anglais, pour les définitions marquées `[wikt]`, et Tatu Ylonen pour [wiktextract](https://github.com/tatuylonen/wiktextract) et kaikki.org, dont vient leur extraction.
- Mathieu Mangeot-Nagata et les contributeurs de [Jibiki](https://jibiki.fr) pour les définitions marquées `[jibiki]`.
- Le projet [Tatoeba](https://tatoeba.org/) pour les phrases d'exemple du dictionnaire anglais.
- Choplair-network pour le [conjugueur Nihongo](http://www.choplair.org/?Nihongo%20conjugator), à l'origine de `inflections.py`.
- javdejong et mifunetoshiro pour les données de prononciation.
