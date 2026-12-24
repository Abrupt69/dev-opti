# Les preuves

*[English](PROOF.md)*

Ce qu'on a vérifié, comment, et ce qui a raté. Tout vient d'un vrai jeu Godot 4.7.2 en cubes, qui charge une ville entière. Le récit complet est dans [EXPERIENCE.md](EXPERIENCE.md).

## 1. Refaites-le chez vous
Les outils se contrôlent eux-mêmes, sans Godot et sans Claude, en une à deux minutes :
```bash
python3 fr/dev-rapide/scripts/verifie.py
```
Chez nous, le 24/12/2026 : **121 contrôles bons, 0 raté**. On n'y teste pas seulement ce qui marche. On y coupe des commandes en route, on remplit le disque, on compare vingt fois deux commandes identiques pour voir si l'outil invente un gain. Extrait :
```text
bon  file : l'attente ne compte pas dans --duree
bon  plusieurs : erreur cachée par un tube, vue
bon  avant-apres : plus rapide mais faux, refusé
bon  avant-apres : 20 fois deux commandes identiques, presque aucun faux gain (1 toléré)
121 bons, 0 ratés
```

## 2. Le temps gagné
![Avant et après pour six essais. Cinq prennent de 1,7 à 15 fois moins de temps, le sixième ne gagne rien.](images/avant-apres.svg)

Mesuré par l'auteur de chaque partie, avant de tout réunir ; les 13 essais courants, eux, sur la version réunie, en un seul passage. Mise à jour prévue à la fin du développement du jeu, avec le gain réel. Le dernier n'a rien gagné, et on l'a laissé. Les conditions et les autres essais sans gain sont dans [EXPERIENCE.md](EXPERIENCE.md).

## 3. Le jeu donne-t-il toujours les mêmes réponses ?
Une seconde machine a rejoué les essais du jeu, sur une copie neuve, avec l'ancienne et la nouvelle version.

| Ce qu'on a rejoué | Résultat |
|---|---|
| Poser, reposer, puis retirer l'accélération | les 25 fichiers écrits reviennent à l'octet près |
| 12 essais courants, comparés ligne à ligne | mêmes réponses, hors temps de calcul et contrôles ajoutés |
| Un essai dont la console affichait 24 erreurs de script | 0 erreur après correction |
| Un même lot d'essais dans le décor vide, deux fois | mêmes chiffres |
| Toutes les rues, en 16 parts | 16 bonnes |
| Tous les immeubles, montés à pied, en 16 parts | 11 bonnes, 5 avec un raté |
| Ces 5 parts sur l'ancienne version | **mêmes ratés, mêmes lignes** : ce sont des défauts du jeu |

Il reste donc des ratés dans notre jeu, et on les montre. L'accélération ne les a pas créés, elle a permis de les trouver plus vite : immeubles et rues demandaient 29 minutes l'un après l'autre, et 11 minutes à trois essais à la fois.

## 4. Les essais voient-ils vraiment les fautes ?
Un essai qui dit toujours « bon » ne vaut rien. On a donc cassé le jeu exprès, une faute à la fois, chacune dans sa copie.

| Faute remise exprès | Vue ? | Ce que l'essai a dit |
|---|---|---|
| On ne se retient plus au bord d'un toit | oui | la prise au bord n'est plus proposée |
| L'essai rapide des cours d'immeubles charge la ville dans un autre ordre (vrai défaut de l'option, trouvé à la relecture) | **non, 7 fois sur 8** | « tout est bon » ; corrigé, puis vu 4 fois sur 4 |
| Le sol des appuis est 10 % trop bas | oui | 6 contrôles ratés |
| Une touche réservée ne l'est plus | oui | le contrôle des touches rate |
| Les murs ne repoussent plus le corps | oui | 49 pas dans la matière à un endroit, 52 à un autre |
| La plus haute marche possible passe de 32 à 10 cm | oui | bloqué dans l'escalier |
| Une porte fermée laisse passer | **non, au premier essai** | tout était « bon » |

La dernière ligne est la plus utile : **aucun essai ne contrôlait qu'une porte fermée arrête le joueur.** On en a ajouté un. Porte normale, le corps s'arrête à 1,06 m pour une porte à 1,12 m. Porte faussée, il avance de 3,44 m et l'essai rate.

## 5. L'image reste-t-elle la même ?
![Trois vues dehors, avant et après : une rue de jour, la même de nuit, la ville vue du ciel. On ne voit aucune différence.](images/meme-image-dehors.jpg)

![Trois vues avant et après : un salon, un hall, une porte vue de près. On ne voit aucune différence.](images/meme-image-dedans.jpg)

Mêmes endroits, même heure, à gauche l'ancienne version, à droite la nouvelle, en 1920 × 1080. **Cinq de ces six vues sont identiques au point près.** Dans la vue du ciel, 0,002 % des points changent, de 12 niveaux sur 255 au plus.

*Crédits des vues de ville : IGN BD TOPO, Ville de Paris (ODbL), © les contributeurs d'OpenStreetMap.*

## 6. Du grossier vers le détail
![Un projecteur de chantier en trois étapes : une ébauche en gros cubes, les volumes, puis les détails.](images/grossier-puis-detail.jpg)

Le même objet à ses trois étapes : 391 cubes de 4 cm, 2 454 de 2 cm, puis 16 919 de 1 cm. On corrige les proportions quand cela ne coûte presque rien, et on ne détaille qu'ensuite.

![Six objets en cubes, chacun avec sa note.](images/six-objets.jpg)

En haut, trois objets faits du grossier vers le détail : 10, 10 et 4. En bas, trois objets faits d'un coup : 7, 5 et 4. Une seule personne a noté, sans savoir quelle méthode avait servi. Les objets sont tous différents : c'est un bon signe, pas une preuve.

## Ce que cette page ne prouve pas
- Que le jeu est plus fluide à l'écran : ce n'est pas mesuré.
- Que vous gagnerez autant : cela dépend de ce qui vous fait attendre. Commencez par le mesurer.
- Que les outils marchent partout : ils ont été essayés sous Linux seulement.
