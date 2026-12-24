#!/usr/bin/env python3
"""atelier-objet.py : dessine un objet en cubes sous quatre angles, sur une seule image, sans moteur de jeu.

  atelier-objet.py OBJET.py [--etape 1|2|3] [--cube CM] [--agent NOM] [--sortie DOSSIER] [--sans-corps]
  atelier-objet.py OBJET.json …
  atelier-objet.py atelier-exemple.py --etape 1          (l'exemple fourni, à côté de ce script)

Quatre vues : trois quarts face, trois quarts dos, de face, et à côté d'un corps de 1,76 m pour juger la taille.
Cotes en centimètres : x vers la droite, y vers le haut (y = 0 est le sol), z vers celui qui regarde de face.

OBJET.py commence par « from atelier import * » et utilise :
  boite(x0, x1, y0, y1, z0, z1, couleur)
  cylindre(axe, a, b, rayon, debut, fin, couleur)     axe "x" : a, b = y, z ; axe "y" : x, z ; axe "z" : x, y
  boule(x, y, z, rayon, couleur)
  tube([(x, y, z), (x, y, z), …], rayon, couleur)
  taille_cube(CM)                                     facultatif ; --cube passe devant
  ETAPE                                               1 masses, 2 volumes, 3 détails : « if ETAPE >= 2: … »
Couleur : "#c0392b" ou (192, 57, 43). None creuse. La pièce écrite en dernier l'emporte.
OBJET.json : {"cube": 2, "boites": [[x0, x1, y0, y1, z0, z1, "#c0392b"], …], "cubes": [[i, j, k, "#c0392b"], …]}
  « cubes » : numéros de case, chacune de la taille « cube ». C'est l'entrée pour un modèle venu d'un autre outil.

  --etape N        3 par défaut
  --cube CM        côté d'un cube. Sinon celui de l'objet, sinon 4, 2 ou 1 cm selon l'étape. Un bâtiment demande bien plus.
  --agent NOM      un sous-dossier d'images par agent : deux agents qui dessinent le même objet ne s'écrasent pas
  --sortie DOSSIER où ranger (créé s'il manque) ; sinon « images » à côté de l'objet
  --sans-corps     quatrième vue sans le corps

Rend DOSSIER/NOM/objet-etapeN.png et une ligne dans DOSSIER/NOM/journal.tsv (date, objet, étape, cube, cubes, faces,
taille, secondes). L'image du passage précédent est effacée au départ : une image présente est celle du dernier passage.
Une pièce plus fine que le cube peut disparaître : c'est dit, avec sa ligne. Une pièce à moitié perdue n'est pas signalée.
OBJET.py est un programme : il est exécuté. N'ouvrir que les siens ; un .json, lui, est seulement lu.
Ne juge ni les collisions, ni la matière, ni la lumière du jeu : l'objet se regarde aussi à sa vraie place.
Code rendu : 0 image faite ; 1 objet vide ou en erreur ; 2 mal appelé, fichier illisible ou dépendance absente.
Python 3.8 ou plus, avec NumPy et Pillow : python3 -m pip install numpy pillow. Linux ; ailleurs, pas essayé.
"""
import time; DEPART = time.perf_counter()
import argparse, json, math, os, sys, tempfile, traceback, types

if __name__ == "__main__" and not {"-h", "--help"} & set(sys.argv):
    try:
        import numpy as np
        from PIL import Image, ImageDraw
    except ImportError as e: print(f"atelier-objet : il manque {e.name}. Installer : python3 -m pip install numpy pillow", file=sys.stderr); sys.exit(2)

LIMITE = 40_000_000                                      # cases de la grille : au-delà, la mémoire d'une petite machine souffre
CORPS = [(-10, -2, 0, 84), (2, 10, 0, 84), (-18, 18, 84, 148), (-26, -19, 74, 146), (19, 26, 74, 146), (-5, 5, 148, 153), (-10, 10, 153, 176)]
VUES = [("trois quarts face", .65, .42), ("trois quarts dos", .65 + math.pi, .42), ("de face", 0, .05), ("taille", .35, .2)]


class Faute(Exception): pass


class Objet:
    """Les pièces écrites par l'auteur, gardées en centimètres ; la grille de cubes n'est faite qu'à la fin."""
    def __init__(self, fichier): self.fichier, self.pieces, self.cube, self.palette, self.rang = fichier, [], None, [None], {}

    def couleur(self, c):
        if c is None: return 0
        try:
            if isinstance(c, str) and len(c) == 7 and c[0] == "#": c = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
            c = tuple(int(v) for v in c)
            if isinstance(c, str) or len(c) != 3 or not all(0 <= v <= 255 for v in c): raise ValueError
        except (TypeError, ValueError): raise Faute(f'couleur {c!r} : écrire "#c0392b", (192, 57, 43) ou None') from None
        if c not in self.rang:
            if len(self.palette) > 65000: raise Faute("plus de 65 000 couleurs")
            self.rang[c] = len(self.palette); self.palette.append(c)
        return self.rang[c]

    def ajoute(self, bornes, couleur, dedans=None, ou=None):
        b = [float(v) for v in bornes]
        if not all(map(math.isfinite, b)): raise Faute("une cote n'est pas un nombre fini")
        if ou is None:
            f = sys._getframe()
            while f and f.f_code.co_filename != self.fichier: f = f.f_back
            ou = f"ligne {f.f_lineno}" if f else "pièce " + str(len(self.pieces) + 1)
        self.pieces.append(([min(b[i:i + 2]) for i in (0, 2, 4)], [max(b[i:i + 2]) for i in (0, 2, 4)], self.couleur(couleur), dedans, ou))

    def boite(self, x0, x1, y0, y1, z0, z1, couleur): self.ajoute((x0, x1, y0, y1, z0, z1), couleur)

    def cylindre(self, axe, a, b, rayon, debut, fin, couleur):
        if axe not in ("x", "y", "z"): raise Faute(f'axe {axe!r} : écrire "x", "y" ou "z"')
        i = "xyz".index(axe); autres = [k for k in range(3) if k != i]; bornes = [0] * 6
        bornes[2 * i:2 * i + 2] = debut, fin
        for k, c in zip(autres, (a, b)): bornes[2 * k:2 * k + 2] = c - rayon, c + rayon
        self.ajoute(bornes, couleur, lambda P: (P[autres[0]] - a) ** 2 + (P[autres[1]] - b) ** 2 <= rayon ** 2)

    def boule(self, x, y, z, rayon, couleur):
        self.ajoute((x - rayon, x + rayon, y - rayon, y + rayon, z - rayon, z + rayon), couleur, lambda P: (P[0] - x) ** 2 + (P[1] - y) ** 2 + (P[2] - z) ** 2 <= rayon ** 2)

    def tube(self, points, rayon, couleur):
        points = [tuple(map(float, p)) for p in points]
        if len(points) < 2: raise Faute("un tube demande au moins deux points")
        for p, q in zip(points, points[1:]):
            u = [q[i] - p[i] for i in range(3)]; long2 = sum(v * v for v in u) or 1.0
            def dedans(P, p=p, u=u, long2=long2):
                t = np.clip(sum((P[i] - p[i]) * u[i] for i in range(3)) / long2, 0, 1)
                return sum((P[i] - p[i] - t * u[i]) ** 2 for i in range(3)) <= rayon ** 2
            self.ajoute([v for i in range(3) for v in (min(p[i], q[i]) - rayon, max(p[i], q[i]) + rayon)], couleur, dedans)

    def taille_cube(self, cm):
        if not (isinstance(cm, (int, float)) and math.isfinite(cm) and cm > 0): raise Faute(f"taille de cube {cm!r} : un nombre de centimètres au-dessus de 0")
        self.cube = cm

    def grille(self, v):
        """Un cube est plein si son centre est dans la pièce. Rend la grille, son premier cube et les pièces disparues."""
        pleines = [p for p in self.pieces if p[2]]
        if not pleines: raise Faute("objet vide : aucune pièce avec une couleur")
        o = [math.floor(min(p[0][i] for p in pleines) / v + 1e-6) for i in range(3)]
        n = [max(1, math.ceil(max(p[1][i] for p in pleines) / v - 1e-6) - o[i]) for i in range(3)]
        if n[0] * n[1] * n[2] > LIMITE:
            raise Faute(f"{n[0]} x {n[1]} x {n[2]} cases avec des cubes de {v:g} cm : trop. Essayer --cube {math.ceil(v * (n[0] * n[1] * n[2] / LIMITE) ** (1 / 3) * 1.05 * 10) / 10:g} ou plus")
        g = np.zeros(n, np.uint16); perdues = []
        for bas, haut, c, dedans, ou in self.pieces:
            # premier et dernier cube dont le centre est entre les deux bornes
            a = [max(0, math.ceil(bas[i] / v - .5 - 1e-6) - o[i]) for i in range(3)]; b = [min(n[i], math.ceil(haut[i] / v - .5 - 1e-6) - o[i]) for i in range(3)]
            vide = any(x >= y for x, y in zip(a, b))
            if not vide:
                coin = g[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
                if dedans is None: coin[...] = c
                else:
                    P = np.ogrid[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; ici = np.broadcast_to(dedans([(P[i] + o[i] + .5) * v for i in range(3)]), coin.shape)
                    coin[ici] = c; vide = not ici.any()
            if vide and c: perdues.append(ou)
        if not g.any(): raise Faute(f"objet vide avec des cubes de {v:g} cm : pièces trop fines, ou toutes creusées. Essayer un --cube plus petit")
        return g, o, perdues


def lit(fichier, etape):
    objet = Objet(fichier)
    if fichier.lower().endswith(".json"):
        with open(fichier, encoding="utf-8") as d:
            try: m = json.load(d)
            except ValueError as e: raise Faute(f"JSON illisible : {e}") from None
        if not isinstance(m, dict): raise Faute('le JSON doit être un objet : {"boites": […]}')
        if "cube" in m: objet.taille_cube(m["cube"])
        for cle, longueur in (("boites", 7), ("cubes", 4)):
            for i, l in enumerate(m.get(cle, []), 1):
                ou = f"{cle} n° {i}"
                if not isinstance(l, list) or len(l) != longueur: raise Faute(f"{ou} : {longueur} valeurs attendues, voir --help")
                try: objet.ajoute(l[:6] if longueur == 7 else [(x + d) * (objet.cube or 1) for x in l[:3] for d in (0, 1)], l[-1], ou=ou)
                except (TypeError, ValueError): raise Faute(f"{ou} : les cotes doivent être des nombres") from None
                except Faute as e: raise Faute(f"{ou} : {e}") from None
        if m.get("cubes") and not objet.cube: objet.cube = 1
        return objet
    module = types.ModuleType("atelier"); noms = ("boite", "cylindre", "boule", "tube", "taille_cube")
    for n in noms: setattr(module, n, getattr(objet, n))
    module.ETAPE = etape; module.__all__ = [*noms, "ETAPE"]
    sys.modules["atelier"] = module; sys.path.insert(0, os.path.dirname(fichier)); sys.dont_write_bytecode = True
    with open(fichier, "rb") as d: source = d.read()
    try: exec(compile(source, fichier, "exec"), {"__name__": "__main__", "__file__": fichier})
    except (Exception, SystemExit) as e:
        lignes = [x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename == fichier] or [getattr(e, "lineno", None) or "?"]
        aide = " (commencer par : from atelier import *)" if isinstance(e, NameError) else ""
        raise Faute(f"ligne {lignes[-1]} : {e if isinstance(e, Faute) else type(e).__name__ + ' : ' + str(e)}{aide}") from None
    return objet


# normale, lumière, quatre coins de la face
FACES = [((1, 0, 0), .78, ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), .64, ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1))),
         ((0, 1, 0), 1.06, ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))), ((0, 0, 1), .92, ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
         ((0, 0, -1), .56, ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))), ((0, -1, 0), .45, ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)))]


def faces(g):
    """Pour chaque direction, les cubes dont cette face est à l'air libre."""
    s = np.pad(g > 0, 1); m = (slice(1, -1),) * 3
    return [np.argwhere(s[m] & ~np.roll(s, [-k for k in n], (0, 1, 2))[m]) for n, _, _ in FACES]


# titres sans accent : la police fournie par Pillow ne les a pas tous
def dessine(lots, palette, angle, haut, W=760, H=590):
    im = Image.new("RGB", (W, H), (58, 56, 54)); d = ImageDraw.Draw(im); ca, sa, ch, sh = math.cos(angle), math.sin(angle), math.cos(haut), math.sin(haut)
    Q, C, Z = [], [], []
    for g, o, v, F in lots:
        for (n, lum, coins), i in zip(FACES, F):
            if (n[2] * ca - n[0] * sa) * ch + n[1] * sh <= .01 or not len(i): continue
            p = (i[:, None] + np.array(coins)[None] + np.array(o)) * v
            x = p[..., 0] * ca + p[..., 2] * sa; z = p[..., 2] * ca - p[..., 0] * sa
            Q.append(np.stack([x, p[..., 1] * ch - z * sh], -1)); Z.append((z * ch + p[..., 1] * sh).mean(1)); C.append(np.clip(palette[g[tuple(i.T)]] * lum, 0, 255).astype(int))
    Q, C, Z = map(np.concatenate, (Q, C, Z)); a, b = Q.reshape(-1, 2).min(0), Q.reshape(-1, 2).max(0)
    P = (Q - (a + b) / 2) * min((W - 40) / (b - a)[0], (H - 40) / (b - a)[1]) * (1, -1) + (W / 2, H / 2)
    ordre = np.argsort(Z, kind="stable")                  # du plus loin au plus près
    for p, c in zip(P[ordre].reshape(-1, 8).tolist(), C[ordre].tolist()): d.polygon(p, fill=tuple(c))
    return im


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage=argparse.SUPPRESS, add_help=False)
    p.add_argument("objet"); p.add_argument("--etape", type=int, choices=(1, 2, 3), default=3); p.add_argument("--cube", type=float)
    p.add_argument("--agent", default="seul"); p.add_argument("--sortie"); p.add_argument("--sans-corps", action="store_true")
    if {"-h", "--help"} & set(sys.argv): print(__doc__); return 0
    o = p.parse_args(); fichier = os.path.abspath(o.objet); nom, fin = os.path.splitext(os.path.basename(fichier))
    if fin.lower() not in (".py", ".json"): p.error(f"{o.objet} : un fichier .py ou .json est attendu")
    if not os.path.isfile(fichier): p.error(f"objet introuvable : {fichier}")
    if o.cube is not None and not (math.isfinite(o.cube) and o.cube > 0): p.error("--cube : un nombre de centimètres au-dessus de 0")
    if not o.agent.strip() or o.agent in (".", "..") or "/" in o.agent or "\\" in o.agent: p.error("--agent : un nom simple, sans barre")
    dossier = os.path.join(os.path.abspath(o.sortie) if o.sortie else os.path.join(os.path.dirname(fichier), "images"), o.agent)
    if not os.path.isdir(dossier): os.makedirs(dossier, exist_ok=True); print("dossier créé :", dossier)
    image = os.path.join(dossier, f"{nom}-etape{o.etape}.png")
    try: os.remove(image)
    except FileNotFoundError: pass
    try:
        objet = lit(fichier, o.etape); v = o.cube or objet.cube or {1: 4, 2: 2, 3: 1}[o.etape]; g, debut, perdues = objet.grille(v)
    except Faute as e: print(f"atelier-objet : {os.path.basename(fichier)}, {e}. Pas d'image.", file=sys.stderr); return 1
    F = faces(g); palette = np.array([(0, 0, 0), *objet.palette[1:], (128, 128, 128)], float); lot = [(g, debut, v, F)]
    pleins = np.argwhere(g); a, b = (pleins.min(0) + debut) * v, (pleins.max(0) + 1 + debut) * v
    corps = np.zeros((26, 88, 6), np.uint16)               # cubes de 2 cm, centré en x et z, debout sur y = 0
    for x0, x1, y0, y1 in CORPS: corps[round(x0 / 2) + 13:round(x1 / 2) + 13, round(y0 / 2):round(y1 / 2)] = len(palette) - 1
    place = [(a[0] - 45) / 2 - 13, 0, (a[2] + b[2]) / 4 - 3]
    planche = Image.new("RGB", (1530, 1250), (22, 22, 22)); d = ImageDraw.Draw(planche); taille = " x ".join(f"{t:g}" for t in np.round(b - a, 1))
    for i, (titre, angle, haut) in enumerate(VUES):
        avec = i == 3 and not o.sans_corps; x, y = i % 2 * 770, i // 2 * 630
        planche.paste(dessine(lot + [(corps, place, 2, faces(corps))] if avec else lot, palette, angle, haut), (x, y + 30))
        d.text((x + 10, y + 9), titre + (" : corps de 1,76 m" if avec else f" : {taille} cm (largeur, hauteur, profondeur)" if i in (2, 3) else ""), fill=(225, 225, 225))
    prov = tempfile.NamedTemporaryFile(dir=dossier, suffix=".tmp", delete=False)
    try:
        with prov: planche.save(prov, "PNG")
        os.chmod(prov.name, 0o644); os.replace(prov.name, image)
    except BaseException: os.unlink(prov.name); raise
    t = time.perf_counter() - DEPART; faces_libres = sum(map(len, F))
    with open(os.path.join(dossier, "journal.tsv"), "a", encoding="utf-8") as j: j.write("\t".join(map(str, (time.strftime("%Y-%m-%d %H:%M:%S"), nom, o.etape, f"{v:g}", len(pleins), faces_libres, taille, f"{t:.2f}"))) + "\n")
    print(f"étape {o.etape}, cubes de {v:g} cm : {len(pleins)} cubes, {faces_libres} faces à l'air libre, {len(set(np.unique(g)) - {0})} couleur(s), {taille} cm, {t:.2f} s")
    if perdues: print(f"attention : {len(perdues)} pièce(s) trop fine(s) pour ces cubes, disparue(s) : {', '.join(perdues[:8])}{'…' if len(perdues) > 8 else ''}")
    print("image :", image); return 0


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr): x.reconfigure(errors="backslashreplace")
    try: sys.exit(main())
    except OSError as e: print(f"atelier-objet : {e}", file=sys.stderr); sys.exit(2)
    except KeyboardInterrupt: sys.exit(130)
