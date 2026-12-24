# dev-rapide

*[English](README.md)* · **[Les preuves : ce qu'on a vérifié, comment, et ce qui a raté](PREUVES.md)**

Un skill pour [Claude Code](https://code.claude.com/docs) qui raccourcit la boucle « je modifie, j'essaie, je recommence », sans rien contrôler de moins. Il vient d'un gros jeu Godot en cubes, où les agents passaient leur temps à attendre.

## À quoi ça sert
- **Mesurer** où part le temps avant de toucher à quoi que ce soit.
- **Choisir** quoi corriger selon la mesure : démarrage trop long, essais rejoués pour rien, tout chargé pour tester une chose, un seul essai à la fois, attente sans rien faire, série complète après chaque retouche.
- **Prouver** le gain : passages alternés, même résultat, une faute remise exprès qui doit être vue.
- **S'arrêter** quand il n'y a plus rien à gagner, et le dire.

## Pour qui
- Les développeurs de jeux, surtout avec Godot 4.7 : quatre fiches (ouverture, graphismes, foule et physique, essais) et une fiche pour modéliser du grossier vers le détail.
- Les autres projets : la méthode et les scripts généraux ne dépendent d'aucun moteur. Nous ne les avons éprouvés que sur du jeu et sur de petits projets fabriqués exprès.

## Installer
Télécharger ce dépôt, ouvrir un terminal dans son dossier, puis :
```bash
mkdir -p ~/.claude/skills
cp -r fr/dev-rapide ~/.claude/skills/
python3 ~/.claude/skills/dev-rapide/scripts/verifie.py
```
La troisième ligne contrôle les outils sur votre machine, en une minute environ. La version anglaise est dans `en/dev-rapide` : prendre l'une ou l'autre, elles portent le même nom. Les scripts affichent leurs messages en français dans les deux.

Ensuite, dans Claude Code : `/dev-rapide`, ou simplement « les essais sont trop longs ».

## Les outils
Ils marchent aussi sans Claude, depuis `fr/dev-rapide/scripts/`. Python 3.8 ou plus, sous Linux. `--help` donne les options.

| Outil | À quoi il sert | Exemple |
|---|---|---|
| `ou-passe-le-temps.py` | Où part le temps, d'après les transcriptions des agents ou une liste de durées | `python3 ou-passe-le-temps.py DOSSIER_DE_TRANSCRIPTIONS --depuis 24` |
| `deja-bon.py` | Ne rejoue pas un essai réussi dont rien n'a changé | `python3 deja-bon.py calcul --dep src --attendu FINI -- python3 essais/calcul.py` |
| `file-places.py` | File d'attente à plusieurs places, selon la mémoire libre | `python3 file-places.py --places 2 --duree 60 -- python3 essais/calcul.py` |
| `plusieurs.py` | Plusieurs essais à la fois, un code d'erreur juste | `python3 plusieurs.py -j 3 --attendu FINI -- "python3 essais/a.py" "python3 essais/b.py"` |
| `avant-apres.py` | Dit si l'accélération est réelle et si le résultat est resté le même | `python3 avant-apres.py --avant "python3 ancien.py" --apres "python3 nouveau.py" --sortie-identique` |
| `verifie.py` | Contrôle les cinq outils ci-dessus | `python3 verifie.py` |
| `atelier-objet.py` | Dessine un objet en cubes sous quatre angles, sans moteur de jeu. Demande NumPy et Pillow | `python3 atelier-objet.py atelier-exemple.py --etape 1` |

Pour Godot, dans `scripts/godot/`. Essayés avec la 4.7.2, sans image.

| Outil | À quoi il sert | Exemple |
|---|---|---|
| `profil.py` | La fonction GDScript la plus chère, et ce qui a fait la pire image | `python3 profil.py -- timeout 60 godot --headless --path PROJET --quit-after 1200` |
| `duree_scripts.gd` | Le temps de compilation des scripts, et ceux qui sont cassés | `godot --headless --path PROJET -s /chemin/duree_scripts.gd -- res://main.gd` |
| `banc_jolt.gd` | Le coût de la physique seule | `godot --headless --fixed-fps 60 --path PROJET -s /chemin/banc_jolt.gd -- corps=30` |
| `mesure_images.gd` | Médiane, 99 % et pire image | `var r = await mesure.releve(10.0, "rue")` |
| `profil_essai.gd` | Image réduite pour les essais | `ProfilEssai.pose(get_viewport(), environnement, soleil)` |
| `maillage_ombre.gd` | Maillage d'ombre pour les modèles faits par le code | `MaillageOmbre.pose(maille)` |
| `maillage_ombre_controle.gd` | Contrôle le précédent | `godot --headless --path PROJET -s res://maillage_ombre_controle.gd` |

## Notre avant / après
Mesuré par nous, le 24/12/2026, sur un jeu Godot 4.7.2 qui charge toute une ville. Portable : 6 cœurs, carte graphique mobile de milieu de gamme. Fixe : 4 cœurs, carte de bureau rapide. Médiane de trois passages, sauf mention. Chaque chiffre a été mesuré par son auteur sur sa partie, avant de tout réunir : la page sera mise à jour à la fin du développement du jeu, avec le gain réel.

| Quoi | Avant | Après | Machine |
|---|---|---|---|
| Ouvrir la ville pour un essai sans image, volumes gardés sur disque | 13,2 s | 3,2 s | portable |
| Même chose, en ne chargeant qu'un morceau de ville sans ce qui ne sert qu'à l'œil | 14,3 s | 0,96 s | portable |
| Le plus court essai du joueur : ville entière, puis décor vide | 16,4 s | 3,3 s | portable |
| Trois essais de la ville : trois ouvertures, puis une seule, allégée | 62,7 s | 11,1 s | fixe |
| 13 essais courants du jeu, somme de leurs durées, trois à la fois des deux côtés (un passage) | 298 s | 173 s | portable |
| Un banc d'essai de porte, village puis décor vide : **aucun gain** | 13,9 s | 14,0 s | portable |

Ce sont des temps d'essai, pas des images par seconde : nous n'avons pas mesuré la fluidité du jeu à l'écran. Vos chiffres seront différents. Le récit complet, avec les ratés, est dans [EXPERIENCE.md](EXPERIENCE.md).

## Limites
- Essayé sous Linux seulement. macOS : pas essayé. Windows : passer par WSL.
- Les fiches Godot visent la 4.7. La 4.8 est sortie le 10/12/2026 : rien n'y a été vérifié.
- `profil.py` lit le protocole interne de Godot 4.7.2. Il peut casser à la version suivante.
- Plusieurs pistes graphiques n'ont pas de gain mesuré chez nous. Les fiches le disent à chaque fois.
- Le classement de `ou-passe-le-temps.py` se fait par mots-clés : il est approximatif. Sa sortie montre des commandes : la relire avant de la partager.
- Un essai allégé ne voit pas tout. L'essai complet, dans le vrai jeu, reste obligatoire avant de livrer.

Dans les fiches, **mesuré** veut dire chez nous, **documenté** dans une documentation officielle, **rapporté** dit par quelqu'un d'autre.

## Sources
Rien n'est recopié : les idées sont refaites à notre façon et chaque fiche nomme ses pages. Licences et dernières versions lues dans les dépôts le 24/12/2026.

| Source | Ce qu'on y a pris | Licence | Version |
|---|---|---|---|
| [Godot](https://github.com/godotengine/godot) | Lecture du code du moteur | MIT | 4.7.2, celle de nos essais ; dernière : 4.8 |
| [Documentation de Godot](https://docs.godotengine.org/en/4.7/) | Réglages, limites, conseils | CC BY 3.0 | 4.7 |
| [godot-benchmarks](https://github.com/godotengine/godot-benchmarks) | Suivre les mesures dans le temps | MIT | pas de version publiée |
| [gdharness](https://github.com/Aureliolo/gdharness) | Longs essais d'abord, jeu ouvert remplacé quand il ralentit | MIT | 1.4.60 |
| [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Essais sans image | Apache-2.0 | 3.1.0 |
| [Hill-Climb](https://github.com/Bil0000/Hill-Climb) | Ne garder une étape que si la mesure est meilleure | MIT | 1.1.0 |
| [Google Benchmark](https://github.com/google/benchmark) | Mélanger les passages pour réduire l'écart | Apache-2.0 | 1.10.0 |
| [Godot Jolt](https://github.com/godot-jolt/godot-jolt) | Un retour d'utilisateur sur les corps à beaucoup de formes | MIT | 0.16.0 |
| [Documentation d'Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/designer-01-project-setup-and-level-blockout-in-unreal-engine), [80 Level](https://80.lv/articles/building-weapons-and-props-for-games), [GDC Vault](https://www.gdcvault.com/play/1022141/) | Ébauche avant détail ; foule nombreuse | tous droits réservés, seulement cités | pages lues le 24/12/2026 |

## Licence
[MIT](LICENSE).
