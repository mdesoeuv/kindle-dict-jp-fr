# Build et CI

Ce document explique comment obtenir `combined.mobi`, sur GitHub Actions ou en local, et ce que fait la CI. L'installation sur la liseuse est décrite dans le [README](../README.md#installer-sur-la-kindle).

`kindlegen`, qui compile le `.mobi`, n'existe qu'en binaire Linux i386. Sur un Mac, la génération et les contrôles tournent en local, et la compilation passe par GitHub Actions.

## Obtenir le `.mobi` par GitHub Actions

Chaque push, sur n'importe quelle branche, lance le workflow `build`. Pour le lancer à la main sur une branche déjà poussée :

- sur GitHub : onglet _Actions_ > _build_ > _Run workflow_, choisir la branche et laisser `release` décoché ;
- avec le client `gh` :

```sh
gh workflow run build.yml --repo mdesoeuv/kindle-dict-jp-fr --ref NOM_DE_LA_BRANCHE
```

Le workflow prend une dizaine de minutes. Pour suivre l'exécution et récupérer les fichiers :

```sh
gh run list --repo mdesoeuv/kindle-dict-jp-fr --workflow build.yml   # donne l'identifiant
gh run watch IDENTIFIANT --repo mdesoeuv/kindle-dict-jp-fr
gh run download IDENTIFIANT --repo mdesoeuv/kindle-dict-jp-fr --name mobi --dir mobi
```

L'artefact `mobi` (95 Mo au 31 décembre 2026) se télécharge aussi en bas de la page de l'exécution, une fois connecté à GitHub. Il est conservé 90 jours et contient :

| Fichier | Contenu |
|---|---|
| `combined.mobi` | Le dictionnaire à installer : vocabulaire et noms propres |
| `jmdict.mobi` | Le vocabulaire seul |
| `jmnedict.mobi` | Les noms propres seuls |
| `sample.mobi` | Le livre d'essai pour l'appareil |

`--repo` est nécessaire : le dépôt a aussi le dépôt distant `upstream`, que `gh` pourrait choisir.

## Construire en local

Prérequis : [uv](https://docs.astral.sh/uv/), `make` et `wget`. `uv run` place l'environnement Python du projet en tête du `PATH` ; sans lui, `make` utilise le `python3` du système, qui n'a en général pas `htmlmin`.

```sh
uv sync                                 # une fois : environnement Python
uv run make test                        # tests, sans téléchargement
uv run make combined.opf                # télécharge les sources, génère le HTML, la couverture et l'OPF
uv run make check                       # compare chaque définition aux sources
uv run pre-commit run --all-files       # format et analyse statique, comme la CI
```

Sous Linux x86 (ou WSL 2), la compilation suit :

```sh
uv run make combined.mobi               # un seul dictionnaire
uv run make                             # les trois
uv run make sample.mobi                 # le livre d'essai
```

`make` ne retélécharge pas les sources déjà présentes. Pour passer à l'édition du jour de JMdict et JMnedict :

```sh
make -B JMdict.gz JMnedict.xml.gz
```

`make clean` supprime les fichiers générés **et les sources téléchargées** ; `make clean_all` supprime aussi les `.mobi`.

Les options se passent en variables, par exemple `uv run make combined.opf TRANSLATED=` pour un dictionnaire sans les traductions par un modèle. Leur liste est en tête du [Makefile](../Makefile). La CI utilise les valeurs par défaut.

## Le workflow `build`

[`build.yml`](../.github/workflows/build.yml) se lance à chaque push et à chaque pull request, le 1er de chaque mois à 0 h UTC, et à la main. Un nouveau push sur une branche annule l'exécution précédente de cette branche, sauf sur `main` et sur les tags.

| Job | Ce qu'il fait | Dépend de |
|---|---|---|
| `pre-commit` | Tous les contrôles de `.pre-commit-config.yaml` sur tous les fichiers | |
| `test` | `make coverage` avec les paquets Python d'Ubuntu ; couverture de tests dans le résumé de l'exécution | |
| `test-python` | `make test` avec Python 3.11 et 3.15 et les dernières dépendances | |
| `build` | Les trois dictionnaires, le livre d'essai, `make check`, puis l'artefact `mobi` | les trois précédents |
| `release` | Le brouillon de publication, dans les cas décrits plus bas | `build` |

- **`make check` est bloquant.** Une définition qui ne correspond pas à sa source fait échouer `build`, et aucun artefact n'est produit. Le décompte des entrées par langue est dans le résumé de l'exécution.
- **Sources en cache.** `build` garde JMdict et JMnedict jusqu'à 48 heures, puis les retélécharge ; si le serveur ne répond pas, il reprend la dernière copie. Deux exécutions proches peuvent donc utiliser la même édition. Un build de tag télécharge toujours les sources.
- **Codecov.** L'envoi de la couverture de tests demande un secret `CODECOV_TOKEN`, qui n'est pas défini dans ce dépôt. Son absence ne fait pas échouer le job.

## Publier une version

Le job `release` crée un **brouillon** avec les trois dictionnaires, sans le livre d'essai. Rien n'est public avant qu'une personne le publie, depuis la page _Releases_ de GitHub.

| Déclencheur | Nom de la version |
|---|---|
| 1er janvier, avril, juillet et octobre, depuis `main` | Version du projet et date des données, par exemple `3.0.20270101` |
| Lancement à la main avec `release` coché | Le même |
| Push d'un tag | Le nom du tag |

Dans les deux premiers cas, rien n'est créé si la version ou le tag existe déjà. À la main :

```sh
gh workflow run build.yml --repo mdesoeuv/kindle-dict-jp-fr --ref main -f release=true
```

Les notes listent les titres des commits depuis la dernière version publiée. Au 31 décembre 2026, le dépôt n'en a aucune et ce job n'y a jamais tourné : à la première publication, cette liste sera vide et les notes seront à compléter à la main.

## Autres automatismes

- [`codeql.yml`](../.github/workflows/codeql.yml) analyse la sécurité du code Python et des workflows à chaque push sur `main`, à chaque pull request vers `main` et le 15 du mois. Les résultats sont dans _Security > Code scanning_.
- [Dependabot](../.github/dependabot.yml) ouvre chaque mois une pull request pour les actions GitHub et une pour les outils de `pre-commit`.

GitHub ne lance les exécutions planifiées que depuis `main`, et les suspend dans un dépôt public resté 60 jours sans activité ; elles se réactivent dans l'onglet _Actions_.

## Quand la CI échoue

```sh
gh run view IDENTIFIANT --repo mdesoeuv/kindle-dict-jp-fr --log-failed
```

| Job en échec | À faire en local |
|---|---|
| `pre-commit` | `uv run pre-commit run --all-files`, qui corrige lui-même le format, puis commiter les corrections |
| `test`, `test-python` | `uv run make test` ; si le changement de sortie est voulu, `uv run pytest --update-golden` et commiter les fichiers de référence |
| `build`, étape `check` | `uv run make check`, qui affiche les entrées sans correspondance |
| `build`, étape `make` | Lire le journal : téléchargement impossible, ou erreur de `kindlegen` (voir la limite de taille dans l'[architecture](architecture.md#contraintes-kindle)) |
