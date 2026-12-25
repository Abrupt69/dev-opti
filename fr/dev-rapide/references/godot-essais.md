# Godot 4.7 : des essais courts qui disent vrai

Fiche pour lancer, juger et regrouper des essais d'un projet Godot sans ouvrir l'éditeur.
Origine des chiffres : **mesuré** = chez nous, le 24/12/2026, Godot 4.7.2 sous Linux. « Portable » = processeur mobile à 6 cœurs ; « fixe » = processeur de bureau à 4 cœurs. **Documenté** = documentation officielle 4.7. **Code** = lu dans le code 4.7.2. **Rapporté** = dit par d'autres. Les outils Godot sont dans `scripts/godot/`, les outils généraux dans `scripts/`.

## Par où commencer

| Symptôme | Mesurer | Faire |
|---|---|---|
| Essai « bon » alors que rien n'a marché | code rendu, ligne de fin, erreurs | piste 1 |
| Essai sans image très long, processeur au repos | `time` : « user » bien plus petit que « real » | piste 3 |
| Script cassé découvert tard | un seul démarrage pour tous les scripts | piste 2 |
| Six essais, six démarrages | temps d'ouverture contre temps utile | piste 4 |
| On sait que c'est lent, pas quelle fonction | `profil.py` | piste 5 |
| « 80 images par seconde » et ça saccade | 99 % et pire image | piste 5 |
| Le même essai ne dit pas deux fois la même chose | ce qui dépend de l'horloge ou du hasard | piste 6 |
| Deux essais ensemble se faussent | le dossier de sauvegardes | piste 7 |
| Godot ne se ferme pas | la ligne de fin est-elle là ? | piste 8 |

## La commande de base
```bash
env -u DISPLAY -u WAYLAND_DISPLAY XDG_DATA_HOME="$DOSSIER_NEUF" \
  timeout 60 godot --headless --fixed-fps 60 --path PROJET -s res://essais/mon_essai.gd -- mes options
```
- `--headless` coupe l'image et le son. Retirer `DISPLAY` et `WAYLAND_DISPLAY` évite la boîte d'alerte que Godot peut ouvrir même ainsi, par exemple sans scène principale.
- `-s` attend un script qui hérite de `SceneTree` ou `MainLoop`. Vos options passent après `--` et se lisent avec `OS.get_cmdline_user_args()`.
- Avec une file d'attente, `timeout` se met **après** la file, sinon l'attente mange le temps de l'essai.

## Les pistes, de la plus rentable à la moins rentable

### 1. Le code rendu ne suffit pas
Ce que rend vraiment la 4.7.2 (mesuré, fixe) :

| Cas | Code rendu |
|---|---|
| Script `-s` illisible ou absent, projet absent, scène absente, pas de scène principale | 1 |
| `push_error` puis `quit()` | **0** |
| Scène dont le script est cassé, avec `--quit-after` | **0** |
| Erreur pendant `_ready` d'une scène, avec `--quit-after` | **0** |
| `class_name` inconnu sur une copie jamais importée | **0** |
| `--import` d'un projet aux scripts cassés, sans une ligne d'erreur | **0** |
| Erreur ou `assert` faux dans `_init` d'un script `-s`, avant `quit()` | **ne finit jamais** (124 par `timeout`) |

- **Faire** : l'essai écrit une ligne de fin choisie (`FINI`), appelle `quit(1)` s'il a raté, et il n'est bon que si trois choses sont vraies : code 0, ligne présente, aucun `ERROR` dans la sortie (le mot couvre aussi `SCRIPT ERROR`).
- Les outils généraux le font : `plusieurs.py --duree 60 --attendu FINI --interdit ERROR -- "commande 1" "commande 2"`, ou `deja-bon.py` avec les mêmes options. Essayé sur quatre petits cas : le bon passe, `push_error`, la fin absente et le blocage sont refusés (mesuré).
- Un essai qui affiche une erreur attendue la filtre lui-même. Ne pas retirer `--interdit`.
- **Vérifier l'essai** : casser une chose exprès, le voir rater, la remettre.

### 2. Contrôler tous les scripts en un démarrage
```bash
cd PROJET && godot --headless --path . -s /chemin/duree_scripts.gd -- \
  $(find . -name '*.gd' -not -path './.godot/*' | sed 's|^\./|res://|')
```
- Rend 1 et écrit `RATÉ` à la fin de la ligne de chaque script qui ne se compile pas (mesuré : 2 cassés trouvés sur 10). Les noms avec espace demandent une autre boucle. Sur une copie neuve, faire `--import` d'abord.
- `--check-only -s un_script.gd` fait la même chose pour un seul, un démarrage chacun. Aucun des deux ne voit une erreur qui n'arrive qu'à l'exécution (mesuré).

### 3. Supprimer le sommeil caché des essais sans image
- **À savoir** : sans fenêtre, Godot dort 6,9 ms par image, même mode économe éteint (code). Mesuré sur les deux machines : 6,900 ms par image vide, 0,005 ms sans ce sommeil.
- **Faire** : `--fixed-fps 60`, ou `OS.low_processor_usage_mode_sleep_usec = 0` au début de l'essai si l'horloge réelle doit rester.
- **Gain** : 10 000 images, environ 69 s en moins (calculé).
- **Risque** : avec `--fixed-fps`, le temps du jeu n'est plus celui de la montre. Un essai qui lit `Time.get_ticks_msec()` change de sens. Jamais pour mesurer une fluidité.
- **Même résultat ?** Mêmes lignes de contrôle avec et sans, sur le même nombre d'images.

### 4. Une ouverture pour plusieurs essais
- **Du moins cher au plus cher** : sans ouvrir Godot ; un décor vide fabriqué en mémoire avec le seul objet essayé ; un morceau du monde ; le monde sans ses mailles ; le monde entier, une fois avant de livrer. Gains de chargement : [godot-ouverture.md](godot-ouverture.md), piste 2.
- **Série** : remettre portes, objets, réglages, touches et graine de hasard entre deux essais. Gain rapporté par nos journaux : six essais en 52 s contre 220 s séparément, mais les options n'étaient peut-être pas les mêmes et le sommeil y compte : pas prouvé.
- **Même résultat ?** Le même essai joué au début, à la fin de la série, puis seul : trois réponses identiques. Au moindre doute, l'essai seul fait foi.
- **Jeu laissé ouvert entre les essais** : gagne au plus le temps d'ouverture, pas encore mesuré. Le remplacer dès qu'un script change, à la première erreur, ou à 1,3 fois son meilleur temps. Un réglage retenu se revérifie dans un jeu neuf.
- **Un décor vide cache les défauts du décor** (mur proche, escalier, autres corps) : repasser une fois au vrai endroit.

### 5. Trouver la fonction qui coûte, sans l'éditeur
- **`profil.py`** joue le rôle de l'éditeur sur 127.0.0.1 : temps propre par fonction, médiane, 95 et 99 %, et ce qui a coûté dans la pire image.
```bash
python3 profil.py --json avant.json -- timeout 60 godot --headless --fixed-fps 60 --path PROJET --quit-after 1200
python3 profil.py --avant avant.json --natif -- (la même commande, après la correction)
```
- Garder `--fixed-fps 60` : sans lui, la moitié des images n'a pas de pas de physique et la médiane tombe à 0,01 ms au lieu de 13,2 (mesuré, fixe, foule de 60). Une ouverture lente se profile avec `--sauter 0` : les 60 premières images sont ignorées sinon.
- Essai : une attente de 20 ms cachée une image sur soixante, noyée dans une médiane à 1,5 ms ; le script nomme la bonne fonction, puis `OS.delay_msec` avec `--natif` (mesuré, fixe). Essayé sur de petits projets seulement ; lié au protocole de la 4.7.2.
- **Sans outil** : `godot -d --profiling …  </dev/null` écrit une image par seconde ; `--profiling` seul n'écrit rien (mesuré). Un à-coup y passe souvent inaperçu. Ajouter `--ignore-error-breaks` : une erreur de script ouvre sinon l'invite du débogueur ; avec `-s` et l'entrée fermée, le moteur a planté (code 134, mesuré).
- Le profileur ralentit le jeu : il dit **qui** coûte, jamais combien d'images par seconde. Une fonction coupée par `await` s'y lit mal.
- **Fluidité** : `mesure_images.gd`, avec image, sans `--fixed-fps`, machine seule. Juger sur le 99 % et la pire image. `TIME_PROCESS` est la pire image de la seconde, pas une moyenne (code, et mesuré : voir [godot-foule-physique.md](godot-foule-physique.md)).
- **Budget** : 16,7 ms à 60 images par seconde. Donner une part à chaque système et ne corriger que celui qui dépasse. Une image de 60 ms ne devient pas fluide en gagnant 8 ms sur un petit poste.
- Plus bas que les scripts (Tracy, Perfetto, symboles du moteur) : il faut recompiler Godot. Dernier recours, pas essayé.

### 6. Le même essai, la même réponse
- Compter en images ou en gestes, jamais « tant que moins de 15 s » : une machine chargée contrôle moins et dit quand même « bon ». La limite de temps est un secours, l'atteindre est un échec.
- `seed(…)` au début, `--fixed-fps` pour un pas constant. Relire la valeur d'un réglage **dans le jeu qui tourne**, pas dans un fichier : un autre script peut la changer.
- Un essai ne juge pas une fonction avec elle-même : la mesure des murs ne passe pas par la fonction qui repousse des murs.
- **Accélérer une fonction** : deux copies, toutes les réponses comparées au bit près sur beaucoup d'endroits, puis des fautes remises une par une. Exemple : deux explorations passées de 73,3 à 5,1 s et de 37,0 à 3,2 s, fichiers produits identiques ; à part, le pas de marche en GDScript, 2 442 440 réponses identiques ; six fautes sur six vues (mesuré, portable).

### 7. Plusieurs Godot à la fois
- **Un dossier de sauvegardes par lancement** : sous Linux, `XDG_DATA_HOME` déplace `user://` (mesuré). Sans cela, deux jeux écrivent dans les mêmes fichiers. Autres systèmes : pas vérifié. Liste pour `plusieurs.py`, une ligne par essai :
```
saut :: XDG_DATA_HOME="$ESSAI_DOSSIER" timeout 60 godot --headless --fixed-fps 60 --path . -s res://essais/saut.gd
```
- **Un passage « bon » ne prouve pas qu'ils ne se gênent pas.** Cinq essais dont deux écrivaient la même sauvegarde : 5 bons sur 5, par chance d'horaire. Les deux seuls, ensemble : un raté, deux fois sur deux. Un dossier chacun : 2 bons (mesuré, fixe). Lancer ensemble, exprès, ceux qui écrivent au même endroit.
- Ne pas importer à deux dans le même projet : une copie chacun, avec son dossier `.godot`.
- Un seul rendu avec image à la fois ; une mesure de fluidité toujours seule. `file-places.py` et `plusieurs.py` gèrent places, mémoire et ordre (les plus longs d'abord). Une série ne finit pas avant son essai le plus long : le couper en parts.
- Un très petit essai ne devrait pas attendre derrière de longs travaux : lui donner sa place. L'un des nôtres, d'une minute au plus, a attendu une vingtaine de minutes (mesuré, une nuit chargée).

### 8. Godot qui reste accroché en se fermant
- Avec une vraie image sous Wayland, Godot est resté bloqué à la fermeture 6 fois sur 12 avec de grosses mailles relues du disque, 0 sur 9 sans elles, 0 sur 8 sous X11, 2 sur 20 pour un projet vide (mesuré, matériel non noté). Cause inconnue.
- **Faire** : écrire la ligne de fin **avant** `quit()`, garder un `timeout`, et noter à part « bon mais mal fermé ». Ne pas le compter comme bon en silence.

### 9. Ne rejouer que ce qui a changé, et suivre dans le temps
- `deja-bon.py` avec `--dep` sur les scripts, les données et `project.godot`. `XDG_DATA_HOME` se met **avant** `deja-bon.py` : placé après `--`, il change à chaque lancement et tout est rejoué à chaque fois (mesuré). Modèle, pour une liste de `plusieurs.py`, seul à fournir `ESSAI_DOSSIER` ; lancé à la main, mettre un dossier neuf à la place, sinon la variable est vide :
```bash
XDG_DATA_HOME="$ESSAI_DOSSIER" python3 deja-bon.py saut --dep jeu --dep essais --dep project.godot --attendu FINI --interdit ERROR \
  -- timeout 60 godot --headless --fixed-fps 60 --path . -s res://essais/saut.gd
```
- Compléter : ajouter la version de Godot à la commande ou aux dépendances. Relever tout seul les fichiers ouverts par un essai : pas fait, `FileAccess` échapperait sans doute à un relevé par le journal. Tout rejouer avant de livrer. Jamais pour une fluidité.
- Un petit parcours fixe (une rue, un intérieur, une foule), même machine, résultat daté avec médiane et 99 % : `MesureImages.garde` écrit le JSON. N'alerter que si l'écart dépasse celui de trois passages identiques. Le dépôt godot-benchmarks (MIT) suit la même idée.
- Avant / après : trois passages alternés au moins, `avant-apres.py`. Un gain plus petit que l'écart est du bruit. Pour comparer deux façons de lancer une série, ne garder que les lignes de contrôle, triées ; ici `BON`, à remplacer par les vôtres :
```bash
--prepare "rm -rf J" --apres "python3 plusieurs.py --journaux J LISTE.txt >/dev/null && cat J/passage-*/*.log | grep '^BON' | sort"
```

## Les outils de `scripts/godot/`
Tous ont tourné avec la 4.7.2 sous Linux, sans image (`six_vues.gd` aussi avec image). Un fichier `.gd` qui porte un `class_name`, copié dans un projet, demande un `--import` ou un `preload`.

| Outil | Sert à | Limite |
|---|---|---|
| `profil.py` | fonction GDScript la plus chère, pire image expliquée | protocole de la 4.7.2 ; ne voit pas la carte graphique |
| `duree_scripts.gd` | temps de compilation, scripts cassés | sans exécution |
| `banc_jolt.gd` | plancher de la physique seule | sol vide, boîtes, pas de contact entre corps |
| `mesure_images.gd` | médiane, 99 %, pire image, carte, triangles, pipelines | colonnes « carte », triangles et pipelines jamais vues avec une vraie image |
| `six_vues.gd` | la même prise filmée par six caméras, côte à côte, pour trouver les défauts : [plusieurs-cameras.md](plusieurs-cameras.md) | six fois plus à dessiner ; personnages à mettre dans le groupe « vues » |
| `en_direct.gd` | dans le jeu : boîte de dialogue, rechargement des scripts et shaders, retour arrière. `load("…/en_direct.gd").pour(self)` dans la scène de départ, éteint sans `--en-direct=<dossier>` | essayé dans un vrai jeu ; ni textures, ni sons, ni programme exporté |
| `essai_en_direct.gd` | modèle : changer un script et un shader pendant que ça tourne ([en-direct.md](en-direct.md)) | écrit dans `mort.gd` et `lum.gdshader`, à fournir ; mini-projet seulement |
| `profil_essai.gd` | image réduite pour les essais | aspect et temps gagné pas vérifiés à l'écran |
| `maillage_ombre.gd` et `maillage_ombre_controle.gd` | maillage d'ombre pour les modèles faits par le code | gain sur la carte non mesuré |

## Sources
Documentation 4.7 (docs.godotengine.org/en/4.7, CC BY 3.0) : command_line_tutorial, general_optimization. Code 4.7.2 (github.com/godotengine/godot, MIT) : main.cpp, os.cpp. Idées de méthode : Aureliolo/gdharness (MIT), gamedev-skills/awesome-gamedev-agent-skills (Apache-2.0), google/benchmark (Apache-2.0). Options relues avec `--help` de la 4.7.2.
