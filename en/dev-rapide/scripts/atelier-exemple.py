# Exemple pour atelier-objet.py : une caisse à outils, trois couleurs et un accent. Ne se lance pas seule :
#   python3 atelier-objet.py atelier-exemple.py --etape 1      puis 2, puis 3
from atelier import *

ROUGE, ACIER, SOMBRE, LAITON = "#b3362b", "#9aa0a3", "#2f3133", "#d2a23c"

# 1. Masses : la taille réelle et la silhouette, rien d'autre
boite(-24, 24, 0, 16, -11, 11, ROUGE)                       # bac
boite(-24, 24, 16, 20, -11, 11, ROUGE)                      # couvercle
if ETAPE == 1:
    boite(-12, 12, 20, 28, -2, 2, SOMBRE)                   # poignée, encore pleine

# 2. Volumes : ce qui s'ouvre, ce qui se prend
if ETAPE >= 2:
    boite(-24, 24, 15, 16, -11, 11, SOMBRE)                 # joint entre bac et couvercle
    boite(-21, 21, 20, 22, -8, 8, ROUGE)                    # dessus bombé
    for x in (-12, 12): boite(x - 2, x + 2, 22, 26, -2, 2, ACIER)
    tube([(-12, 26, 0), (-10, 29, 0), (10, 29, 0), (12, 26, 0)], 1.6, SOMBRE)
    for x in (-14, 14): boite(x - 2, x + 2, 11, 19, 11, 13, ACIER)     # deux fermoirs

# 3. Détails : seulement ce qui sert ou raconte un usage
if ETAPE >= 3:
    for x in (-14, 14):
        boite(x - 1, x + 1, 12, 14, 13, 14, LAITON)         # verrou
        cylindre("z", x, 18, 1, 13, 14, SOMBRE)             # axe du fermoir
    for x in (-24, 23):
        for z in (-11, 10): boite(x, x + 1, 0, 15, z, z + 1, ACIER)    # cornières
    for x0, x1, y in ((-20, -13, 1), (4, 9, 2), (15, 21, 1)):
        boite(x0, x1, 0, y, 10, 11, ACIER)                  # peinture partie là où la caisse frotte
    boite(-8, 8, 5, 10, 11, 12, SOMBRE); boite(-7, 7, 6, 9, 11, 12, ACIER)   # porte-étiquette
