# Godot 4.7 : foule et physique trop lourdes

Fiche pour beaucoup de personnages, de corps articulés ou de débris, avec Jolt.
Origine des chiffres : **mesuré** = chez nous, le 24/12/2026, Godot 4.7.2, sans image. « Portable » = processeur mobile à 6 cœurs ; « fixe » = processeur de bureau à 4 cœurs, 8 fils. **Documenté** = documentation officielle 4.7. **Code** = lu dans le code 4.7.2. **Rapporté** = dit par d'autres. **Calculé** = tiré de nos mesures, pas essayé. Les outils sont dans `scripts/godot/`. Décor vide : dans un vrai niveau, avec murs et image, tout coûte plus.

## Par où commencer

| Symptôme | Mesurer | Faire |
|---|---|---|
| Beaucoup de corps, on accuse la physique | `banc_jolt.gd` contre le vrai jeu | piste 1 |
| Personnages loin ou cachés, processeur chargé | temps des scripts par corps | pistes 2 et 3 |
| Peu de corps, tous actifs, déjà lourd | `profil.py`, temps propre par fonction | piste 4 |
| Une rue pleine ne tient pas | coût d'un corps actif et d'un corps ralenti | piste 5 |
| À-coup régulier toutes les 0,5 s | pire pas sur 10 s, pas la moyenne | piste 6 |
| Coût qui monte plus vite que la foule | la même scène à 30, 60, 120, 240 | piste 7 |
| Ça ne remonte pas après un combat | nombre de corps dont `sleeping` est faux | piste 8 |
| À-coup quand un mur casse | l'image la plus longue au choc | piste 10 |
| Tableau de bord à zéro corps actif | le moteur physique choisi | « Trois pièges de mesure », ci-dessous |

## Trois pièges de mesure
- **Un `project.godot` écrit à la main n'utilise pas Jolt** tant qu'on n'écrit pas, sous `[physics]`, `3d/physics_engine="Jolt Physics"` (mesuré : avec la valeur `DEFAULT`, les compteurs vivent et les temps changent). Un petit projet d'essai doit porter la même ligne que le jeu.
- **Avec Jolt, trois compteurs rendent toujours 0** : `PHYSICS_3D_ACTIVE_OBJECTS`, `PHYSICS_3D_COLLISION_PAIRS`, `PHYSICS_3D_ISLAND_COUNT` (mesuré avec 100 corps éveillés ; godot issue 123514, ouverte). Compter soi-même les corps dont `sleeping` est faux.
- **`TIME_PROCESS` et `TIME_PHYSICS_PROCESS` donnent la pire image de la dernière seconde**, pas une moyenne ; `TIME_PROCESS` comprend l'appel de dessin (code). Mesuré : moyenne vraie 0,50 ms, valeur affichée 30,10 ms. Poser deux bornes `Time.get_ticks_usec()` et prendre la médiane.

## Les pistes, de la plus rentable à la moins rentable

### 1. Séparer la physique de vos scripts
- **Faire** : `godot --headless --fixed-fps 60 --path P -s /chemin/banc_jolt.gd -- corps=30 pieces=24`. C'est le plancher de la physique seule. L'écart avec le jeu vient des scripts, de la peau et des contacts.
- **Repères** : 30 corps de 24 pièces, physique seule : 0,8 ms par pas ; 60 corps : 1,6 ms (mesuré, fixe, 2 passages). Trente vrais corps d'un jeu : 10,3 ms, dont scripts 5,75, peau 2,81, Jolt 0,98, retour des positions 0,73 (mesuré, portable). Jolt pesait donc 10 %.
- **Même résultat ?** Rien ne change : c'est une mesure.

### 2. Ralentir les corps qu'on ne regarde pas
- **Faire** : un pas sur quatre, temps cumulé, un décalage par corps. Garder chaque pas près du joueur et pour tout corps touché ou en combat.
```gdscript
func _physics_process(delta: float) -> void:
	cumul += delta
	if not proche and (Engine.get_physics_frames() + rang) % 4 != 0: return
	var dt := cumul
	cumul = 0.0
	avance(dt)      # tout ce qui dépend du temps reçoit dt, pas delta
```
- **Gain** : 30 corps en veille, 7,35 → 2,36 ms par pas si la peau suit la même cadence, 4,11 ms si elle ne suit pas (mesuré, portable, prototype de coût). Le modèle ci-dessus, 32 corps : 0,85 → 0,22 ms, 99 % à 0,60 ms, même distance parcourue à 0,1 mm près, temps en attente compté (mesuré, fixe).
- **Risque** : saccade à l'œil sans lissage. Le rayon contre les murs doit couvrir tout le trajet de quatre pas, sinon le corps traverse une porte. Les tirs touchent la position du dernier pas. Fluidité à l'œil et tenue contre les murs : pas vérifiées chez nous.
- **Même résultat ?** Même trajet à cadence pleine et réduite : même arrivée, aucun mur traversé.

### 3. La peau et l'affichage du corps : seulement si on les voit
- **Faire** : ne pas recalculer la pose d'un corps caché par un mur ou immobile ; un pas sur quatre au-delà d'une dizaine de mètres ; rattraper dès qu'il redevient visible.
- **Gain** : la fonction seule prend 77 à 89 µs par corps à chaque pas ; la peau de trente corps, chronométrée à part, 2,5 à 3,1 ms, et 0,70 ms à un sur quatre (mesuré, portable). Envoyer toutes les transformations en un seul tableau : idée, pas essayée.
- **Risque** : peau en retard sur le corps pendant un geste rapide.
- **Même résultat ?** Images d'un corps qui sort de derrière un mur : la pose est juste dès la première.

### 4. Réécrire la fonction qui domine, sans changer sa réponse
- **Ordre** : mesurer avec `profil.py` ; garder les réponses déjà connues ; réduire le nombre de candidats ; tableaux gardés et compacts ; code natif en dernier.
- **Ce que coûtent les habitudes GDScript**, par tour de boucle, boucle vide comprise (11 ns) (mesuré, fixe, médiane de 5) :

| Habitude | ns | À la place | ns |
|---|---|---|---|
| dictionnaire à clé texte `d["main"]` | 73 | clé entière / tableau / `PackedFloat32Array` | 52 / 38 / 25 |
| un tableau de 24 neuf à chaque fois | 174 | le même, gardé et rempli avec `fill` | 30 |
| paramètres de rayon neufs à chaque rayon | 1 534 | le même objet réutilisé | 1 340 |
| variable sans type | 27 | variable typée | 26 |

- Donc : typer aide à trouver les fautes, mais n'a presque rien rendu ici ; la documentation annonce un gain, il dépend du code. Les tableaux comptent bien plus. Un objet de rayon partagé garde son masque et ses exclusions : les remettre à chaque usage.
- **Gain sur du vrai code** : un pas de marche 116 → 60 µs en GDScript, surtout par les réponses gardées ; les mêmes appels en C, 39,88 → 0,81 s (mesuré, portable). Ce facteur ne se reporte pas sur un code qui appelle beaucoup le moteur.
- **Risque** : une réponse gardée devient fausse quand une porte s'ouvre. Le natif ajoute un fichier par système : garder la version GDScript comme juge et comme repli.
- **Même résultat ?** Enregistrer des milliers d'appels et leurs réponses, rejouer, exiger l'égalité exacte. Puis remettre une faute : elle doit être vue.
- La version sans mémoire des rayons (`intersect_ray_into`) est prévue pour la 4.8 : elle **n'existe pas** en 4.7 (vérifié dans le moteur).

### 5. Un plafond de vrais corps, des silhouettes au-delà
- **Faire** : fixer trois nombres (corps complets, personnages qui pensent, silhouettes). Échanger hors du regard. Réutiliser les corps déjà construits : en créer trente a pris 243 à 314 ms (mesuré, portable).
- **Gain** : un corps actif ≈ 0,34 ms par pas, un corps ralenti ≈ 0,08 ms (mesuré, portable). Huit actifs et vingt-deux ralentis : environ 4,5 ms (calculé). Un grand jeu de foule annonçait 40 vraies intelligences et 120 modèles détaillés pour 10 000 figurants (rapporté, résumé public gdcvault 1022141).
- **Risque** : échange visible si le joueur se retourne. Blessures et état doivent survivre à l'échange.
- **Même résultat ?** Blesser, s'éloigner, revenir : même blessure, même place.

### 6. Étaler les décisions
- **Faire** : départ au hasard pour chaque minuterie de pensée et de chemin ; au plus N décisions par image, les plus proches d'abord. Réaction immédiate gardée pour un coup, un bruit fort, un contact.
- **Gain** : la moyenne ne bouge pas, le pic baisse (conseillé par la documentation pour les chemins ; pic non mesuré chez nous).
- **Même résultat ?** Graine de hasard fixe dans les essais, sinon ils ne se comparent plus.

### 7. Chercher un voisin ou un chemin sans tout refaire
- **La distance d'abord, le rayon ensuite** : `if d < meilleure and voit(g):`, et non l'inverse. Soixante personnages qui cherchent leur voisin visible : 3 540 → 392 rayons par pas ; 600 pas en 6,26 → 1,70 s, mêmes cibles et mêmes positions (mesuré, fixe, médianes de 5, machine partagée). Trier toute la liste avec `sort_custom` pour s'arrêter au premier visible rend bien moins : 7,40 → 6,00 s (autre série, machine plus chargée), le tri coûte à son tour. Un rayon coûte plus d'une microseconde, une comparaison de distance quelques dizaines de nanosecondes (mesuré, fixe).
- **Des cases de 8 m ne paient qu'à partir d'environ 120 personnages** : à 60, tout parcourir 0,20 ms, cases 0,31 ms ; à 120, égalité (0,78 et 0,77) ; à 240, 3,26 contre 1,39 ; à 480, 12,2 contre 3,7 (mesuré, fixe, réponses identiques, distances seules). En dessous, garder la boucle simple.
- **Un seul champ de distances vers le joueur**, lu par tous, au lieu d'un chemin par personnage ; calculé par petits lots en tâche de fond, sans l'attendre. 52 poursuivants : 0,17 à 0,30 ms par image, 99 % sous 0,85 ms, un pire à 14 ms vu une fois ; fait d'un coup, 23,6 ms en moyenne et 74,8 au pire (mesuré, matériel non noté).
- Sans route prête, garder le dernier cap : ne pas aller tout droit. Avec les agents du moteur, ne redemander un chemin que si la cible a vraiment bougé ; une cible impossible à atteindre est le cas le plus cher (documenté).
- **Même résultat ?** Comparer la réponse à celle de la version simple sur des centaines de tirages.

### 8. Faire dormir les morts et les débris
- **Faire** : `can_sleep = true` dès que les muscles sont lâchés, puis `set_physics_process(false)`. Un groupe qui se touche dort ou veille ensemble : un vivant appuyé sur un tas le réveille. Après quelques secondes sans sommeil, figer de force (`freeze`), avec un réveil prévu.
- **Gain** : 720 pièces éveillées 0,8 ms, endormies 0,00 ms (mesuré, fixe). Trente morts d'un vrai jeu gardaient encore 0,46 à 0,77 ms après sept secondes (mesuré, portable) ; des tas qui se tiennent éveillés sont l'explication probable, pas vérifiée.
- **Figer ne suffit pas** : avec Jolt, 720 pièces figées et immobiles en mode cinématique coûtent encore 0,29 ms (mesuré, fixe).
- **Même résultat ?** Tirer sur un mort endormi, ouvrir une porte contre lui : il doit réagir.

### 9. Moins de pièces par corps
- **Faire** : doigts et mâchoire soudés à leur parent pour un corps lointain ou mort. La documentation conseille aussi de retirer les petits os.
- **Gain** : physique seule, 24 → 17 pièces : 0,57 → 0,42 ms (mesuré, portable) ; 24 → 16 : 0,79 → 0,67 ms (mesuré, fixe). Les scripts bouclent aussi sur les pièces : gain probable, non mesuré.
- **Risque** : tirs, découpe et prises d'objets comptent sur ces pièces. Pas de près.

### 10. Murs cassables et corps à beaucoup de formes
- **À savoir** : ajouter ou changer des formes sur un corps déjà dans la scène est lent avec Jolt ; amélioré en 4.4, pas supprimé (rapporté, godot PR 101189). Un utilisateur parle de 8 ms pour 64 formes avec l'ancien module (rapporté, godot-jolt issue 660).
- **Faire** : des blocs fixes de taille moyenne, quelques boîtes chacun ; au choc, refaire le seul bloc touché, calcul en tâche de fond, pose en une fois avant l'entrée dans la scène. Débris convexes, nombre plafonné, endormis puis retirés. Prévenir les chemins. Gain non mesuré chez nous.
- **Même résultat ?** Traverser le trou à pied et en tirant, puis longer le mur resté debout.

### 11. Garde-fou et petits réglages
- `physics/common/max_physics_steps_per_frame` : 8 par défaut. À 3, une image trop longue ralentit le jeu au lieu de déclencher une avalanche de pas. Effet non mesuré.
- 60 pas par seconde : à garder pour un jeu à la première personne (documenté). 30 pas avec `physics/common/physics_interpolation` divise le coût par deux (calculé), mais visée, muscles et balles sont à régler de nouveau.
- **Voix** : un nombre maximal de voix, les plus proches d'abord, un fond commun pour les autres, lecteurs réutilisés. Le coût ne dépend plus de la foule (non mesuré).

## À laisser tranquille
- **Passes de Jolt** (`physics/jolt_physics_3d/simulation/velocity_steps` 10, `position_steps` 2) : à 5 et 1, 0,57 → 0,50 ms (mesuré, portable), articulations plus molles. Les réglages `physics/3d/solver/*` et `physics/3d/sleep_*` ne concernent pas Jolt (code).
- **`generate_all_kinematic_contacts`** : laisser à `false`, sauf besoin précis.
- **Nombre de fils** : 30 corps, 3,0 ms à 1 fil, 1,6 à 2, 1,0 à 4, 0,9 à 8 (mesuré, fixe, 4 cœurs, `threading/worker_pool/max_threads`). Le défaut est déjà bon, et la réserve est commune à toutes les tâches.
- **`physics/3d/run_on_separate_thread`** : expérimental avec Jolt (documenté). Il ne peut rendre que le pas de Jolt, petit poste ici.
- **Serveurs directs** (`PhysicsServer3D`, `RenderingServer`) : pour des milliers d'objets simples. Garder une référence aux ressources, libérer chaque RID, ne pas relire l'état à chaque image (documenté). Pour des personnages, le poste visé ne fait que 0,6 à 0,8 ms (mesuré, portable).
- **Muscles confiés aux moteurs de Jolt** (`HingeJoint3D` `motor/*`, `Generic6DOFJoint3D`) : pas essayé, tout le ressenti est à refaire. Jolt ignore `bias`, `softness` et `relaxation` des charnières, `softness`, `restitution`, `damping` et `erp` des limites à six axes (documenté).

## Tâches de fond sans plantage
- Copier les données, calculer avec `WorkerThreadPool.add_task`, rendre un résultat, l'appliquer dans le fil principal.
- Jamais de nœud de la scène ni de rayon dans une tâche. Un tableau ou un dictionnaire partagé qui change de taille demande un `Mutex` (documenté).
- Priorité basse pour ce qui peut attendre : ces tâches n'occupent que 30 % des fils par défaut (`threading/worker_pool/low_priority_thread_ratio`). Une tâche en priorité haute dispute les fils à Jolt.
- Toujours finir par `wait_for_task_completion`, une fois `is_task_completed` vrai, et à la fermeture : sinon la tâche reste en mémoire (code). Attendre juste après avoir lancé bloque l'image.
- **Gain** : des à-coups en moins, pas de travail en moins.

## Sources
Documentation 4.7 (docs.godotengine.org/en/4.7, CC BY 3.0) : using_jolt_physics, ragdoll_system, cpu_optimization, thread_safe_apis, using_servers, navigation_optimizing_performance, static_typing. Code 4.7.2 (github.com/godotengine/godot, MIT) : main.cpp, jolt_project_settings.cpp, worker_thread_pool.cpp. Noms et valeurs par défaut relus avec `--doctool` de la 4.7.2.
