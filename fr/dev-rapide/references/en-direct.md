# Un seul dossier, et le jeu qui change pendant qu'on y joue

À lire quand plusieurs agents ou machines travaillent sur le même projet, quand on perd du temps à chercher la bonne version, ou quand quelqu'un essaie le programme pendant qu'on le corrige.

## Un seul dossier
**Signe** : on compare des empreintes pour savoir quelle copie est la bonne, ou un agent repart d'une ancienne version. Cas réel : 45 copies et 40 Go pour une seule version d'un jeu.

1. **Une seule source**, sur la machine toujours allumée, suivie par git. Tout le reste la lit.
2. **Une copie d'essai naît pour une question et meurt avec la réponse.** Son changement est versé le jour même sous forme de petit script de pose ou de commit, puis la copie est supprimée. Jamais deux copies pour le même sujet.
3. **Un fichier, un seul agent à la fois.** Noter qui tient quoi dans un tableau commun.
4. **Avant de supprimer une copie** : lister ce qui n'existe que chez elle, archiver ses textes et scripts, vérifier l'archive, puis supprimer.
5. Deux branches seulement : « en direct » pour essayer, « stable » pour livrer. La stable n'avance qu'après la série complète.

## Changer pendant que ça tourne
Le joueur garde le programme ouvert, dit ce qui ne va pas, le fichier change dans la source, le programme le recharge.

| Ce qui change | Sans fermer ? |
|---|---|
| Réglage lu dans un fichier, couleur, lumière | oui, si le programme relit le fichier |
| Shader Godot | **vu** : donner le nouveau texte à `shader.code` |
| Script GDScript | **vu** : `script.source_code = texte ; script.reload(true)` |
| Décor construit au chargement | recharger le morceau concerné |
| Nouvelle classe, moteur, extension compilée | relancer |

**Essayé** (Godot 4.7.2, mini-projet sans image, 25/12/2026, `scripts/godot/essai_en_direct.gd`) : 40 objets en mouvement, script changé en 0,4 ms ; fonction et constante nouvelles actives, variables et variables `static` gardées ; un script fautif est refusé, on remet l'ancien texte et rien n'est perdu.

**Essayé dans un vrai jeu** (ville entière, portable 6 cœurs, sans image, 25/12/2026) : corps, joueur, sang, scène et chaussée changés en 17 à 291 ms chacun ; un script fautif refusé, jeu toujours vivant. De l'autre machine au jeu ouvert, vérification de syntaxe comprise : 13 s. Une phrase écrite dans le jeu arrive à l'agent en 2 s.

**Limites vues** : une variable **ajoutée** vaut `null` sur les objets déjà nés, malgré sa valeur de départ : la remplir après le rechargement. Un changement lourd arrête l'image jusqu'à 0,3 s. **Pas encore essayé** : un programme exporté, les textures et les sons.

## Le joueur parle à l'agent depuis le jeu
Une touche met en pause et ouvre une boîte. Il écrit une phrase, Entrée l'envoie. Le même endroit dit « en cours », « changé », « refusé », avec l'heure.
1. **La phrase part avec sa preuve** : photo de la vue (prise avant d'ouvrir la boîte), position, direction, objet visé et son script, images par seconde. « Ce mur est moche » suffit alors.
2. **L'agent attend**, il ne regarde pas toutes les minutes : `attends-demande.sh <dernier numéro>` rend la main à la demande suivante.
3. **Il répond tout de suite « en cours »**, puis change, essaie court, envoie, enregistre dans git.
4. **Ce que la boîte autorise** : changer le programme en cours d'essai. Jamais supprimer, publier, acheter ou livrer.

Scripts dans `scripts/en-direct/` : `envoie.sh`, `dit.sh`, `attends-demande.sh` côté source ; `recoit.sh`, `lance.sh` côté joueur. Le dossier commun se donne par `EN_DIRECT`. Une seule liaison ssh, aucun port à ouvrir. **Essayer le lanceur avec une espace dans son chemin** : la nôtre cassait là, et nulle part ailleurs.

## Une carte d'essai pour la bêta
Avant de faire essayer le vrai niveau, un lieu rangé où chaque fonction a sa place.
- Une allée droite, un poste numéroté par fonction, tous ouverts du même côté, le même panneau partout.
- La liste des essais est **dans la boîte** : un clic mène au poste avec le matériel en poche, puis « Bon » ou « À revoir » part à l'agent.
- Mesurer l'encombrement de chaque morceau avant de poser le plan, puis photographier **chaque arrivée** : le joueur se retrouvait face à un mur à deux postes sur onze, ce qu'aucun essai sans image ne dit.
- Un bouton remet tout en place. Garder l'ancienne carte si des essais automatiques connaissent ses positions.

## Règles de sécurité
- L'essai court du sujet passe **avant** l'envoi, sur la copie jetable.
- Sauvegarde automatique avant chaque changement, une touche pour revenir au précédent.
- Un seul changement à la fois, annoncé à l'écran par son nom.
- Un fichier s'écrit à côté puis se renomme : le programme ne lit jamais un fichier à moitié écrit.
- La fluidité se mesure sur la machine du joueur, pas sur celle qui sert les fichiers.
