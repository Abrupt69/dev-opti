# Une nuit à raccourcir les essais d'un gros jeu Godot

*[English](EXPERIENCE.en.md)*

Nuit du 23 au 24 décembre 2026. Ce récit dit ce qu'on a essayé, ce qui a marché, ce qui n'a rien donné et les erreurs faites en route.

**Comment lire les chiffres.** Sauf mention, ils sont **mesurés** par nous. Chaque chiffre vient de celui qui a fait le travail, mesuré sur sa partie, avant de tout réunir. La relecture finale a contrôlé les réponses et les images, pas les vitesses. **Cette page sera mise à jour à la fin du développement du jeu, avec le gain réel.** « Portable » : 6 cœurs, carte graphique mobile de milieu de gamme. « Fixe » : 4 cœurs, carte de bureau rapide. Godot 4.7.2, sous Linux.

## Le point de départ
Le jeu est fait de cubes et charge toute une ville à chaque départ. Plusieurs agents Claude y travaillent en même temps, sur deux machines. Chaque retouche demandait un essai, et chaque essai rouvrait la ville.

Avant de corriger, on a mesuré où partait le temps de 55 agents, d'après leurs transcriptions :
- environ **trois quarts à attendre** un essai, la file d'attente ou un calcul ;
- environ 18 % à réfléchir et à écrire.

Le classement se fait par mots-clés, donc ces parts sont approximatives. Elles ont quand même changé le plan : le problème n'était pas la vitesse des agents, c'était l'attente.

## Ce qui a marché

| Ce qu'on a fait | Mesure | Avant | Après | Machine, passages |
|---|---|---|---|---|
| Garder sur disque les volumes recalculés à chaque départ | ouvrir la ville sans image | 13,2 s | 3,2 s | portable, 3 |
| La même chose, avec image | jusqu'à la première image | 19,6 s | 6,2 s | fixe, 3 |
| Ne pas fabriquer ce qui ne sert qu'à l'œil, et ne charger qu'un morceau de ville | ouvrir la ville sans image | 14,3 s | 0,96 s | portable, 3 |
| Le même changement | mémoire prise | 1 530 Mo | 227 Mo | portable |
| Essayer un geste dans un décor vide : un sol, quatre murs | le plus court essai du joueur | 16,4 s | 3,3 s | portable, 3 |
| Charger un seul immeuble au lieu de la ville | le monter à pied, mêmes chiffres des deux côtés | 19,2 s | 5,8 s | portable, 3 |
| Une seule ouverture pour plusieurs essais, avec le départ allégé | trois essais de la ville | 62,7 s | 11,1 s | fixe, 3 |
| Le départ allégé, dans le jeu | 13 essais courants, somme de leurs durées, trois à la fois des deux côtés | 298 s | 173 s | portable, 1 |
| Garder les réponses déjà connues, réduire les candidats | un pas de marche | 116 µs | 60 µs | portable, moyenne de tous les lieux |
| Refaire en C le seul outil qui explore les chemins, jamais chargé par le jeu | explorer un grand bâtiment de 146 441 cases | 73 à 79 s | 5,1 à 5,5 s | portable, plusieurs |
| Laisser un jeu ouvert et en lancer une copie jetable par essai (seule partie pas encore relue) | 10 essais dans le décor vide | 35,5 s | 12,5 s | portable, 3 |

L'attente dans la file n'est pas comptée. Une première version de ce tableau annonçait 301 s, puis 75 s pour les essais courants. C'était trompeur : on y mélangeait l'accélération et le fait d'en lancer trois à la fois. La ligne est corrigée.

**Un gain n'était gardé que si la réponse restait la même.** Pour la marche, 2 442 440 réponses ont été comparées avant et après, identiques au bit près. La relecture l'a rejoué en entier : même résultat. Son auteur avait remis six fautes exprès, la relecture en a remis sept autres dans l'ensemble des essais de la ville. Toutes ont été vues.

## Ce qui n'a rien donné, ou presque

| Essai | Avant | Après | Verdict |
|---|---|---|---|
| Un banc d'essai de porte, passé du village au décor vide (portable, 3) | 13,9 s | 14,0 s | aucun gain : l'ouverture n'était pas ce qui coûtait |
| Un des essais de mouvement, sans ce qui ne sert qu'à l'œil (portable, 1 avant, 3 après) | 30,1 s | 31,5 s | aucun gain |
| Le jeu laissé ouvert, pour un seul essai (portable, 3) | 3,2 s | 3,7 s | **plus lent** : il paie l'ouverture |
| Le jeu laissé ouvert, pour un seul essai en ville (fixe, 3) | 25 à 50 s | 22 à 36 s | rien de prouvé, trop d'écart entre passages |
| L'essai des chemins, avec la marche rapide (portable, 2) | 29,7 s | 24,9 s | petit gain : le reste du calcul est ailleurs |

- Cinq essais du jeu, déjà courts (4 à 6 s), n'ont rien gagné seuls.
- Couper les avertissements de GDScript ne change rien au temps de compilation.
- L'entraînement des mouvements tournait déjà dans une scène vide. Le décor vide ne l'accélère pas.

**L'objectif n'est pas atteint.** On visait 1 à 2 s pour ouvrir le décor vide avec le vrai joueur. On est à 3,3 s. Le moteur est prêt en 0,15 s, mais environ 2,3 s partent à compiler les scripts du jeu. En attendant mieux, on regroupe les cas : un joueur de plus dans la même ouverture coûte environ 0,05 s.

## Les erreurs qui nous ont le plus appris

### L'essai qui se jugeait lui-même
L'essai du joueur comptait les pas faits dans un mur : toujours zéro. On a annulé exprès la fonction qui repousse des murs. L'essai a encore répondu zéro. Il mesurait les murs avec la fonction même qu'il devait contrôler.

On lui a donné une mesure indépendante. Avec la même faute remise, il compte maintenant une cinquantaine de pas dans les murs et il échoue : la relecture l'a vérifié. **Sans la faute remise exprès, on n'aurait rien vu.** Le défaut était là avant cette nuit.

La relecture a trouvé un autre trou de la même façon : aucun essai ne voyait une porte fermée qui laisse passer. Un contrôle a été écrit.

### « 0 raté », avec 24 erreurs de script
Un autre essai finissait par « 0 raté » alors que la console affichait 24 erreurs de script à chaque passage. Son résultat n'en disait rien. Désormais, un essai n'est bon que si le code rendu est 0, si sa ligne de fin est là et si aucune erreur n'est affichée.

### La preuve qui ne prouvait pas tout
La première comparaison entre un morceau de ville et la ville entière ne voyait ni un objet haussé de 5 cm, ni une porte déplacée de 30 cm. On l'a su en posant ces fautes exprès. La preuve a été corrigée, puis rejouée. Elle a alors trouvé un vrai défaut : des murs de clôture manquaient au bord d'un morceau.

### L'essai rapide qui cachait de vrais défauts
La relecture a trouvé une option rapide trompeuse. L'essai des cours d'immeubles disait « tout est bon » 7 fois sur 8, devant des endroits où l'on reste vraiment coincé. Sans image, les morceaux de ville arrivent dans un autre ordre, et le coin fautif n'était pas toujours chargé au moment du passage. L'option impose maintenant un ordre fixe. Rejoué quatre fois, l'essai revoit chaque défaut connu, plus un que l'ancienne méthode ne montrait pas toujours. **Un essai plus rapide se juge aussi sur ce qu'il continue à voir.**

### L'alerte qui venait de l'outil de mesure
Une preuve complète a fini sur « RATÉE ». Le code était bon : l'outil avait refait la référence sans une option. Une fois l'outil corrigé, la zone était identique deux fois de suite. Un « raté » se vérifie comme un « bon ».

### L'essai coupé avant de commencer
Vu la veille, et corrigé depuis. La limite de temps était posée autour de la file d'attente. L'attente mangeait le temps de l'essai, qui était coupé sans être parti, avec un code 0. La limite se met dans la file, autour de l'essai seul.

### La file qui faisait attendre sans fin
On avait donné la priorité aux essais de cette nuit. Les autres pouvaient alors attendre sans fin. Maintenant, à rang égal, le premier arrivé passe le premier, et après quelques minutes un essai ordinaire a le même rang qu'un prioritaire. Autre défaut, vu la même nuit : la file prenait certains essais sans image pour des essais avec image, et les faisait passer un par un pour rien.

### Des relectures qui se recoupaient
On avait prévu un contrôle pour chaque partie, en parallèle, puis une relecture générale. Les mêmes choses auraient été relues plusieurs fois. On a arrêté en route : chaque auteur prouve son travail une fois, puis une seule relecture d'ensemble, découpée en parts qui ne se recoupent pas.

## Deux pannes du moteur

### Un plantage rare avec plusieurs fils
Pour ouvrir plus vite, on a calculé les volumes sur tous les cœurs. Godot 4.7.2 est tombé au moins une fois. D'après nos essais, une ligne de script **sans type**, exécutée pour la première fois par plusieurs fils à la fois, suffit. Un petit programme fait pour ça plante deux fois sur deux. Il ne plante jamais en 48 000 essais si un premier passage est fait sur un seul fil.

- Le code du jeu y était déjà exposé. Il est corrigé : un premier passage à blanc sur un seul fil.
- Le calcul sur tous les cœurs n'a pas été retenu : jusqu'à 2,5 Go de mémoire, et les volumes gardés sur disque le rendent inutile.

### Une fermeture qui reste accrochée
Avec image, sous Wayland, sur l'écran virtuel du fixe, Godot ne se ferme pas toujours après la fin de l'essai.

| Cas | Fermetures accrochées |
|---|---|
| Volumes gardés sur disque, Wayland | 6 sur 12 |
| Sans ces volumes, Wayland | 0 sur 9 |
| Volumes gardés sur disque, X11 | 0 sur 8 |
| Projet vide, Wayland | 2 sur 20 |

Un projet vide s'accroche aussi : nos fichiers ne sont donc pas la seule cause. Mais ils rendent la panne plus fréquente, et **nous ne savons pas pourquoi**. Le gain est réel, et pourtant les volumes gardés sur disque restent éteints dès qu'il y a une image. Ils ne servent qu'aux essais sans image.

## À côté : modéliser du grossier vers le détail
Six objets du jeu, tirés au sort entre deux méthodes. Une seule personne a noté les images sur 10, sans savoir laquelle venait d'où.

| Par objet, en moyenne | Du grossier vers le détail | D'un coup |
|---|---|---|
| Note | 8,0 (10, 10 et 4) | 5,3 (7, 5 et 4) |
| Tokens écrits | 20 700 | 15 400 |
| Corrections après avoir vu l'image | 3,7 | 1,7 |

Meilleures notes, pour environ un tiers de tokens en plus. Trois objets de chaque côté, tous différents, et une seule personne pour juger : c'est un bon signe, pas une preuve.

## Ce qu'on referait autrement
1. **Mesurer l'attente en tout premier.** C'est cette mesure qui a orienté le reste de la nuit.
2. **Remettre une faute exprès dans chaque essai avant de l'accélérer.** Un essai aveugle qui va plus vite reste aveugle.
3. **Mesurer trois fois l'« avant » aussi.** Pour les essais du jeu, la plupart des « avant » n'ont qu'un passage : on ne connaît pas leur écart, et le gain est donc moins sûr.
4. **Réserver la machine pendant une mesure.** Beaucoup de nos chiffres ont été pris avec d'autres essais à côté. L'écart entre passages le montre.
5. **Prévoir une seule relecture, à la fin, avec des parts séparées.**
6. **Chercher d'abord ce qui ne sert pas à l'essai.** Ne pas charger a rapporté plus que calculer plus vite, et avec moins de risques.
7. **Compter en étapes, jamais en secondes.** Un de nos essais s'arrête à l'horloge : il ne contrôle pas deux fois le même nombre de choses, et on ne peut donc pas le comparer.

## Ce qu'on ne sait pas
- Si le jeu est plus fluide à l'écran : ce n'est pas mesuré.
- Si ces gains se retrouvent sous Windows, sous macOS, ou avec Godot 4.8.
- Pourquoi la fermeture s'accroche.
- Combien de temps d'attente il reste aux agents maintenant. La même mesure sera à refaire.

La méthode tirée de cette nuit est dans le skill `dev-rapide` : voir [LISEZMOI.md](LISEZMOI.md).
