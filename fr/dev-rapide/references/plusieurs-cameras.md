# Trouver les défauts : une seule scène, six caméras

À lire quand on corrige une animation, un contact entre deux corps, une cinématique ou un geste. C'est un outil de contrôle : il ne part jamais dans le jeu livré ni dans la vidéo montrée.

## L'idée
La scène se joue **une fois**. Six caméras la filment en même temps, côte à côte dans la même image. Le temps, le hasard et la physique sont donc les mêmes dans toutes les vues : un défaut repéré dans l'une se vérifie dans les autres à la même seconde. Refilmer la scène pour chaque angle coûte six fois plus, et une scène qui a du hasard n'est jamais deux fois la même.

| Vue | Ce qu'elle montre le mieux |
|---|---|
| Ses yeux | ce que le joueur verra vraiment : c'est elle qui dit si un défaut est grave |
| Par-derrière | la caméra qui traverse un mur, une table, un corps |
| De face | visage, regard, mains, symétrie |
| De profil | corps qui se traversent, vêtement qui se soulève ou se fend, dos raide |
| Du dessus | corps qui tournent sur place, trajets en rond, distances entre les gens |
| Les pieds | pieds qui glissent, flottent ou s'enfoncent |

## Faire
1. `scripts/godot/six_vues.gd` : le copier dans le projet, `add_child`, puis `pose(camera)`. Mettre les personnages dans le groupe « vues », ou donner `cible`.
2. Lancer avec l'enregistrement de Godot : `--fixed-fps 30 --write-movie sortie.avi --resolution 1920x1080`. Six vues de 640 x 540 suffisent.
3. Faire une planche, une image toutes les 2 à 4 s, et la regarder en entier.
4. Sur chaque moment suspect, extraire 3 images par seconde de la vue qui le montre le mieux.
5. Noter seconde, vue, défaut, cause supposée. Corriger **tous** les défauts de la scène, puis refilmer une fois.

## Pièges
- **Un défaut invisible depuis les yeux du joueur n'est pas urgent.** Le classer, ne pas tout arrêter pour lui. Il compte si le jeu montre un jour ce côté-là.
- Ce qui est réglé sur la caméra du joueur (détail des visages, niveau de détail au loin, objets cachés) reste réglé sur elle : un visage grossier « de profil » n'est pas forcément un défaut.
- Ce qui n'existe que pour le joueur (bras sans corps) paraît coupé dans les autres vues. Le repère bleu montre où il se tient.
- Une caméra dans un mur ne montre rien : le script s'arrête 12 cm avant l'obstacle.
- Les images par seconde mesurées pendant ce contrôle ne valent rien : on dessine six fois la scène.
- Le programme peut rester ouvert après la fin. Le fermer dès que la ligne de fin est écrite, sinon il garde une place dans la file.

## Ce qu'on a vu avec (un jeu Godot, 25/12/2026)
Scène de lutte de 33 s, déjà regardée plusieurs fois depuis les yeux du joueur : dès le premier passage, la vue de profil a montré un manteau collé à chaque cuisse et fendu dans le dos. Rendu des six vues en 3 minutes environ, image 1920 x 1080, 30 images par seconde, RTX 3070 Ti. Le temps gagné par rapport à six rendus séparés n'a **pas été mesuré**.
