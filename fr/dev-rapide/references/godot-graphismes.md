# Godot 4.7 : l'image rame

Fiche pour le rendu Forward+. Les autres moteurs de rendu ont d'autres règles.
Origine des chiffres : **mesuré** = chez nous, Godot 4.7.2, relevés de décembre 2026 sur une ville en cubes ; « portable » = carte mobile de milieu de gamme, « fixe » = carte de bureau rapide. **Compté** = compté dans nos fichiers. **Documenté** = documentation officielle 4.7. **Code** = lu dans le code 4.7.2, peut changer ailleurs. Les outils sont dans `scripts/godot/`.
**À savoir** : les gains en millisecondes de plusieurs pistes ne sont pas mesurés. C'est écrit à chaque fois. Mesurer avant de garder.

## Par où commencer

| Symptôme | Mesurer | Faire |
|---|---|---|
| Ça rame, on ne sait pas pourquoi | carte ou processeur ? (piste 1) | travailler du côté le plus lent, seulement lui |
| Baisser la définition ne change rien | triangles et appels de dessin | pistes 2, 3, 4, 6 |
| Baisser la définition change tout | temps carte aux échelles 1, 0,77 et 0,5 | pistes 5, 8, 9, 10 |
| Face à un mur, tout le quartier est dessiné | appels avec et sans occlusion | piste 3 |
| Dehors, couper l'ombre du soleil soulage | triangles d'ombre (`RENDER_INFO_TYPE_SHADOW`) | pistes 4 et 7 |
| Couper un effet d'écran ne rend rien | temps carte, les quatre coupés ensemble | piste 5 |
| Des milliers d'appels, processeur chargé | lots d'un ou deux objets | piste 6 |
| Bonne moyenne, à-coups en marchant | 99 % et pire image | piste 11 |
| À-coup la première fois seulement | compteurs `PIPELINE_COMPILATIONS_*` | [godot-ouverture.md](godot-ouverture.md), piste 6 |
| Un essai attend une belle image inutile | durée de la série | piste 12 |

## Les pistes, de la plus rentable à la moins rentable

### 1. Savoir qui coûte avant de toucher à un réglage
- **Relever** avec `mesure_images.gd` : durée des images (médiane, 99 %, pire), temps carte, préparation du dessin, triangles et appels, image et ombres séparées. Conditions : vraie définition, `--disable-vsync`, pas de `--fixed-fps`, machine seule. L'outil n'a tourné que sans fenêtre : vérifier au premier usage que « carte » n'est pas à 0.
- **Carte ou processeur** : seul le plus lent des deux compte. Contre-épreuve : la même vue dans une toute petite fenêtre. Le temps chute : ce sont les pixels. Il bouge peu : géométrie, ombres ou processeur (documenté).
- **Géométrie** : une vingtaine de vues fixes, temps carte contre triangles affichés. Une droite nette la désigne. Exemple : portable ≈ 9,9 ms + 1,25 ms par million de triangles (25 vues, R² 0,98) ; fixe ≈ 2,9 ms + 0,18 ms (9 vues, R² 0,85) (mesuré). C'est une corrélation : les vues chargées ont aussi plus d'ombres et d'objets.
- **Quelle étape** : `--gpu-profile` écrit chaque seconde le coût des étapes du dessin. Les étapes sont des moyennes, le total est celui de la dernière image : ne pas les additionner (code). Demande une image ; pas essayé chez nous. Sinon, cacher une famille d'objets à la fois et relire le temps carte.
- **Une carte peu occupée baisse sa fréquence** et paraît lente : pas de limite d'images pendant la mesure. Ne rien conclure sous 0,5 à 1 ms d'écart.

### 2. Moins de triangles au loin
- **Faire** : passer à la version grossière quand le plus petit détail devient plus petit qu'un pixel. Distance = taille du détail × hauteur en pixels ÷ (2 × tan(demi-angle vertical)). Pour 1080 lignes et 74° : 8 cm vers 57 m, 16 cm vers 115 m, 32 cm vers 229 m. Multiplier par l'échelle de rendu. Garder une marge entre l'aller et le retour.
- **Gain** : environ 3,7 puis 4 fois moins de triangles, cran après cran, sur nos carreaux de ville (compté : 949 000, 254 000, 64 000). En temps : au plus la droite de la piste 1.
- **Outils du moteur** : `visibility_range_begin`, `visibility_range_end` et leurs marges. Garder `VISIBILITY_RANGE_FADE_DISABLED` : les deux autres modes rendent l'objet transparent pendant le fondu (documenté).
- **Niveaux automatiques** : créés à l'import des scènes 3D, pas pour un `ArrayMesh` construit par le code. On peut les demander par le code : `ImporterMesh.add_surface`, `generate_lods(60, 25, [])`, `get_mesh()` (mesuré : 9 niveaux sur une sphère, dans l'éditeur ; pas vérifié dans un jeu exporté). Ils arrondissent : à éviter sur des cubes, préférer des versions refaites. Dans un MultiMesh, un seul niveau vaut pour tout le lot (documenté).
- **Fondre les faces** voisines de même matière en grands rectangles. Une couleur ou une ombre par sommet l'empêche. Gain en temps non mesuré.
- **Même résultat ?** Images côte à côte à la distance du changement, puis une marche filmée : la bascule ne doit pas se voir. Une lunette grossit : recalculer la distance.

### 3. Occlusion : ne pas dessiner ce qui est derrière un mur
- **Faire** : `rendering/occlusion_culling/use_occlusion_culling` (ou `Viewport.use_occlusion_culling`), et des `OccluderInstance3D` simples tirés des murs, légèrement en retrait. Par le code : `ArrayOccluder3D.set_arrays(sommets, index)`.
- **Gain** : une vue intérieure, 5,5 → 3,1 ms, 2 262 → 211 appels, 11,3 → 4,0 millions de triangles (mesuré, fixe).
- **Limites** (documenté) : un objet n'est caché que si toute sa boîte l'est, donc des lots compacts. Un MultiMesh n'est pas pris comme cacheur au calcul automatique. Ne pas déplacer un cacheur en jeu. Peu utile en terrain ouvert. Le calcul est sur le processeur : le mesurer aussi.
- **Même résultat ?** Un cacheur qui déborde efface des objets visibles. Même trajet avec et sans, images comparées, surtout aux coins et aux portes.

### 4. Moins d'objets qui projettent une ombre
- **À savoir** : l'occlusion ne retire rien des ombres du soleil (code : le test n'est fait que pour la caméra).
- **Faire**, un levier à la fois : `directional_shadow_max_distance` plus courte ; `cast_shadow` coupé sur le petit mobilier et les niveaux lointains ; objets détaillés doublés d'une version grossière en `SHADOW_CASTING_SETTING_SHADOWS_ONLY` (idée à nous, pas essayée sur des façades).
- **Gain** : une vue intérieure passe de 4,02 à 2,06 millions de triangles sans l'ombre du soleil, mais 0,1 ms seulement sur la carte rapide, donc rien de prouvé (mesuré, fixe). Portable : pas mesuré.
- **Même résultat ?** Images à soleil haut **et** bas : ombres longues coupées, ombre qui saute au changement de niveau.

### 5. Effets d'écran : couper le groupe entier, pas un seul
- **À savoir** : SSAO, SSIL, SSR ou SDFGI, un seul allumé suffit pour que le prépassage écrive aussi normales et rugosité. Une matière qui lit les normales de l'écran aussi (code). VoxelGI ajoute son propre prépassage.
- **Faire** : dans le palier « léger », tout couper ensemble. Compenser par une ombre de coin peinte dans les sommets.
- **Gain** : un par un, sur une vue à 3,1 ms : sans SSR 2,6, sans SSAO 2,6, sans SSIL 3,6, ce qui montre surtout le bruit (mesuré, fixe). Les quatre ensemble : pas mesuré.
- **Même résultat ?** Non, l'image change : c'est un choix à montrer avant / après.

### 6. Moins d'appels : regrouper
- **MultiMesh** par zone de quelques dizaines de mètres : il est dessiné ou caché en entier (documenté). Remplir d'un coup avec `MultiMesh.buffer` plutôt qu'objet par objet : le tableau part en un envoi (code). Donner `custom_aabb` évite un calcul (code). Une erreur d'ordre dans le tableau rend les objets invisibles ou étirés.
- **Lots d'un ou deux objets** : les fondre dans un maillage commun de même matière à la fabrication, ou les faire disparaître plus tôt. Chez nous un tiers des lots (11 sur 34 par carreau, compté) ; gain en temps non mesuré. Ne pas fondre ce qui se ramasse ou se casse.
- **Peu de matières, partagées** : les différences passent par la couleur, les données d'instance ou `set_instance_shader_parameter`, pas par une copie de matière. Vérifier qu'aucune n'est dupliquée en boucle.
- **Même résultat ?** Compter les objets affichés avant et après, puis comparer les images.

### 7. Ombres moins chères à qualité proche
- **Maillage d'ombre** : l'import des scènes en crée un (`meshes/create_shadow_meshes`), le code non. `maillage_ombre.gd` le fabrique : mêmes triangles, positions fusionnées. Il ne sert que si la matière garde l'ombre commune du moteur (piste 8). 3,3 fois moins de sommets sur nos modèles (compté) ; gain en temps non mesuré, le nombre de triangles ne change pas. Lent en GDScript (90 000 sommets : 20 à 28 ms, mesuré) : à faire à la fabrication. Contrôle : `maillage_ombre_controle.gd`.
- **Découpes du soleil** : comparer `SHADOW_PARALLEL_4_SPLITS` et `SHADOW_PARALLEL_2_SPLITS` chez soi. Un objet présent dans les quatre est dessiné cinq fois en tout, image comprise (documenté). La 4.7 trie mieux chaque découpe, au prix de plus de processeur (rapporté par l'auteur, godot PR 114678, sans banc) : les vieux conseils sont à remesurer. Pas mesuré chez nous.
- `directional_shadow_blend_splits` coûte : le laisser à `false`, sa valeur par défaut, si la couture ne se voit pas (documenté).
- `light_angular_distance` au-dessus de 0 sur le soleil : cher (documenté), et chez nous la lumière traversait un couloir fermé à soleil bas, même à 0,1. À 0, valeur identique à soleil éteint au centre de 5 passages (mesuré). Adoucir avec `shadow_blur`.
- Lampes : peu de vraies lampes qui suivent le joueur, les autres en matière lumineuse. `distance_fade_enabled` sur chacune ; éteindre en douceur avant de déplacer. Une ombre de projecteur coûte bien moins qu'une ombre de lampe ronde (documenté). Torche avec ombre : +0,3 à 0,9 ms (mesuré, carte non notée). `AreaLight3D` : une seule visible alourdit tous les objets affichés (documenté).

### 8. Shaders : rester sur le chemin rapide
- **À éviter dans la matière commune** : `discard`, découpe alpha, écriture de `VERTEX` ou `POSITION`, coordonnées monde, faces arrière visibles. Un seul de ces points fait perdre la matière d'ombre partagée (code). Mettre les trous dans une variante posée sur les seuls objets concernés.
- Un bruit coûteux dans la rugosité est recalculé par le prépassage quand un effet de la piste 5 est allumé (déduit du code).
- **Mesurer** : remplacer la matière par une couleur unie sur la même vue. Gain non mesuré matière par matière.
- **Hasard** : `fract(sin(dot(…)) * 43758.5)` a donné des motifs différents sur NVIDIA et sur AMD (mesuré, nuages cassés sur l'une des deux). Faire le hasard en nombres entiers, et regarder tout rendu une fois sur chaque marque de carte.

### 9. Moins de pixels
- **Échelle** : `Viewport.scaling_3d_mode` et `scaling_3d_scale`. L'échelle vaut par côté : 0,5 = un quart des pixels. Coût croissant : bilinéaire, FSR 1, FSR 2. FSR 1 va avec MSAA ou TAA ; FSR 2 a son propre anticrénelage (documenté). Resserrer aussi les distances de détail, sinon les triangles restent. Gain non mesuré isolément.
- **Anticrénelage** : MSAA adoucit les arêtes, pas ce que dessine un shader : y effacer les motifs fins avec `fwidth`. MSAA coupé : 3,1 → 2,5 ms sur une vue intérieure, à peine plus que le bruit (mesuré, fixe).
- **Transparence** : rare et petite. Chaque couche est repayée, triée du fond vers l'avant (documenté). Vitre opaque avec reflet peint au loin. Mesurer le pire cas : la caméra dans la fumée.
- **Même résultat ?** Une séquence en mouvement : c'est là que les arêtes fourmillent.

### 10. Lumière et brouillard
- Lumière globale précalculée plutôt que SDFGI ou VoxelGI quand les murs ne bougent pas. Notre lumière de jour en petits volumes 3D : +0,3 ms (mesuré, carte non notée). SDFGI pas essayé. Limite : un mur cassé ne change pas la lumière.
- Brouillard simple d'abord : il cache aussi la limite du monde. Volumétrique : baisser `volume_size` et `volume_depth` (dans `rendering/environment/volumetric_fog/`) allège ; raccourcir `volumetric_fog_length` améliore la qualité mais n'allège rien (documenté).
- Textures : compression vidéo pour les images posées sur la 3D, pas pour du dessin au pixel (documenté). Sans effet si vos matières sont calculées.

### 11. À-coups en se déplaçant : envoyer par petites doses
- **Faire** : lire et décoder dans une tâche, poser avec un budget en microsecondes (`Time.get_ticks_usec()`), vérifié après **chaque** lot, volume, sol ou cacheur, pas après un carreau entier. Garder l'ancien niveau affiché jusqu'à la fin. Ne pas créer de ressources de carte depuis plusieurs tâches (documenté).
- **Constat** : pour un budget de 2,5 ms, la pose d'un carreau entier prenait 3,2 à 7,5 ms (mesuré, fixe). Gain du découpage : pas encore mesuré.
- **Même résultat ?** Même trajet à vitesse fixe : pire image et 99 %, puis aucun trou visible.

### 12. L'image d'essai, du moins cher au plus cher
0. Une mesure suffit : `--headless`.
1. Voir un geste, chercher un trou : `--resolution 640x360` et `profil_essai.gd` (ni ombre, ni effet, fond uni). À poser avant de charger le monde.
2. Juger l'aspect : vrais réglages, quelques images.
3. Juger la fluidité : réglages complets, vraie définition, machine seule.
- Ne dessiner que les images voulues : `--disable-render-loop` ou `RenderingServer.render_loop_enabled = false`, puis `RenderingServer.force_draw()`.
- `profil_essai.gd` a été contrôlé sans fenêtre : réglages bien posés. L'image elle-même n'a pas été vérifiée, ni le temps gagné.
- **Jamais** de conclusion sur la beauté ou la fluidité aux niveaux 0 et 1. Sans ombre, un objet qui flotte se voit moins.

## Sources
Documentation 4.7 (docs.godotengine.org/en/4.7, CC BY 3.0) : gpu_optimization, optimizing_3d_performance, using_multimesh, occlusion_culling, visibility_ranges, mesh_lod, lights_and_shadows, resolution_scaling, volumetric_fog, thread_safe_apis. Code 4.7.2 (github.com/godotengine/godot, MIT) : render_forward_clustered.cpp, scene_shader_forward_clustered.h, renderer_scene_cull.cpp, mesh_storage.cpp. Noms et valeurs par défaut relus avec `--doctool` et `--help` de la 4.7.2.
