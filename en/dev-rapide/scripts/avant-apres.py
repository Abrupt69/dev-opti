#!/usr/bin/env python3
"""avant-apres.py : l'accélération est-elle réelle, et le résultat est-il resté le même ?

  avant-apres.py --avant "COMMANDE" --apres "COMMANDE" [options]
  avant-apres.py --durees-avant a.txt --durees-apres b.txt      (secondes déjà mesurées, une par ligne)

  --passages N          passages de chaque côté (5, jamais moins de 3), alternés : avant après après avant…
  --chauffe N           passages non comptés au début (1), pour que les caches ne favorisent pas le second
  --prepare "CMD"       avant chaque passage, hors chronomètre : effacer un cache, remettre un fichier
  --sortie-identique    le texte affiché par les deux doit être le même
  --produit-avant CHEMIN, --produit-apres CHEMIN    fichier ou dossier fabriqué, comparé octet par octet
  --lancements N --minutes M   vaut-il le coup ? N lancements encore prévus, M minutes passées à optimiser
  --journal F.tsv       garde chaque passage

Verdict : le gain (entre médianes) doit dépasser l'écart entre passages d'un même côté, sinon c'est du bruit. Avec moins
de 5 passages, il doit dépasser DEUX fois cet écart. Deux commandes identiques passent alors pour un gain 6 fois sur
600 avec 3 passages, 1 fois sur 600 avec 5 (mesuré chez nous : 8 cœurs occupés par d'autres travaux, 24/12/2026).
Donc 3 pour un premier avis, 5 pour conclure.
Code rendu : 0 plus rapide ; 1 pas plus rapide, ou pas prouvé ; 3 résultats différents ou impossibles à comparer ;
4 une commande a échoué ; 2 si mal appelé, ou fichier impossible à lire ou à écrire.
Une commande qui laisse travailler un programme derrière elle est signalée : son temps ne compte pas tout. Si un seul des
deux côtés le fait, les durées ne sont pas comparables (code 3).
Mesurer seul sur la machine : voir « file-places.py --seul ». Commandes lancées par « bash -o pipefail ».
Python 3.8 ou plus, sans dépendance. Linux. macOS : pas essayé. Windows : durées déjà mesurées seulement, ou WSL.
"""
import argparse, hashlib, math, os, signal, statistics, subprocess, sys, tempfile, time


def chemins(c):
    """Tout ce que contient le produit c : fichiers, dossiers et liens (les liens ne sont pas suivis)."""
    if os.path.islink(c) or not os.path.isdir(c): return [c] if os.path.lexists(c) else []
    return sorted(os.path.join(r, x) for r, ds, fs in os.walk(c) for x in ds + fs)


def vrai_dossier(f): return os.path.isdir(f) and not os.path.islink(f)


def resume(c):
    """Empreinte du produit : noms et contenus. None s'il n'y a rien."""
    h = hashlib.sha256(); l = chemins(c)
    for f in l:
        h.update(os.fsencode(os.path.relpath(f, c)) + b"\0")
        if os.path.islink(f): h.update(b"lien " + os.fsencode(os.readlink(f)))
        elif os.path.isfile(f):
            with open(f, "rb") as d:
                for b in iter(lambda: d.read(1 << 20), b""): h.update(b)
            h.update(b"\0" + str(os.path.getsize(f)).encode())
        else: h.update(b"dossier" if os.path.isdir(f) else b"tube ou appareil")
    return h.hexdigest() if any(not vrai_dossier(f) for f in l) else None


def marques(c):
    """De quoi savoir, plus tard, si chaque fichier a été réécrit, même à l'identique."""
    r = set()
    for f in chemins(c):
        if not vrai_dossier(f): s = os.lstat(f); r.add((f, s.st_ino, s.st_ctime_ns, s.st_size))
    return r


def joue(commande):
    """Rend (secondes, code, sortie, vrai si un programme continue derrière)."""
    with tempfile.TemporaryFile() as f:
        t = time.perf_counter()
        p = subprocess.Popen(["bash", "-o", "pipefail", "-c", commande], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        try: c = p.wait()
        except BaseException: os.killpg(p.pid, signal.SIGKILL); raise            # arrêté : ne rien laisser tourner
        t = time.perf_counter() - t
        try: os.killpg(p.pid, 0); reste = True
        except (ProcessLookupError, PermissionError): reste = False
        f.seek(0); return t, c, f.read(), reste


def s(x): return f"{x*1000:.0f} ms" if x < 1 else f"{x:.2f} s" if x < 60 else f"{x/60:.1f} min"


def lit(f):
    l = []
    with open(f, encoding="utf-8") as d:
        for x in d:
            if not x.strip() or x.startswith("#"): continue
            try: l.append(float(x.split()[0].replace(",", ".")))
            except ValueError: l.append(0)
            if not (math.isfinite(l[-1]) and l[-1] > 0): raise ValueError(f"{f} : « {x.strip()} » n'est pas une durée en secondes")
    return l


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("avant", "apres", "durees-avant", "durees-apres", "prepare", "produit-avant", "produit-apres", "journal"): p.add_argument("--" + x)
    p.add_argument("--passages", type=int, default=5); p.add_argument("--chauffe", type=int, default=1); p.add_argument("--sortie-identique", action="store_true")
    p.add_argument("--lancements", type=int); p.add_argument("--minutes", type=float); o = p.parse_args()
    T = {"avant": [], "apres": []}; R = {"avant": set(), "apres": set()}; verifie = False; fige = None; derriere = set()
    if o.durees_avant and o.durees_apres: T = {"avant": lit(o.durees_avant), "apres": lit(o.durees_apres)}
    elif o.avant and o.apres:
        if o.passages < 3: p.error("au moins 3 passages : avec un ou deux, l'écart entre passages est inconnu")
        if bool(o.produit_avant) != bool(o.produit_apres): p.error("donner --produit-avant ET --produit-apres")
        verifie = bool(o.sortie_identique or o.produit_avant); cmd = {"avant": o.avant, "apres": o.apres}; prod = {"avant": o.produit_avant, "apres": o.produit_apres}
        journal = open(o.journal, "a", encoding="utf-8") if o.journal else None
        if hasattr(os, "getloadavg") and os.getloadavg()[0] > .3 * (os.cpu_count() or 1): print(f"attention : la machine travaille déjà (charge {os.getloadavg()[0]:.1f} pour {os.cpu_count()} cœurs), mesure peu sûre")
        ordre = ["avant", "apres"] * o.chauffe; n0 = len(ordre)
        for i in range(o.passages): ordre += ["avant", "apres"] if i % 2 == 0 else ["apres", "avant"]
        for n, k in enumerate(ordre):
            if o.prepare and joue(o.prepare)[1]: print("la préparation a échoué"); return 4
            if prod[k]: m = marques(prod[k]); time.sleep(.01)                    # l'horloge des fichiers avance par pas de quelques ms
            t, c, texte, reste = joue(cmd[k])
            if c: print(f"« {k} » a échoué (code {128 - c if c < 0 else c}) : rien à comparer\n" + texte.decode("utf-8", "replace")[-600:]); return 4
            if reste and n >= n0: derriere.add(k)                                # un serveur démarré pendant la chauffe ne compte pas
            r = []
            if o.sortie_identique: r.append(hashlib.sha256(texte).hexdigest())
            if prod[k]:
                e = resume(prod[k])
                if e is None: print(f"« {k} » n'a rien fabriqué dans {prod[k]}"); return 3
                vieux = m & marques(prod[k])                                     # un seul fichier resté là suffit à tromper
                if vieux: fige = min(vieux)[0]
                r.append(e)
            if r: R[k].add(tuple(r))
            if n >= n0: T[k].append(t)
            if journal: journal.write(f"{k}\t{'compté' if n >= n0 else 'chauffe'}\t{t:.4f}\n"); journal.flush()
    else: p.error("donner --avant et --apres, ou --durees-avant et --durees-apres")
    n = min(map(len, T.values()))
    if n < 3: print("au moins 3 passages de chaque côté : avec moins, l'écart entre passages est inconnu", file=sys.stderr); return 2
    for k in sorted(derriere): print(f"attention : « {k} » laisse un programme en marche, son temps ne compte pas ce qu'il fait encore")
    M = {}; E = {}
    for k, nom in (("avant", "avant"), ("apres", "après")):
        v = T[k]; M[k] = statistics.median(v); E[k] = max(v) - min(v)
        print(f"{nom} : {s(M[k]):>9} au milieu, de {s(min(v))} à {s(max(v))}, écart {s(E[k])}, {len(v)} passages")
    g = M["avant"] - M["apres"]; bruit = max(E.values()) * (2 if n < 5 else 1); code = 1
    if abs(g) <= bruit: print(f"PAS PROUVÉ : différence de {s(abs(g))}, il en faut plus de {s(bruit)}. C'est du bruit, ou il faut plus de passages au calme.")
    elif g < 0: print(f"PLUS LENT de {s(-g)} ({-100*g/M['avant']:.0f} %)")
    else:
        print(f"PLUS RAPIDE de {s(g)} : {100*g/M['avant']:.0f} % de temps en moins, {M['avant']/M['apres']:.1f} fois plus vite"); code = 0
        if n < 5: print(f"attention : {n} passages seulement, un premier avis ; 5 pour conclure")
    if len(derriere) == 1: print("DURÉES PAS COMPARABLES : un seul des deux côtés rend la main avant d'avoir fini. Attendre la fin dans la commande."); code = 3
    if not verifie: print("résultat identique : PAS VÉRIFIÉ (--sortie-identique ou --produit-avant / --produit-apres)")
    elif fige: print(f"résultat identique : PAS PROUVÉ, {fige} n'a pas été réécrit à chaque passage. L'effacer avec --prepare."); code = 3
    elif max(map(len, R.values())) > 1: print("résultat identique : IMPOSSIBLE À DIRE, il change déjà d'un passage à l'autre du même côté (hasard, date ?)"); code = 3
    elif R["avant"] != R["apres"]: print("résultat identique : NON, le résultat a changé. Gain refusé."); code = 3
    else: print("résultat identique : oui, à chaque passage")
    if o.lancements and code == 0:
        gagne = g * o.lancements / 60; print(f"sur {o.lancements} lancements : {gagne:.1f} min gagnées" + (f" contre {o.minutes:g} min passées : {'rentable' if gagne > o.minutes else 'PAS rentable, arrêter là'}" if o.minutes is not None else ""))
    return code


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr): x.reconfigure(errors="backslashreplace")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try: sys.exit(main())
    except (OSError, ValueError) as e: print(f"avant-apres : {e}", file=sys.stderr); sys.exit(2)
    except KeyboardInterrupt: sys.exit(130)
