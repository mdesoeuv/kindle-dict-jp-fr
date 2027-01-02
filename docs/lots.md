# Lots mensuels d'enrichissement

Ce document est la procédure d'un lot : donner une définition française aux entrées en anglais seul que l'on rencontre le plus dans les livres, 1 000 à la fois. Il est écrit pour l'agent qui exécute le lot et pour la personne qui le relit. Le pourquoi est dans la [feuille de route](feuille-de-route.md#lots-mensuels).

Un lot suit les paliers 3 et 4 de l'enrichissement : d'abord des définitions écrites par des personnes, qu'un juge accepte ou rejette ; puis, pour les entrées restantes, des traductions écrites par un modèle et vérifiées par un autre.

## Règles

Ces règles passent avant tout le reste. En cas de doute sur l'une d'elles, arrêter et demander.

1. **L'agent qui conduit le lot n'écrit aucune définition et ne rend aucun verdict.** Il lance les outils et confie chaque lecture à un sous-agent neuf. Il ne modifie jamais à la main un fichier de `complements/`, ni un fichier de traductions ou de verdicts rendu par un sous-agent : un fichier refusé est supprimé et sa lecture refaite par un nouveau sous-agent.
2. **Un sous-agent ne lit que sa consigne et son lot.** Il ne lit jamais un dossier `keys/`, qui désigne les témoins. Les deux juges d'un lot sont deux sous-agents distincts ; le vérificateur d'une traduction n'est jamais le sous-agent qui l'a écrite.
3. **Le fichier `JMdict.gz` ne change pas entre le début et la fin d'un lot.** `tools/lot.py same` le contrôle avant chaque export.
4. **Ne jamais rediriger un export vers le fichier qu'il lit.** Écrire dans le dossier du lot, puis copier.
5. **Ne jamais relancer une étape de préparation** (`judge_prepare.py`, `judge_translations.py`, `translate.py prepare`) dans un dossier qui a déjà des lots : les numéros changeraient sous les verdicts.
6. **Ne jamais lancer `make clean`** : il efface `cache/`, donc la liste de fréquence et les sources.
7. **Rien de `cache/` ni de `judge/` n'est commité** (ils sont ignorés par git). La liste du corpus BCCWJ et ce qui en dérive ne doivent pas être redistribués : ne citer dans les documents versionnés que des chiffres, jamais la liste des mots d'un lot.
8. **Pas de commit ni de push sans l'accord de la personne**, donné après sa relecture (étape 8).

## Avant de commencer

```sh
cd /chemin/du/depot
P=.venv/bin/python
S=cache/sources
LOT=judge/lots/2027-02        # l'année et le mois du lot
git status --short            # doit être vide
ls cache/bccwj/luw2.zip $S/jibiki.fr_jpn_fra.xml.gz $S/raw-wiktextract-data.jsonl.gz \
   $S/kaikki.org-dictionary-English.jsonl.gz
```

Si un de ces fichiers manque, arrêter et le dire : leurs adresses sont dans [sources-de-donnees.md](sources-de-donnees.md) et dans `tools/measure_books.py`.

Prendre le JMdict du jour, pour que le lot porte sur les données du build du mois :

```sh
rm -f JMdict.gz JMnedict.xml.gz && make JMdict.gz JMnedict.xml.gz
```

## Étape 1 : la liste et le lot

```sh
mkdir -p $LOT
$P tools/measure_books.py JMdict.gz cache/bccwj/luw2.zip complements/wiktionnaire.fre.tsv \
    complements/juge.fre.tsv complements/traduction.fre.tsv cache/bccwj/anglais-seul.tsv \
    > $LOT/mesure-avant.txt
$P tools/lot.py new JMdict.gz cache/bccwj/anglais-seul.tsv $LOT 1000
```

`measure_books.py` (une minute) récrit la liste des entrées en anglais seul, par fréquence dans les livres. `lot.py new` en prend les 1 000 premières qui ne sont dans aucun lot précédent et note la date de JMdict. Une entrée n'est tentée qu'une fois : celle qu'un lot laisse en anglais n'est pas reprise.

La couverture avant le lot est dans `$LOT/mesure-avant.txt` : le pourcentage « French » de la ligne qui suit `== books (PB + LB)`.

## Étape 2 : juge sur Jibiki et le Wiktionnaire francophone

```sh
$P tools/judge_prepare.py JMdict.gz complements/wiktionnaire.fre.tsv \
    $S/jibiki.fr_jpn_fra.xml.gz $LOT/judge 60 list:$LOT/entries.tsv
```

Chaque fichier de `$LOT/judge/batches/` est lu par **deux** sous-agents distincts, `a` et `b`. Consigne à donner à chacun, sans rien ajouter sur le contenu :

> Lis `tools/judge_prompt.md` et suis-le exactement. `BATCH` est `judge/lots/2027-02/judge/batches/001.txt`. `VERDICTS` est `judge/lots/2027-02/judge/verdicts/001.a.tsv`. Ne lis aucun autre fichier.

Le second juge écrit `001.b.tsv`. Les lectures sont indépendantes : on peut les lancer en parallèle. Puis :

```sh
$P tools/judge_collect.py $LOT/judge 2
```

Une ligne `REFUSED` désigne un fichier de verdicts mal formé ou qui accepte un témoin : le supprimer, faire relire ce lot par un nouveau sous-agent, relancer `judge_collect.py`. Si le même témoin est accepté une seconde fois, arrêter et le signaler à la personne (un témoin tiré au hasard peut, rarement, convenir au mot ; c'est à elle d'en décider).

## Étape 3 : juge sur les tables de traductions des Wiktionnaires

```sh
$P tools/lot.py same JMdict.gz $LOT && \
$P tools/judge_export.py JMdict.gz complements/juge.fre.tsv $LOT/judge > $LOT/juge.1.tsv
$P tools/judge_translations.py JMdict.gz complements/wiktionnaire.fre.tsv $LOT/juge.1.tsv \
    $S/raw-wiktextract-data.jsonl.gz $S/kaikki.org-dictionary-English.jsonl.gz \
    $LOT/tables 60 list:$LOT/entries.tsv
```

Même lecture qu'à l'étape 2, avec la même consigne `tools/judge_prompt.md`, pour les lots de `$LOT/tables/batches/` (verdicts dans `$LOT/tables/verdicts/NNN.a.tsv` et `NNN.b.tsv`). Puis :

```sh
$P tools/judge_collect.py $LOT/tables 2
$P tools/lot.py same JMdict.gz $LOT && \
$P tools/judge_export.py JMdict.gz complements/juge.fre.tsv $LOT/judge $LOT/tables > $LOT/juge.2.tsv
cp $LOT/juge.2.tsv complements/juge.fre.tsv
git diff --stat complements/juge.fre.tsv
```

Le fichier `complements/juge.fre.tsv` passé à l'export est repris tel quel, avec ses empreintes ; seules les lignes du lot sont ajoutées. Le diff ne doit montrer que des ajouts, à de rares suppressions près (anciennes lignes d'une entrée du lot).

## Étape 4 : traduction du reste

```sh
$P tools/translate.py prepare JMdict.gz complements/wiktionnaire.fre.tsv \
    complements/juge.fre.tsv $LOT/model 60 list:$LOT/entries.tsv
```

Chaque fichier de `$LOT/model/batches/` est traduit par un sous-agent :

> Lis `tools/translate_prompt.md` et suis-le exactement. `BATCH` est `judge/lots/2027-02/model/batches/001.txt`. `TRANSLATIONS` est `judge/lots/2027-02/model/translations/001.tsv`. Ne lis aucun autre fichier.

```sh
$P tools/translate.py check $LOT/model
```

Une ligne `REFUSED translations` : supprimer ce fichier de traductions, le faire refaire par un nouveau sous-agent, relancer `check`.

Chaque fichier de `$LOT/model/check/batches/` est ensuite vérifié par un **autre** sous-agent, qui n'a rien traduit :

> Lis `tools/translate_check_prompt.md` et suis-le exactement. `BATCH` est `judge/lots/2027-02/model/check/batches/001.txt`. `VERDICTS` est `judge/lots/2027-02/model/check/verdicts/001.tsv`. Ne lis aucun autre fichier.

```sh
$P tools/lot.py same JMdict.gz $LOT && \
$P tools/translate.py export JMdict.gz complements/traduction.fre.tsv $LOT/model \
    > $LOT/traduction.tsv 2> $LOT/export.txt; echo "statut $?"; cat $LOT/export.txt
```

Un statut 1 et une ligne `REFUSED` : ce fichier de verdicts est mal formé ou accepte un témoin. Le supprimer, faire vérifier ce lot par un nouveau sous-agent, relancer l'export. Une ligne `no verdicts` : ce lot n'a pas été vérifié.

**Ne pas copier le fichier tout de suite** : appliquer d'abord les règles d'arrêt.

## Étape 5 : règles d'arrêt

Calculer le taux de rejet du vérificateur avec `$LOT/export.txt` : la somme des lignes `rejected, …` divisée par cette somme plus `accepted`. Il était de 1,8 % sur les mots courants et de 3,0 % sur la queue `nf`.

- **Taux de rejet au-dessus de 6 %** : arrêter. Ne pas copier `$LOT/traduction.tsv`. Les mots sont devenus trop rares pour être traduits sûrement, ou le traducteur ne convient pas. Rendre compte à la personne avec les chiffres.
- **Un fichier refusé deux fois de suite pour le même témoin** : arrêter et rendre compte.
- Sinon :

```sh
cp $LOT/traduction.tsv complements/traduction.fre.tsv
git diff --stat complements/
```

## Étape 6 : contrôles

```sh
$P -m pytest -q tests
uvx pre-commit run --all-files
rm -f combined.opf && make combined.opf PYTHON3=$P && make check PYTHON3=$P
```

`make check` doit finir par `0 entries that match no source entry`. Tout écart arrête le lot : ne rien corriger à la main, rendre compte.

```sh
$P tools/lot.py report JMdict.gz $LOT complements/wiktionnaire.fre.tsv \
    complements/juge.fre.tsv complements/traduction.fre.tsv | tee $LOT/rapport.txt
$P tools/measure_books.py JMdict.gz cache/bccwj/luw2.zip complements/wiktionnaire.fre.tsv \
    complements/juge.fre.tsv complements/traduction.fre.tsv cache/bccwj/anglais-seul.tsv \
    > $LOT/mesure-apres.txt
```

## Étape 7 : relecture par la personne

```sh
$P tools/sample_translations.py JMdict.gz complements/traduction.fre.tsv 20 \
    $LOT/entries.tsv > $LOT/relecture.csv
```

Remettre ce fichier à la personne (il s'ouvre dans un tableur) avec le compte rendu de l'étape 8, et attendre. Elle remplit la colonne « verdict ».

- **Aucune erreur** : le lot est accepté.
- **Une erreur ou plus** : le lot n'est pas intégré tel quel. Remettre les deux fichiers dans leur état d'avant (`git checkout complements/juge.fre.tsv complements/traduction.fre.tsv`) sauf décision contraire de la personne, et garder le dossier du lot : ses entrées ne seront pas reprises.

## Étape 8 : compte rendu et commit

Le compte rendu à la personne donne, en chiffres seulement :

- la date de JMdict, le nombre d'entrées du lot ;
- juge : entrées avec candidats, candidats, acceptés, témoins rejetés, fichiers refusés et refaits (étapes 2 et 3, sorties de `judge_collect.py`) ;
- traduction : sens à traduire, traduits, laissés `?`, acceptés, rejetés par motif, taux de rejet, témoins (`$LOT/export.txt`) ;
- le rapport du lot (`$LOT/rapport.txt`) : entrées servies par le juge, par la traduction, restées en anglais ;
- la couverture dans les livres avant et après (le pourcentage « French » sous `== books (PB + LB)` dans les deux mesures) ;
- le modèle qui a conduit le lot et celui des sous-agents ;
- tout ce qui s'est écarté de cette procédure.

Après l'accord de la personne :

1. ajouter une ligne au tableau « Lots réalisés » de la [feuille de route](feuille-de-route.md#lots-mensuels) ;
2. mettre à jour les lignes « Date » et « Contenu » des tableaux de `juge.fre.tsv` et `traduction.fre.tsv` dans [complements/README.md](../complements/README.md) (`wc -l` et `cut -f1 | sort -u | wc -l` donnent les nombres de lignes et d'entrées) ;
3. relancer `uvx pre-commit run --all-files`, puis commiter les deux fichiers de `complements/` et les deux documents, avec un sujet en anglais dans le style du dépôt, par exemple `Add French definitions for 1,000 more entries met in books.` ;
4. pousser, puis vérifier que le workflow `build` passe (`gh run list`).

## Reprendre un lot interrompu

Chaque étape laisse ses fichiers dans `$LOT` : reprendre à la première étape dont le résultat manque, sans refaire les précédentes (règle 5). `ls $LOT/*/batches $LOT/*/verdicts $LOT/model/translations` dit où en sont les lectures. Si `JMdict.gz` a changé depuis le début du lot (`tools/lot.py same` échoue), le lot ne peut plus être exporté : le dire à la personne.

## Contrôle de l'appariement, le 2 janvier 2027

La liste vient du rapprochement des mots du corpus et des entrées de JMdict, par `tools/measure_books.py`. Sur les 100 premières entrées de la liste, lues par un modèle avec le mot du corpus qui leur donne leur rang : 84 sont le bon mot, 3 sont le bon mot sous une autre lecture, et 13 sont surtout un autre emploi de la même forme (le potentiel d'un verbe courant compté pour un verbe homographe, un fragment d'une syllabe). Le classement de quelques cas est discutable. Pour ces 13, la fréquence est surestimée : l'entrée traitée sert moins que prévu. Aucune définition fausse ne peut en sortir, puisque juges et traducteurs ne lisent que les sens anglais de l'entrée.
