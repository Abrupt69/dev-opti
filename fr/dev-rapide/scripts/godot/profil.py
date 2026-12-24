#!/usr/bin/env python3
"""profil.py : quelle fonction GDScript coûte, et laquelle a fait la pire image ? Sans ouvrir l'éditeur.

  python3 profil.py [--haut 25] [--natif] [--sauter 60] [--json f.json] [--avant ancien.json] -- <commande avec godot>

Essayé avec Godot 4.7.2 sous Linux, en --headless. Il lit le protocole interne du moteur : à revérifier à chaque version.
Le programme lancé doit s'appeler godot… ; une file d'attente ou un « timeout » peuvent le précéder dans la commande.

Le script tient le rôle de l'éditeur : il écoute sur 127.0.0.1, ajoute « --remote-debug … --ignore-error-breaks »
juste après le programme godot, allume le profileur du moteur, puis additionne ce qu'il reçoit à chaque image.
  --natif    compte aussi les fonctions du moteur appelées par les scripts (plus lent)
  --sauter   premières images ignorées (60 : cache le chargement). Pour une ouverture lente : --sauter 0
  --avant    compare à un profil enregistré avec --json
Le profileur ralentit le jeu : les durées servent à trouver QUI coûte, pas à dire combien d'images par seconde on fait.
"""
import json, os, socket, statistics, struct, subprocess, sys, threading


def lis(b, o=0):
    """Décode un Variant de Godot ; rend (valeur, position suivante)."""
    h, = struct.unpack_from("<I", b, o); t, f64 = h & 0xFF, h & 0x10000; o += 4
    if t == 0: return None, o
    if t == 1: return bool(struct.unpack_from("<I", b, o)[0]), o + 4
    if t == 2: return (struct.unpack_from("<q", b, o)[0], o + 8) if f64 else (struct.unpack_from("<i", b, o)[0], o + 4)
    if t == 3: return (struct.unpack_from("<d", b, o)[0], o + 8) if f64 else (struct.unpack_from("<f", b, o)[0], o + 4)
    if t in (4, 21):
        n, = struct.unpack_from("<I", b, o); o += 4
        return b[o:o + n].decode("utf8", "replace"), o + n + (-n % 4)
    if t == 28 and not f64:
        n, = struct.unpack_from("<I", b, o); o += 4; L = []
        for _ in range(n & 0x7FFFFFFF):
            v, o = lis(b, o); L.append(v)
        return L, o
    raise ValueError(f"type {t}")          # message sans intérêt ici


def ecris(v):
    if v is True or v is False: return struct.pack("<II", 1, int(v))
    if isinstance(v, int): return struct.pack("<Iq", 2 | 0x10000, v)
    if isinstance(v, str):
        d = v.encode(); return struct.pack("<II", 4, len(d)) + d + b"\0" * (-len(d) % 4)
    return struct.pack("<II", 28, len(v)) + b"".join(ecris(x) for x in v)


class Profil:
    def __init__(s, sauter, natif):
        s.sauter, s.natif = sauter, natif
        s.noms, s.f, s.images, s.pire, s.erreurs = {}, {}, [], (0, None, []), 0

    def ecoute(s, srv):
        try: c, _ = srv.accept()
        except OSError: return
        tampon, lance = b"", False
        while True:
            try: d = c.recv(1 << 20)
            except OSError: break
            if not d: break
            tampon += d; o = 0
            while len(tampon) - o >= 4:
                n, = struct.unpack_from("<I", tampon, o)
                if len(tampon) - o - 4 < n: break
                try: m, _ = lis(tampon[o + 4:o + 4 + n])
                except (ValueError, struct.error): m = None
                o += 4 + n
                if not m: continue
                if not lance:                # le premier message donne le numéro du fil principal
                    p = ecris(["profiler:servers", m[1], [True, [100000, s.natif]]])
                    c.sendall(struct.pack("<I", len(p)) + p); lance = True
                s.recoit(m[0], m[2])
            tampon = tampon[o:]

    def recoit(s, quoi, a):
        if quoi == "servers:function_signature": s.noms[a[1]] = a[0]
        elif quoi == "error": s.erreurs += not (len(a) > 9 and a[9] is True)    # a[9] : simple avertissement
        elif quoi == "servers:profile_frame":
            s.sauter -= 1
            if s.sauter >= 0: return
            i = 7
            for _ in range(a[6]): i += 2 + a[i + 1]
            L = [a[k:k + 5] for k in range(i + 1, i + 1 + a[i], 5)]
            for g, n, moi, tot, _ in L:
                x = s.f.setdefault(g, [0, 0.0, 0.0, 0.0]); x[0] += n; x[1] += moi; x[2] += tot; x[3] = max(x[3], tot)
            s.images.append((a[1] * 1e3, a[2] * 1e3, a[3] * 1e3, a[5] * 1e3))
            if a[1] > s.pire[0]: s.pire = (a[1], a[0], sorted(((x[2] * 1e3, x[1], x[0]) for x in L), reverse=True)[:6])


def main():
    arg = sys.argv[1:]
    if "--" not in arg: sys.exit(__doc__)
    k = arg.index("--"); opt, cmd = arg[:k], arg[k + 1:]
    val = lambda n, d: opt[opt.index(n) + 1] if n in opt else d
    g = next((i for i, m in enumerate(cmd) if os.path.basename(m).lower().startswith("godot") and not m.endswith(".sh")), None)
    if g is None: sys.exit("pas de programme godot dans la commande")
    srv = socket.create_server(("127.0.0.1", 0)); port = srv.getsockname()[1]
    cmd[g + 1:g + 1] = ["--remote-debug", f"tcp://127.0.0.1:{port}", "--ignore-error-breaks"]
    p = Profil(int(val("--sauter", 60)), "--natif" in opt)
    t = threading.Thread(target=p.ecoute, args=(srv,), daemon=True); t.start()
    code = subprocess.call(cmd, stdin=subprocess.DEVNULL)
    t.join(3)
    n = len(p.images)
    if not n: sys.exit(f"[profil] aucune image reçue (code {code})")
    q = lambda L, x: sorted(L)[min(len(L) - 1, int(len(L) * x))]
    im = [x[0] for x in p.images]
    print(f"[profil] {n} images ; image médiane {statistics.median(im):.2f} ms, 95 % sous {q(im, .95):.2f}, 99 % sous {q(im, .99):.2f}, pire {max(im):.2f} (image {p.pire[1]})")
    print("[profil] moyennes : process %.2f ms, physique %.2f ms, dont scripts %.2f ms ; erreurs %d" % (*(statistics.mean(x[j] for x in p.images) for j in (1, 2, 3)), p.erreurs))
    R = {p.noms.get(g, str(g)): dict(appels=x[0] / n, propre=x[1] * 1e3 / n, avec=x[2] * 1e3 / n, pire=x[3] * 1e3) for g, x in p.f.items()}
    av = json.load(open(val("--avant", ""))) ["fonctions"] if "--avant" in opt else {}
    print("[profil]  propre ms/image   avec appelées   pire image   appels/image   fonction" + ("   (propre avant)" if av else ""))
    for f, x in sorted(R.items(), key=lambda y: -y[1]["propre"])[:int(val("--haut", 25))]:
        print("[profil] %12.3f %15.3f %12.3f %14.1f   %s%s" % (x["propre"], x["avec"], x["pire"], x["appels"], f, "   (%.3f)" % av[f]["propre"] if f in av else ""))
    print("[profil] dans la pire image : " + " ; ".join(f"{p.noms.get(s, s)} {ms:.2f} ms" for ms, _, s in p.pire[2]))
    if "--json" in opt: json.dump(dict(images=im, fonctions=R), open(val("--json", ""), "w"), ensure_ascii=False)
    sys.exit(code)


if __name__ == "__main__": main()
