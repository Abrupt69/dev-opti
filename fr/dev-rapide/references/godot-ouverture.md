# Godot 4.7 : ouverture trop longue

Fiche pour un projet Godot 4.7 lent à démarrer, à importer, ou qui accroche dans ses premières secondes.
Origine des chiffres : **mesuré** = chez nous, le 24/12/2026, Godot 4.7.2, sans image sauf mention. « Portable » = processeur mobile à 6 cœurs et carte mobile de milieu de gamme ; « fixe » = processeur de bureau à 4 cœurs et carte de bureau rapide. **Documenté** = documentation officielle 4.7. **Code** = lu dans le code du moteur 4.7.2, peut changer ailleurs. **Rapporté** = dit par d'autres. Les outils sont dans `scripts/godot/`.

## Par où commencer

| Symptôme | Mesurer | Faire |
|---|---|---|
| Des secondes d'attente, toujours les mêmes calculs | un chronomètre par étape, ou `profil.py --sauter 0` | piste 1 |
| L'essai dure 2 s, l'ouverture 13 s | temps total contre temps utile | piste 2 |
| Rien à l'écran avant le premier `_ready` | `duree_scripts.gd` | pistes 3 et 4 |
| Tout se construit d'un bloc, écran figé | la plus longue image pendant le chargement | piste 5 |
| Accroche à la première apparition d'un objet ou d'un effet | compteurs `PIPELINE_COMPILATIONS_*` | piste 6 |
| Lent au premier lancement seulement | deux lancements, caches vidés puis non | piste 7 |
| « Identifier not declared » sur une copie neuve | existe-t-il un dossier `.godot` ? | piste 8 |
| Durée qui change d'un jour à l'autre | mémoire maximale (`/usr/bin/time -f "%es %MKo"`) | piste 9 |

**D'abord, innocenter le moteur.** Un projet vide s'ouvre et se ferme en 0,20 à 0,22 s, 100 Mo (mesuré, fixe, 3 passages). Au-delà, le temps est dans le projet. Détail du moteur : `--benchmark` ou `--benchmark-file /chemin/absolu.json` (version éditeur seulement). Il ne voit pas ce que font vos scripts : pour eux, `python3 profil.py --sauter 0 -- godot --headless --fixed-fps 60 --path P --quit-after 200` nomme la fonction qui remplit le chargement. Lire la ligne « dans la pire image », pas les durées d'image du haut, qui ne comptent pas `_ready` (mesuré, fixe).

## Les pistes, de la plus rentable à la moins rentable

### 1. Garder sur disque ce qui se recalcule à chaque départ
- **Faire** : fabriquer une fois, écrire avec `ResourceSaver.save(ressource, "user://cache/….res")`, relire avec `ResourceLoader.load`. L'option `ResourceSaver.FLAG_COMPRESS` divise la taille. Le nom du fichier contient l'empreinte des données **et** du code qui fabrique.
- **Gain** : une ville de 1 600 tuiles, 13,2 → 3,2 s sans image (mesuré, portable, médiane de 3) ; première image 19,6 → 6,2 s (mesuré, fixe, avec image). Petit banc de 100 mailles : fabriquer 336 ms, relire 6 à 14 ms (20,9 Mo), relire compressé 29 à 47 ms (4,1 Mo) (mesuré, fixe, fichier déjà en mémoire du système : à froid, ce sera plus long).
- **Risque** : une clé trop pauvre montre un ancien monde. Un fichier coupé au milieu doit être refait, pas lu : écrire sous un autre nom, puis renommer. Ce nom doit finir par `.res` (`….tmp.res`) : avec `….res.tmp`, `ResourceSaver.save` refuse et rend 15 (mesuré). Le premier départ est plus long.
- **Même résultat ?** Comparer chaque maille relue à la maille fabriquée : `var_to_bytes(a.surface_get_arrays(0)) == var_to_bytes(b.surface_get_arrays(0))`. Puis changer une donnée : le cache doit être refait.
- Beaucoup de mailles dans un seul fichier : un tableau posé par `set_meta` sur une `Resource` vide suffit (mesuré : 1 024 mailles, 71 Mo, relues identiques).
- Vaut aussi pour des personnages habillés, des collisions, des images d'objets. Un cache seulement en mémoire est repayé à chaque lancement.

### 2. Ne charger que ce que l'essai regarde
- **Faire** : une option à vous, lue par `OS.get_cmdline_user_args()` (après `--`), avec trois niveaux : décor vide ; un morceau du monde ; le monde sans ses mailles (murs, sols et règles gardés). Le monde complet sert à la vérification finale.
- **Gain** : ville entière 13,2 s et 1,53 Go ; sans mailles 1,6 s et 0,41 Go ; un morceau de rue 0,76 s et 0,21 Go (mesuré, portable, médiane de 3).
- **Risque** : bon dans le morceau, faux dans le monde. Un défaut de maille devient invisible.
- **Même résultat ?** Les lignes de contrôle de l'essai sont identiques avec et sans l'option ; une faute remise exprès est vue dans les deux cas.
- Plusieurs essais dans une même ouverture : voir [godot-essais.md](godot-essais.md).

### 3. Compiler les scripts derrière un écran léger
- **Mesurer** : `godot --headless --path P -s /chemin/duree_scripts.gd -- res://main.gd`. Relancer en mettant un suspect en premier : celui qui prend tout le temps tire tous les autres.
- **Faire** : une première scène qui ne nomme aucune classe du jeu (ni type, ni `preload`), puis `ResourceLoader.load_threaded_request("res://main.tscn")`, `load_threaded_get_status` à chaque image, et `load_threaded_get` seulement à la fin.
- **Gain** : le total ne baisse pas, l'écran ne gèle plus. Scripts d'un vrai jeu : 2,0 s de compilation, 136 images affichées pendant ce temps, la plus longue 17 ms (mesuré, portable). Banc de 150 scripts : 1 281 images pendant 8,8 s, la plus longue 8 ms (mesuré, fixe).
- **Risque** : `load_threaded_get` trop tôt bloque comme `load` (documenté). Un seul nom de classe du jeu dans l'écran d'accueil annule tout.
- **Même résultat ?** Le jeu arrive au même état ; la plus longue image reste sous votre limite.

### 4. Un paquet de scripts en jetons, pour de longues séries ou la version livrée
- **Faire** : `script_export_mode=2` dans le préréglage de `export_presets.cfg` (0 texte, 1 jetons, 2 jetons compressés ; 2 est aussi la valeur prise si la ligne manque, vérifié), puis `godot --headless --path P --export-pack "NOM DU PRÉRÉGLAGE" /chemin/jeu.pck` et `godot --main-pack /chemin/jeu.pck`. Aucun modèle d'export installé n'a été nécessaire pour un `.pck` (mesuré). Les fichiers bruts (`.json`, `.bin`…) manquent, sauf s'ils sont dans `include_filter`.
- **Gain** : scripts d'un vrai jeu 2,0 → 1,25 s (mesuré, portable, 3 passages chacun, écarts sous 0,1 s). Banc de 150 scripts : 12,1 → 7,0 s, mais avec de gros écarts d'un passage à l'autre, machine partagée (mesuré, fixe).
- **Risque** : paquet périmé dès qu'un script change. Inutile pendant qu'on code.
- **Même résultat ?** Rejouer la série d'essais sur le paquet, pas seulement sur le dossier.

### 5. Rendre la main dès que le voisinage est prêt
- **Faire** : construire ce qui entoure le joueur, laisser jouer, poser le reste avec un budget par image. Tableaux et mailles dans une tâche de fond, ajout des nœuds dans le fil principal (`call_deferred`). Couper aussi la pose d'un gros élément : un budget vérifié seulement entre deux éléments déborde.
- **Gain** : un bout de 60 m s'affiche en 2,6 s, la ville entière en 19,6 s (mesuré, fixe, avec image). Finir le chargement en jouant : pas essayé chez nous.
- **Risque** : collisions absentes si le joueur va trop vite. Fermer la zone tant qu'elle n'est pas prête.
- **Même résultat ?** Une fois tout chargé, même nombre de nœuds et de collisions qu'en chargement d'un bloc.

### 6. À-coups des premières images : les pipelines
Rien n'a été mesuré avec image chez nous sur ce point : à vérifier par les compteurs. `mesure_images.gd` les relève.
- **Lire les compteurs** (documenté) : `MESH` monte au chargement, c'est normal. `SURFACE` monte quand un objet entre dans la scène. `DRAW` ne devrait jamais monter. `CANVAS` : la 2D n'est pas préparée d'avance. `SPECIALIZATION` se fait en fond.
- **Même anticrénelage partout** : la préparation lit le réglage de projet `rendering/anti_aliasing/quality/msaa_3d`, pas `Viewport.msaa_3d` (code). Un seul niveau est suivi à la fois ; des vues à niveaux différents accrochent (documenté). Donner la même valeur au projet, à la vue et aux petites vues annexes.
- **Régler la qualité avant de charger le monde.** SSAO, SSIL, SSR, SDFGI, TAA, FSR2 et la précision des ombres changent les pipelines (documenté). Les allumer après oblige à en préparer d'autres.
- **Un exemplaire caché de chaque effet** (tir, fumée, éclats) dans la scène pendant le chargement (documenté). Une matière posée par `material_override` n'est pas préparée à l'étape `MESH` (documenté).
- **Pas de texte de shader réécrit en cours de jeu** (`shader.code = …replace(…)`) : chaque texte différent est un autre shader. Préférer des `uniform` et des `#include`.
- **Même résultat ?** Mêmes images avant et après, `DRAW` à 0 pendant une minute de jeu.

### 7. Premier lancement : protéger et préparer les caches
- Le cache des shaders vit dans `user://`. Changer `application/config/name` change ce dossier : cache froid **et** sauvegardes introuvables. Pour le figer : `application/config/use_custom_user_dir` et `custom_user_dir_name`.
- Ne pas vider les caches « pour nettoyer ». Pour jouer au nouveau joueur, prendre un dossier neuf (`XDG_DATA_HOME` sous Linux) ; le cache du pilote reste à part.
- Version à distribuer : option **Shader Baker** du préréglage d'export. Ne marche pas avec un export `--headless`, ne remplace pas la préparation des pipelines, ne voit pas les shaders écrits en cours de jeu (documenté). Gain : plus d'une minute → environ 2 s sous Direct3D 12, bien moins net sous Vulkan (rapporté par son auteur, godot PR 102552). Pas essayé chez nous.

### 8. L'import : une fois, puis plus
- Copie neuve sans `.godot` : les `class_name` sont inconnus, les scripts qui s'en servent échouent, **et le code rendu est 0** (mesuré). Lancer une fois `godot --headless --path P --import`, puis copier le dossier `.godot` avec le projet.
- `--import` rend 0 et n'affiche aucune erreur même si des scripts du projet sont cassés (mesuré). Pour contrôler tous les scripts en un seul démarrage : la recette de [godot-essais.md](godot-essais.md), piste 2.
- Un fichier vide `.gdignore` sort un dossier de données brutes de l'import (documenté). Y lire avec `FileAccess`, pas avec `load()`. Un `.tscn` y reste lisible par `load()` depuis le dossier du projet (mesuré), mais la documentation dit le contraire : ne pas s'y fier.
- Gain d'un import évité : pas mesuré chez nous.

### 9. La mémoire du départ
- **Faire** : vider les tableaux de travail dès que la maille existe ; ne pas lancer trois mondes entiers ensemble.
- **Gain** : pic de 1,53 Go → 0,21 Go avec la piste 2 (mesuré, portable). Un même départ est passé de 11,5 à 14,3 s quand d'autres travaux tournaient (mesuré, portable) ; le lien avec la mémoire n'est pas isolé.

## Fausses bonnes idées
- **Calculer sur tous les cœurs à chaque départ** : 12,5 → 6,5 s, mais 2 à 2,5 Go, et un plantage du moteur (signal 11) après un accès à un nœud depuis une tâche (mesuré, portable). La piste 1 rend ce calcul inutile. Si on garde des tâches pour fabriquer le cache : ni nœud, ni tableau partagé qui change de taille ; 20 départs sans plantage avant d'y croire.
- **Convertir les JSON en binaire** : 33 → 15 ms pour un fichier de 1,4 Mo, qui grossit à 2,3 Mo (mesuré, portable).
- **Couper les avertissements GDScript** : aucune différence sur 3 passages (mesuré, portable).
- **Recompiler le moteur, chasser les `preload` et les autoloads** : au mieux une part de 0,2 s. Seulement si `duree_scripts.gd` en désigne un.
- **Rendu dans un fil séparé** (`rendering/driver/threads/thread_model`) : défauts connus (documenté).

## Sources
Documentation 4.7 (docs.godotengine.org/en/4.7, CC BY 3.0) : pipeline_compilations, background_loading, thread_safe_apis, exporting_projects, project_organization, command_line_tutorial. Code 4.7.2 (github.com/godotengine/godot, MIT) : render_forward_clustered.cpp. Noms et valeurs par défaut relus avec `--doctool` et `--help` de la 4.7.2.
