---
name: dev-rapide
description: Raccourcit la boucle « je modifie, j'essaie, je recommence » d'un projet, sans rien contrôler de moins. À charger quand les essais ou le démarrage sont trop longs, quand on rejoue des essais pour rien, quand des agents attendent ou se gênent, avant de lancer une longue série d'essais ou un long calcul, quand il faut prouver un gain avant / après, ou quand on entend « c'est trop long », « accélère le développement », « optimise les tests ». Vaut pour tout langage. Contient des scripts prêts à l'emploi (où part le temps, essai déjà bon, file d'attente, essais en parallèle, comparaison avant / après, contrôle des outils). Sur un projet Godot, charger aussi pour une ouverture lente, une image saccadée, une foule ou une physique trop lourde, des essais sans image. Contient aussi la méthode « marquer au lieu d'explorer » (passages, chutes, prises, abris lus dans les données). Contient une fiche pour modéliser bâtiments, objets, armes et véhicules du grossier vers le détail. Pas pour chercher la cause d'une panne.
---

# Développer plus vite, sans rien contrôler de moins

La boucle, dans cet ordre :
1. **Mesurer** où part le temps. Pas de correction avant.
2. **Choisir** un seul cas ci-dessous : celui du plus gros poste.
3. **Changer une seule chose**, dans une copie ou une branche.
4. **Prouver** : plus rapide que l'écart entre passages, et même résultat.
5. **Garder ou annuler.** Pas de gain prouvé : on annule et on le dit.
6. **Mesurer encore**, ou s'arrêter (voir « Quand s'arrêter »).

**Coder d'abord, renforcer ensuite.** Avant de lancer une boucle d'essais, d'apprentissage ou d'agents, écrire en règle ce qu'on sait déjà. La boucle ne corrige que le reste, avec une limite de tours fixée avant. Trois tours sans progrès : la règle est fausse, la revoir au lieu de continuer (cas 7).

## Ce qu'on ne sacrifie jamais
- Aucun essai supprimé, vidé ou rendu plus tolérant pour gagner du temps. Compter les contrôles avant et après : même nombre.
- Celui qui corrige ne modifie pas l'essai qui le juge. Si l'essai est faux, le dire et le corriger à part.
- Un essai n'est bon que s'il a tourné : code 0, **et** sa ligne de fin (« FINI ») présente, **et** aucune erreur affichée.
- Après avoir accéléré un essai, **remettre une faute exprès** : il doit la voir. Puis retirer la faute.
- Un essai compte en étapes, pas en secondes. « Tant que moins de 15 s » contrôle moins sur une machine chargée, et dit quand même « bon ». La limite de temps est un secours : l'atteindre est un échec.
- La **série complète** passe une fois avant chaque livraison, sans rien sauter.

## 1. Mesurer où part le temps
Les scripts sont dans `${CLAUDE_SKILL_DIR}/scripts/` (si ce nom s'affiche tel quel : le dossier `scripts/` à côté de ce fichier). Exemple :
```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/ou-passe-le-temps.py" DOSSIER_DE_TRANSCRIPTIONS --depuis 24 --essais "nom-du-lanceur"
```
- Les transcriptions de Claude Code sont des `.jsonl`, d'habitude sous `~/.claude/projects/`. Prendre le dossier du projet, pas tout.
- Sans transcription : lancer chaque commande par `ou-passe-le-temps.py --note temps.tsv -- COMMANDE`, puis lire `temps.tsv` avec le même script. Il signale « dort ou attend » : au moins 5 s, dont moins d'un quart à calculer. Chercher alors le sommeil caché, le délai fixe, le réseau ou le verrou. Sur Godot sans fenêtre : [sommeil caché](references/godot-essais.md).
- Ce signal n'est pas une preuve : le calcul d'un programme détaché, d'un serveur, d'un conteneur ou d'une autre machine n'est pas vu, et une machine surchargée trompe. S'il y a une file, mettre `--note` **après** elle : `file-places.py -- python3 …/ou-passe-le-temps.py --note temps.tsv -- COMMANDE`.
- Le classement se fait par mots-clés. Regarder la liste des plus longues commandes, puis corriger avec `--essais` et `--regle "nom=expression"`.
- Les « pistes » affichées portent les numéros des cas ci-dessous.
- Pour **une** commande lente : `time COMMANDE`. Si « user + sys » est très en dessous de « real », elle dort ou attend : chercher quoi avant d'optimiser un calcul.

Repère : sur 55 agents d'un projet de jeu, environ 75 % du temps partait à attendre un essai, la file ou un calcul, et 18 % à réfléchir et écrire (mesuré chez nous le 24/12/2026 sur leurs transcriptions ; matériel non relevé ; classement par mots-clés, donc approximatif). Ce n'est pas une règle : mesurer le sien.

## 2. Choisir selon la mesure

### Cas 1. Le démarrage est trop long
- **Signe** : l'essai utile est court, l'ouverture ou la fabrication est longue.
- **Faire** : chronométrer le démarrage étape par étape et ne traiter que la plus longue. Préparer une fois ce qui ne change pas, le garder sur disque avec l'empreinte de sa source. Garder les caches de fabrication. Faire servir un démarrage à plusieurs essais.
- **Jeu** : une ouverture du niveau joue six essais, avec remise à zéro entre deux.
- **Application** : une base de test préparée une fois, puis copiée ou annulée par transaction à chaque essai.
- **Piège** : un essai salit le suivant. Preuve à faire : jouer le même essai au début et à la fin de la série, puis seul ; les trois résultats sont identiques. Au moindre doute, l'essai lancé seul fait foi. Un programme gardé ouvert est remplacé dès que le code change, à la première erreur, ou s'il ralentit.

### Cas 2. Des essais sont rejoués pour rien
- **Signe** : même commande relancée, aucun fichier utile changé.
- **Faire** : passer l'essai par `deja-bon.py`. Il ne rejoue que si un fichier suivi, la commande ou le programme a changé.
- **Jeu** : on a changé un son ; l'essai de collision ne repasse pas.
- **Application** : on a changé une page d'aide ; l'essai du paiement ne repasse pas.
- **Piège** : une dépendance oubliée donne un faux « déjà bon ». Sans `--dep`, tout le dépôt git est suivi : c'est le choix sûr, mais le moindre fichier changé fait rejouer. Les deux exemples ci-dessus demandent `--dep`. Avec lui, changer exprès un fichier dont l'essai dépend : il doit repasser. Une commande qui contient un dossier neuf à chaque lancement n'est jamais « déjà bon », sans que rien ne le crie : poser cette variable **avant** `deja-bon.py`, pas après `--`. Jamais pour une mesure de vitesse ni pour un essai qui réussit une fois sur deux.

### Cas 3. On charge tout pour tester une chose
- **Signe** : la plupart de ce qui est chargé n'est pas regardé par l'essai.
- **Faire** : trois niveaux. D'abord ce qui se vérifie sans ouvrir le programme (données, syntaxe, types). Ensuite la chose seule, dans un décor vide, sans affichage si une mesure suffit. L'ensemble à la fin.
- **Jeu** : un geste s'essaie sur un sol vide, une rue dans son morceau de ville.
- **Application** : une règle de calcul s'essaie sans serveur ni navigateur ; un écran, avec de fausses données.
- **Piège** : bon tout seul, faux dans l'ensemble (mur proche, autres corps, vraies données). Un passage dans le vrai lieu reste obligatoire avant de livrer.
- **Vu chez nous** : une sauvegarde bonne aux 51 contrôles de son décor d'essai ne démarrait jamais dans la vraie ville, car elle cherchait le joueur avant qu'il soit posé. Garder **un** essai qui suit tout le parcours par le vrai menu : ouvrir, agir, enregistrer, quitter, reprendre.
- **Réunir tôt** : une commande refait une copie jetable avec toutes les pièces, dans l'ordre de pose. Les pièces bonnes seules se gênent ; mieux vaut le voir avant de toucher au projet.

### Cas 4. Un seul essai à la fois
- **Signe** : la file est longue alors que des cœurs et de la mémoire sont libres.
- **Faire** : `plusieurs.py` pour une liste d'essais, `file-places.py` quand plusieurs agents partagent la machine. Donner à chaque essai son dossier, son port, sa base. Les plus longs partent d'abord. Une série ne finit jamais avant son essai le plus long : c'est lui qu'il faut couper en parts. Ensemble, dans cet ordre : `plusieurs.py`, puis `deja-bon.py`, puis `file-places.py`, puis l'essai. Un essai déjà bon ne prend alors pas de place.
- **Jeu** : un dossier de sauvegardes par jeu lancé (`ESSAI_DOSSIER`).
- **Application** : un port et une base par essai, choisis avec `ESSAI_PLACE`.
- **Piège** : deux essais qui écrivent au même endroit se faussent. Un essai qui rate seulement en parallèle a une cause : la chercher, ne pas le relancer jusqu'au « bon ». Une mesure de vitesse passe toujours seule (`--seul`). La limite de temps se met dans la file (`--duree`), jamais autour : l'attente mangerait le temps de l'essai.

### Cas 5. On attend sans rien faire
- **Signe** : des `sleep`, ou un agent arrêté devant un essai.
- **Faire** : lancer en arrière-plan et préparer la suite : écrire l'essai suivant, relire, vérifier ce qui se vérifie sans lancer. Regrouper plusieurs questions dans un même lancement. Attendre une fin réelle (fin de tâche, numéro de processus), pas une durée au hasard. Un long calcul se coupe en parts indépendantes et reprend où il s'est arrêté.
- **Jeu** : pendant qu'un niveau se fabrique, écrire l'essai qui le contrôlera.
- **Application** : pendant la fabrication, relire la différence de code et préparer le compte rendu.
- **Piège** : modifier pendant l'essai un fichier qu'il lit ; son résultat ne prouve plus rien. Travailler sur autre chose ou dans une copie. Toujours revenir lire le code rendu et la ligne de fin. Un script qui attend avec `pgrep -f` peut se trouver lui-même.

### Cas 6. La série complète après chaque retouche
- **Signe** : une ligne changée, tout est rejoué.
- **Faire** : l'essai le plus court qui montre la faute, puis les voisins touchés, puis la série complète **une seule fois**, juste avant de livrer. Pendant la mise au point, `plusieurs.py --stop` s'arrête à la première faute.
- **Jeu** : une marche d'escalier changée : cet escalier, puis le trajet entier, puis la série.
- **Application** : un calcul de taxe changé : son essai, puis panier et facture, puis la série.
- **Piège** : oublier un voisin. Le chercher par qui utilise le fichier changé, pas de mémoire. `--stop` ne sert jamais pour la série de livraison.

### Cas 7. On explore pour découvrir ce que les données disent déjà
- **Signe** : un long calcul essaie des milliers de cas (passages, chutes, prises, combinaisons) alors que la forme ou la règle est connue.
- **Faire** : lire les données une fois en grille, poser une **marque** par règle, ne simuler qu'un échantillon pour vérifier. Marquer, ne pas effacer : les comportements choisissent ensuite parmi les marques.
- **Jeu** : où marcher, tomber, s'accrocher, s'abriter. Tous les toits d'un quartier : 143 s, au lieu d'environ 2 h 14 (extrapolé).
- **Application** : les droits de chacun lus dans la table des rôles, puis quelques comptes essayés, au lieu de rejouer chaque parcours.
- **Piège** : une règle fausse se trompe partout à la fois. Comparer à une partie déjà explorée, remettre des fautes, faire passer un vrai corps. Méthode, preuves et idée pour les mouvements : [marquer.md](references/marquer.md).

## 3. Prouver le gain
```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/avant-apres.py" --avant "COMMANDE" --apres "COMMANDE" --sortie-identique --lancements 200 --minutes 30
```
- Trois passages au moins de chaque côté pour un premier avis, cinq pour conclure, alternés, même machine, rien d'autre à côté. S'il y a une file, elle se met **autour** de `avant-apres.py`, jamais dans `--avant` ou `--apres` : l'attente serait comptée. Trois « avant » puis trois « après » mesurent aussi l'humeur de la machine. Google Benchmark documente 40 % d'écart en moins en moyenne quand les passages sont mélangés au hasard (`docs/random_interleaving.md`) ; notre script alterne, son effet n'est pas mesuré.
- Un gain plus petit que l'écart entre passages est du bruit. Un résultat différent : gain refusé, même énorme.
- `--sortie-identique` compare tout le texte : une durée, une date ou un chemin affichés suffisent à le faire échouer. Filtrer avec `| grep` pour ne garder que les lignes de contrôle.
- Une fluidité ou un temps de réponse se juge sur la médiane, les 1 % les plus lents et le pire cas. Une moyenne cache les à-coups.
- Les nombres de `--lancements` et `--minutes` sont les vôtres : lancements encore prévus, minutes passées à optimiser.

Accélérer le programme lui-même suit la même boucle : le profileur du langage désigne la fonction, on ne corrige que la plus chère, on remesure sans profileur. Pour voir un ralentissement venir : un petit parcours fixe, même machine, résultat daté et comparé au précédent.

## 4. Quand s'arrêter
- Le poste visé ne domine plus. Un poste qui prend 10 % du temps ne rendra jamais plus de 10 %.
- Le temps qui reste à gagner (gain × lancements prévus) est plus petit que le temps à y passer.
- Deux tentatives sur le même poste sans gain prouvé : le dire et passer à autre chose.
- Aucun poste ne domine : revenir au vrai travail. Fixer la durée de l'optimisation **avant** de commencer.

## 5. Compte rendu, même décevant
| Quoi | Avant (médiane, écart) | Après (médiane, écart) | Passages | Même résultat ? | Gardé ? |
|---|---|---|---|---|---|

Ajouter : machine et date ; nombre de contrôles avant et après ; faute remise exprès, vue ou non ; ce qui a été annulé et pourquoi ; ce qui n'a pas été essayé. Chaque chiffre dit s'il est **mesuré**, **documenté** (source) ou **rapporté** (source). Un gain nul s'écrit « aucun gain ».

## Les six scripts
Python 3.8 ou plus, sans dépendance, essayés sous Linux seulement. `--help` donne toutes les options. La commande vient après `--`.

| Script | Usage | À savoir |
|---|---|---|
| `ou-passe-le-temps.py` | `SOURCES... [--depuis HEURES] [--essais EXPR] [--regle "nom=EXPR"] [--longues N]` ou `--note F.tsv -- CMD` | Lecture seule, sauf `--note` qui lance la commande et rend son code. « Dort ou attend » : avec `--note` seulement, pas sous Windows. La sortie montre des commandes : la relire avant de la partager. |
| `deja-bon.py` | `NOM [--dep CHEMIN]... [--exclut MOTIF] [--env NOM] [--attendu FINI] [--interdit ERREUR] [--perime HEURES] [--exact] [--tout] -- CMD` | `--tout` (ou `TOUT=1`) rejoue tout : pour la livraison. Textes cherchés à la lettre près, majuscules comprises. Ne voit ni base, ni réseau, ni heure. Au-delà de 20 Mo, taille et date seulement, sauf `--exact`. |
| `file-places.py` | `[--groupe NOM] [--places N] [--libre MO] [--ecart S] [--ressource NOM] [--seul] [--patience S] [--duree S] [--dossier D] -- CMD` ou `--etat` | Code 75 : jamais partie. Code 124 : arrêtée. Pas de Windows sans WSL. |
| `plusieurs.py` | `[-j N] [--libre MO] [--duree S] [--attendu FINI] [--interdit ERREUR] [--stop] [--nettoie] [--journaux D] LISTE.txt` ou `-- "cmd 1" "cmd 2"` | Liste : `nom :: commande` par ligne. Donne `ESSAI_PLACE` et `ESSAI_DOSSIER` à chacun. Code 0 si toutes ont réussi. |
| `avant-apres.py` | `--avant CMD --apres CMD [--passages N] [--chauffe N] [--prepare CMD] [--sortie-identique] [--produit-avant C --produit-apres C] [--lancements N --minutes M] [--journal F]` ou `--durees-avant F --durees-apres F` | Code 0 : plus rapide. 1 : pas prouvé. 3 : résultat différent ou pas comparable. 4 : une commande a échoué. |
| `verifie.py` | sans option, ou un nom d'outil | Contrôle les cinq autres, pas `scripts/godot/` ni l'atelier. À lancer sur une nouvelle machine ou après avoir touché un script. |

À part, `atelier-objet.py` montre un objet en cubes sous quatre angles, sans ouvrir de moteur. C'est le seul qui demande NumPy et Pillow ; il exécute le fichier `.py` qu'on lui donne. Voir la fiche « modeliser ».

## Fiches à lire seulement si besoin
- Projet **Godot** (un fichier `project.godot`) : lire la fiche du problème, pas les quatre. [Ouverture](references/godot-ouverture.md), [graphismes](references/godot-graphismes.md), [foule et physique](references/godot-foule-physique.md), [essais](references/godot-essais.md).
- **Calculer** des passages, des prises, des abris, ou préparer des mouvements : [marquer.md](references/marquer.md).
- **Régler un geste** qui rate selon l'endroit (grimpe, prise, abri) : [petit-morceau.md](references/petit-morceau.md).
- **Trop de copies, ou quelqu'un essaie pendant qu'on corrige** : [en-direct.md](references/en-direct.md). Un seul dossier, copies jetables, fichiers rechargés sans fermer le programme.
- **Trouver les défauts** d'une animation, d'un contact ou d'une cinématique : [plusieurs-cameras.md](references/plusieurs-cameras.md). La scène se joue une fois, six caméras la filment côte à côte.
- **Fabriquer** un bâtiment, un objet, une arme ou un véhicule : [modeliser.md](references/modeliser.md).

## Gains réels, sur un jeu Godot qui charge une ville
Médianes, mêmes résultats d'essai des deux côtés. Mesurés par l'auteur de chaque partie, avant de tout réunir ; la dernière ligne, sur la version réunie. Le gain réel sera relevé à la fin du développement. Un autre projet gagnera plus ou moins : mesurer, ne pas promettre ces chiffres.

| Quoi | Avant | Après | Passages | Matériel, date |
|---|---|---|---|---|
| Ouvrir une ville entière, sans image : données calculées gardées sur disque | 13,2 s | 3,2 s | 3 | portable 6 cœurs, 24/12/2026 |
| Ouvrir seulement le morceau utile, sans ce qui ne sert qu'à l'œil | 14,3 s | 0,96 s | 3 | portable 6 cœurs, 24/12/2026 |
| Le plus court essai du joueur : décor vide au lieu de la ville | 16,4 s | 3,3 s | 3 | portable 6 cœurs, 24/12/2026 |
| Trois essais : une seule ouverture au lieu de trois, départ allégé | 62,7 s | 11,1 s | 3 | fixe 4 cœurs, 24/12/2026 |
| Un essai de porte, décor vide au lieu du village : **aucun gain** | 13,9 s | 14,0 s | 3 | portable 6 cœurs, 24/12/2026 |
| 13 essais courants du jeu, somme de leurs durées, départ allégé | 298 s | 173 s | 1 | portable 6 cœurs, 24/12/2026 |
