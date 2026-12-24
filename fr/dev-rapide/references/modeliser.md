# Modéliser du grossier vers le détail

Pour bâtiments, objets, armes et véhicules. Règle : **on corrige la forme tant qu'elle ne coûte presque rien, on ne détaille que ce qui a été regardé et gardé.**

## Trois étapes, une porte entre chaque

| Étape | On fait | On contrôle avant de passer |
|---|---|---|
| 1. Masses | Formes simples, taille réelle en centimètres, silhouette | Une image de près, une de loin, **à sa vraie place**, à côté d'un corps à l'échelle |
| 2. Volumes | Ouvertures, parties qui bougent, prises de main, passages | L'usage : on passe, on ouvre, on tient, rien ne se traverse |
| 3. Détails | Moulures, vis, gravures, usure, matières | L'aspect, d'abord là où on regarde de tout près |

- Voir l'objet sans ouvrir le jeu : `python3 "${CLAUDE_SKILL_DIR}/scripts/atelier-objet.py" OBJET.py --etape 1 --agent NOM` (quatre angles sur une image ; demande NumPy et Pillow ; exemple : `atelier-exemple.py`, à côté).
- Image mauvaise : on reste à l'étape. Un défaut de taille ou de plan ne passe jamais à la suivante.
- Un défaut de forme trouvé à l'étape 3 : revenir à l'étape 1 ou 2, ne pas le cacher sous du détail.
- Garder le fichier de chaque étape : on y revient sans tout refaire.
- En voxels, réglage de départ pour un bâtiment : cubes de 32 cm, puis 16, puis 8 et moins. C'est un choix, pas une mesure. Trop gros pour une arme ou un petit objet : partir de la plus petite partie qui compte dans la silhouette.

## Selon ce qu'on fabrique
- **Bâtiment** : masses dans la rue, avec les voisins. Volumes : portes, escaliers, balcons, toit ; y faire marcher un corps avant toute moulure.
- **Objet** : le poser tout de suite sur son étagère ou sa table. Volumes : ce qui s'ouvre, se prend, se casse.
- **Arme** : la mettre dans la main et devant la caméra dès les masses. Volumes : poignée, détente, chargeur, culasse, placés comme des pièces séparées pour que l'animation puisse commencer.
- **Véhicule** : à côté d'une porte et d'un personnage. Volumes : roues, portières, sièges, place des jambes.

## Pour une série
1. Planche des masses de **toute** la série sur une seule image.
2. Jeter et corriger sur la planche.
3. Détailler seulement ce qui reste.

La version grossière peut servir pour le lointain si sa silhouette est la même que la version finie. Le vérifier sur une image, à la distance où l'on change de version.

## Pièges
- Juger les masses seules sur fond vide : la taille paraît toujours bonne. Les juger en place.
- Détailler « juste un peu » dès l'étape 1 : on n'ose plus jeter.
- Des masses trop vagues pour un objet isolé : si la silhouette ne se reconnaît pas, l'étape n'est pas finie.

## D'où vient la pratique
Le métier l'appelle *blockout* ou *greybox*. Pages lues le 24/12/2026 :
- Documentation d'Unreal Engine, Epic Games : monter d'abord l'espace en formes simples, placer un repère à la taille du joueur, essayer échelle et passages avant de continuer ; on change vite, sans refaire l'habillage. Porte sur les niveaux. <https://dev.epicgames.com/documentation/en-us/unreal-engine/designer-01-project-setup-and-level-blockout-in-unreal-engine>
- Matt Mattice, 80 Level : pour armes et objets, l'ébauche sert à vérifier les proportions et à voir tôt l'objet dans le jeu ; elle peut aller plus loin que des formes de base, presque jusqu'au modèle léger. Avis d'un artiste, pas une mesure. <https://80.lv/articles/building-weapons-and-props-for-games>

Aucune de ces deux pages ne donne de gain chiffré. Les trois étapes, la planche de série et les règles par famille sont notre façon de l'appliquer.

## Notre essai à l'aveugle : un bon signe, pas une preuve
24/12/2026, six objets différents en cubes, tirés au sort entre deux façons de faire. Le directeur artistique, seul juge, a noté les images sans savoir laquelle venait de quelle façon. Chiffres mesurés chez nous, relevés une seule fois.

| | Du grossier vers le détail | D'un coup |
|---|---|---|
| Notes | groupe électrogène 10, projecteur 10, bétonnière 4 | brancard 7, dévidoir 5, brouette 4 |
| Moyenne, recalculée | **8,0** | **5,3** |
| Tokens écrits, par objet (relevé une fois) | 20 700 | 15 400 |
| Corrections après image, par objet (relevé une fois) | 3,7 | 1,7 |

- Meilleures notes, pour environ un tiers de tokens en plus. **Ce n'est pas une économie** : c'est un échange entre qualité et coût. Le temps par objet n'a pas été relevé.
- Trois objets de chaque côté, et pas les mêmes : un objet facile suffit à fausser la moyenne. Calculé : en répartissant ces six notes au hasard en deux groupes de trois, le premier fait 8,0 ou plus 4 fois sur 20.
- La méthode ne garantit rien : la bétonnière, faite ainsi, a eu 4.
- Ensuite, les trois objets les moins bien notés ont été refaits du grossier vers le détail avec les remarques du directeur artistique. Il les a trouvés mieux, sans redonner de note. Ce n'était plus à l'aveugle : cela ne compte pas comme un second essai.

Règle gardée pour l'instant, à revérifier sur une autre série. Pour trancher : les **mêmes** objets faits des deux façons.

## Ce qui fait qu'un objet plaît
Remarques d'un seul directeur artistique sur ces six objets. C'est un goût, pas une loi : noter ceux du vôtre au même endroit.
- **Reconnu d'un coup d'œil**, avant tout détail.
- **Peu de couleurs** : trois ou quatre, une par grande partie, un seul accent. Reproche fait à la bétonnière : trop de couleurs, détails trop fins.
- **De vraies pièces qui servent** : poignée, fermoir, axe. Reproche fait au dévidoir : de grandes surfaces nues, sans usage visible.
- **Des détails présents, sans excès.**
- **Une saleté qui raconte quelque chose** et se lit tout de suite. Reproche fait à la brouette : on ne savait pas si c'était du béton séché ou une couleur oubliée.

## Dans le même esprit : six idées, AUCUNE n'est mesurée
1. **Boîte à pièces** : roues, poignées, tubes, serrures faits une fois, bien, puis repris avec d'autres cotes et couleurs. Constaté dans les fichiers de l'essai : cinq objets sur six ont des roues, et chacun a refait les siennes. Le temps gagné n'est pas mesuré.
2. **Plusieurs brouillons, un seul fini** : trois ou quatre silhouettes sur une planche, l'agent choisit d'après les goûts notés, elle seule reçoit les détails. Pour ce qui compte : arme, véhicule, lieu fort.
3. **Mouvements** : les poses clés d'abord (appuis, mains, regard), puis le passage de l'une à l'autre, puis doigts, poids et souffle.
4. **Missions** : jouables en volumes gris d'abord. Décor, voix et cinématique quand le parcours est bon.
5. **Corriger la règle, pas le cas** : un défaut vu sur un bâtiment fabriqué par un programme se corrige dans le programme, puis partout.
6. **Un calcul avant l'œil** : cotes, pièces qui flottent, nombre de faces, passage aux portes. On ne regarde que ce qu'un calcul ne voit pas.
