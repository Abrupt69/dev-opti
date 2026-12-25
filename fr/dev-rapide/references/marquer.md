# Marquer au lieu d'explorer

Quand un calcul long **découvre** par essais ce que les données disent déjà : où un personnage peut marcher, d'où il tombe, où il s'accroche, où il se cache. On lit les données une fois, on pose une marque par règle, et la simulation ne sert plus qu'à vérifier un échantillon.

## Quand ça marche
- La forme du monde est connue du programme (grille, cubes, plan, base de données), pas seulement visible en le jouant.
- La question s'écrit en règle courte : « dessus solide, 1,75 m de vide au-dessus, marche de 45 cm au plus ».
- La réponse sert plusieurs fois, ou change peu.

**Ne pas marquer** ce qui dépend du mouvement lui-même (élan, équilibre, foule) : là, il faut simuler.

## Faire
1. **Une seule lecture** des données, écrite en grille simple : hauteur du dessus, dessous du plafond, mur ou non. C'est l'étape la plus longue ; ne pas la refaire pour chaque question.
2. **Un seul programme** passe sur la grille et écrit toutes les marques. Même format que l'ancien calcul, pour comparer et pour que le reste du projet ne change pas.
3. **Couper en carreaux** : un fichier par carreau. On ne charge que l'utile, et un mur cassé ne fait remarquer que les cases autour.
4. **Marquer sans effacer.** Une chute dangereuse reste marquée « chute » : la prudence l'évite, la panique la prend. Le comportement choisit parmi les marques, il ne les refait pas.
5. **Marquer aussi les impasses** : une arrivée d'où l'on ne ressort pas porte un signe à part.

| Marque | La règle, en gros |
|---|---|
| passage | dessus solide, corps qui tient, marche franchissable vers la case voisine |
| chute | bord sans voisin praticable ; hauteur et point d'arrivée ; avec ou sans issue |
| prise | arête à portée de mains, place libre dessus, largeur, solide ou non |
| abri | obstacle à bonne hauteur, sens d'où il protège, arrête les balles ou cache seulement |
| cachette | hors des regards depuis les passages, avec ou sans seconde sortie |

Hors du jeu : une base dit déjà quels clients n'ont pas de facture ; une requête répond pour tous, au lieu de rejouer chaque parcours. Les droits d'accès se marquent depuis la table des rôles, puis on essaie quelques comptes.

## Prouver
- **Comparer** à une partie déjà explorée : cases retrouvées, cases en trop, liens coupés. Les écarts se regardent un par un, ils montrent les règles fausses.
- **Remettre des fautes exprès** : une marche trop haute acceptée, un corps à travers une cheminée. Le contrôle doit les voir.
- **Faire marcher un vrai corps** sur un échantillon au hasard, surtout aux bords, aux pentes et aux portes. Sans cela, écrire « pas prouvé ».
- Recalculer les marques quand les données changent, et contrôler qu'une marque ne survit pas à sa source.

## Mesuré, 24/12/2026, processeur de bureau à 4 cœurs
Toits et balcons d'un quartier entier (8,2 millions de cases).

| | Explorer | Marquer |
|---|---|---|
| Temps | environ 2 h 14, **extrapolé** depuis 4 tours mesurés | **143 s**, 1 passage retenu, chutes comprises en plus |
| Écart, sur la partie déjà explorée | référence | 140 cases manquent sur 1 279 750 ; 0,02 % des liens coupés à tort |
| En plus | | 129 443 cases que l'exploration n'avait pas vues |

Trois règles étaient fausses au premier essai, vues grâce à la comparaison : le pied porte au bord même si son milieu est dans le vide ; une case peut avoir deux niveaux ; une chute le long d'un mur cherche aussi la case d'à côté. Au moment de la mesure, aucun corps du jeu n'avait encore marché sur ces marques.

## Le même ordre ailleurs : coder, laisser un peu de hasard, corriger
| Travail | On code | Le hasard, borné | La boucle ne fait que |
|---|---|---|---|
| Mains sur une arme ou un objet | deux points de prise et le sens de chaque doigt, écrits dans le modèle | aucun | poser les doigts au contact, à 2 mm près |
| Comportements | des jauges (peur, colère, discipline) et des règles qui choisissent une marque | caractère tiré par personne | régler quelques seuils |
| Meubler un logement | qui va contre un mur, ce qui reste libre devant une porte | meubles, usure, désordre | vérifier qu'on passe partout |
| Régler une difficulté | la formule, avec ses unités | tirage des évènements | jouer cent parties par le calcul, puis une vraie |

Gain mesuré pour les passages seulement (ci-dessus). Pour les autres lignes, l'ordre est notre règle de travail, pas une mesure.

## Pareil pour les mouvements : idée à essayer, gain non mesuré
Apprendre un geste de zéro oblige la machine à redécouvrir ce qu'on sait déjà. L'ordre proposé :
1. **Coder le geste** : quatre à huit poses clés, leurs durées, où portent les pieds et les mains. Les marques donnent la cible (arête, abri, marche).
2. **Un peu de hasard, borné** : durée ±10 %, côté, amplitude, tête, petit déséquilibre. Tiré à partir de l'identité du personnage, pour qu'il garde son allure. Les bornes sont celles des articulations.
3. **Un renforcement court, seulement pour corriger** : il part du geste codé et n'ajoute qu'une petite correction limitée (terrain, poussée, poids). Pas de droit de refaire le geste.
4. **S'en passer** quand le geste codé tient déjà. Le renforcement va aux gestes qui touchent le monde : se relever, encaisser, trébucher, se hisser.

À mesurer sur **un seul geste** avant de l'étendre : temps jusqu'à 95 % de réussite, de zéro contre en partant du geste codé, même décor vide, même note. Regarder aussi l'image : une bonne note avec un geste laid est un échec.
