#!/usr/bin/env python3
"""file-places.py : file d'attente à plusieurs places, selon la mémoire libre. Chaque commande lourde y attend son tour.

  file-places.py [options] -- COMMANDE...
  file-places.py --etat                     qui occupe la file

  --groupe NOM      une file par sorte de travail (défaut : commun)
  --places N        au plus N à la fois (3)
  --libre MO        mémoire libre exigée pour partir à côté d'un autre (2000). Le premier part toujours.
  --ecart S         secondes entre deux départs, le temps que le précédent prenne sa mémoire (5)
  --ressource NOM   ce qui ne se partage pas, même entre deux groupes : ecran, gpu, port-3000, base-test… (répétable)
  --seul            personne à côté dans ce groupe : pour toute mesure de vitesse
  --patience S      abandonne après S secondes dans la file (défaut : attend toujours)
  --duree S         arrête la commande S secondes après son DÉPART (l'attente ne compte pas)
  --dossier D       où sont les verrous ($FILE_PLACES, sinon le dossier temporaire de l'utilisateur)

Code rendu : celui de la commande ; 75 si elle n'est jamais partie ; 124 si elle a été arrêtée pour durée ;
128 + signal si on a arrêté la file ; 2 si mal appelé.
Premier arrivé, premier parti dans son groupe. Seule exception : qui attend une ressource occupée laisse passer ceux qui
n'en veulent pas. Un programme tué rend sa place tout seul, une fois sa commande vraiment arrêtée.
Mettre la borne de temps ICI (--duree), jamais « timeout 60 file-places.py … » : l'attente mangerait le temps de l'essai.
Une commande qui rappelle la file de son propre groupe passe tout droit, sinon elle s'attendrait elle-même. Les
ressources et --seul se demandent alors à l'appel du dehors (sinon : refusé, code 2).
Deux bacs à sable, ou une tâche planifiée et un terminal, peuvent avoir des dossiers temporaires différents : cela fait
deux files. Leur donner le même --dossier.
Python 3.8 ou plus, sans dépendance. Linux. macOS (pas essayé) : places et ressources oui, mémoire non surveillée.
Windows : ne marche pas (pas de flock), passer par WSL.
"""
import argparse, os, random, re, signal, subprocess, sys, tempfile, time
try: import fcntl
except ImportError: sys.exit("file-places.py : pas de verrous flock sur ce système, utiliser WSL sous Windows")


def dit(texte): print(f"file : {texte}", file=sys.stderr, flush=True)


def libre_mo():
    try:
        with open("/proc/meminfo") as f: return next(int(l.split()[1]) // 1024 for l in f if l.startswith("MemAvailable"))
    except (OSError, StopIteration): return None


# --- verrous : un fichier verrouillé est rendu par le système dès que son programme meurt ---

def verrou(chemin, attendre=False, regarder=False):
    f = open(chemin, "a+", encoding="utf-8", errors="replace")
    try: fcntl.flock(f, (fcntl.LOCK_SH if regarder else fcntl.LOCK_EX) | (0 if attendre else fcntl.LOCK_NB)); return f
    except BlockingIOError: f.close(); return None


def pris(chemin):
    if not os.path.exists(chemin): return False
    f = verrou(chemin, regarder=True)
    if f: f.close()
    return f is None


def ecrit(f, texte):
    try: f.seek(0); f.truncate(); f.write(texte); f.flush()
    except OSError: pass                                     # disque plein : le verrou tient quand même


# --- lancer la commande et ne rien laisser derrière ---

VEILLEUR = ("read fini && exit; kill -s TERM -- -$1; for i in 1 2 3 4 5; do sleep 1; kill -s 0 -- -$1 || exit; done; kill -s KILL -- -$1")


def veille(p, verrous=()):
    """Un petit programme qui attend « fini ». Si ce script est tué, même par kill -9, il arrête la commande et tout ce
    qu'elle a lancé ; il garde les verrous jusque-là. Rend de quoi le congédier."""
    lit, bout = os.pipe()
    v = subprocess.Popen(["sh", "-c", VEILLEUR, "veilleur", str(p.pid)], stdin=lit, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, pass_fds=[f.fileno() for f in verrous])
    os.close(lit)
    def fini(): os.write(bout, b"fini\n"); os.close(bout); v.wait()
    return fini


def execute(cmd, duree, env, verrous=()):
    try: p = subprocess.Popen(cmd, env=env, start_new_session=True)
    except FileNotFoundError: dit(f"commande introuvable : {cmd[0]}"); return 127
    except OSError as e: dit(f"commande impossible à lancer : {e}"); return 126
    def groupe(s):                                           # la commande et ses enfants ; faux s'il n'en reste aucun
        try: os.killpg(p.pid, s); return True
        except (ProcessLookupError, PermissionError): return False
    recus = []
    def transmet(n, _): recus.append(n); groupe(n)
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(s) != signal.SIG_IGN: signal.signal(s, transmet)      # respecte « nohup »
    fini = veille(p, verrous)
    try: c = p.wait(duree)
    except subprocess.TimeoutExpired:
        groupe(signal.SIGTERM)
        try: p.wait(5)
        except subprocess.TimeoutExpired: pass
        groupe(signal.SIGKILL); p.wait(); c = 124; dit(f"arrêtée après {duree:g} s de travail")
    if c != 124 and groupe(0): dit("attention, la commande a laissé un programme en marche ; sa place est rendue")
    fini()
    return 128 + recus[0] if recus else 128 - c if c < 0 else c


# --- attendre son tour ---

def etat(racine):
    print(f"verrous : {racine} ; mémoire libre : {libre_mo() or '?'} Mo")
    for r, _, fs in sorted(os.walk(racine)):
        if "entree" not in fs: continue
        with verrou(os.path.join(r, "entree"), attendre=True):       # sinon regarder gênerait un départ
            occupes = [f for f in sorted(fs) if f.startswith(("place-", "ressource-", "billet-")) and pris(os.path.join(r, f))]
        for f in occupes:
            if f.startswith("billet-"): continue
            with open(os.path.join(r, f), encoding="utf-8", errors="replace") as x: print(f"  {os.path.basename(r)} {f} : {x.read().strip()}")
        n = sum(f.startswith("billet-") for f in occupes)
        if n: print(f"  {os.path.basename(r)} : {n} en attente")
    return 0


def attend_son_tour(o, racine, groupe, ressources, cmd):
    """Rend les verrous à garder pendant la commande. Tout se prend d'un coup : personne n'attend en tenant déjà quelque chose."""
    d = os.path.join(racine, groupe); dr = os.path.join(racine, "ressources")
    for x in (d, dr): os.makedirs(x, mode=0o700, exist_ok=True)
    def ch(n): return os.path.join(dr if n.startswith("ressource-") else d, n)
    open(os.path.join(dr, "entree"), "a").close()
    qui = f"{time.strftime('%H:%M:%S')} {os.getpid()} {' '.join(' '.join(cmd).split())[:150]}\n"

    with verrou(ch("entree"), attendre=True):                # le billet : un numéro plus grand que tous les autres
        num = 1 + max([int(f[7:]) for f in os.listdir(d) if re.fullmatch(r"billet-\d+", f)], default=0)
        nom = f"billet-{num:09d}"; billet = verrou(ch(nom)); ecrit(billet, " ".join(ressources))

    def devant():
        """Ceux qui doivent partir avant nous."""
        n = 0
        for f in sorted(os.listdir(d)):
            if not f.startswith("billet-") or f >= nom: continue
            if not pris(ch(f)): os.remove(ch(f)); continue           # son propriétaire est mort
            with open(ch(f), encoding="utf-8") as x: veut = x.read().split()
            bloque = any(pris(ch(r)) for r in veut)
            if not bloque or set(veut) & set(ressources): n += 1
        return n

    def essaie():
        """Rend (verrous, None) si c'est notre tour, sinon (None, pourquoi)."""
        places = [f for f in os.listdir(d) if f.startswith("place-") and pris(ch(f))]
        mo = libre_mo(); n = devant(); occupee = next((r for r in ressources if pris(ch(r))), None)
        try: age = time.time() - os.path.getmtime(ch("depart"))
        except OSError: age = 1e9
        if n: return None, f"d'autres sont devant ({n})"
        if occupee: return None, f"« {occupee[10:]} » est occupé"
        if pris(ch("seul")): return None, "une mesure doit rester seule"
        if places and o.seul: return None, "doit être seul"
        if len(places) >= o.places: return None, f"{len(places)} place(s) prise(s) sur {o.places}"
        if places and mo is not None and mo < o.libre: return None, f"mémoire trop juste ({mo} Mo libres, {o.libre} demandés)"
        if places and 0 <= age < o.ecart: return None, "le précédent vient de partir"
        place = next(p for p in (f"place-{n}" for n in range(1, o.places + 1)) if p not in places)
        tenus = [verrou(ch(x)) for x in [place] + ressources + ["seul"] * o.seul]
        if None in tenus:                                    # un autre groupe a pris la ressource à l'instant
            for f in tenus:
                if f: f.close()
            return None, "une ressource vient d'être prise"
        for f in tenus: ecrit(f, qui)
        open(ch("depart"), "w").close()
        if not places and mo is not None and mo < o.libre: dit(f"attention, seulement {mo} Mo libres")
        return tenus, None

    t0 = time.monotonic(); dernier = None
    try:
        while True:
            with verrou(ch("entree"), attendre=True): tenus, pourquoi = essaie()
            if tenus: break
            if dernier != pourquoi.split(" (")[0]: dit(f"en attente, {pourquoi}"); dernier = pourquoi.split(" (")[0]
            if o.patience is not None and time.monotonic() - t0 > o.patience:
                dit(f"abandon après {o.patience:g} s, la commande n'est JAMAIS partie"); sys.exit(75)
            time.sleep(random.uniform(.15, .4))
    finally:
        try: os.remove(ch(nom))
        except OSError: pass
        billet.close()
    dit(f"parti après {time.monotonic()-t0:.1f} s d'attente ({os.path.basename(tenus[0].name)})")
    return tenus


def main():
    a = sys.argv[1:]; i = a.index("--") if "--" in a else len(a); cmd = a[i + 1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--groupe", default="commun"); p.add_argument("--places", type=int, default=3); p.add_argument("--libre", type=int, default=2000)
    p.add_argument("--ecart", type=float, default=5); p.add_argument("--ressource", action="append", default=[]); p.add_argument("--seul", action="store_true")
    p.add_argument("--patience", type=float); p.add_argument("--duree", type=float); p.add_argument("--dossier"); p.add_argument("--etat", action="store_true")
    o = p.parse_args(a[:i])
    if o.places < 1: p.error("--places : au moins 1")
    racine = o.dossier or os.environ.get("FILE_PLACES") or os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), f"file-places-{os.getuid()}")
    if o.etat: return etat(racine)
    if not cmd: p.error("il manque « -- COMMANDE »")
    def propre(s): return re.sub(r"[^\w-]", "_", s) or "_"
    groupe = propre(o.groupe); ressources = sorted({"ressource-" + propre(r) for r in o.ressource})

    # ce que l'appel du dehors tient déjà, si cette commande est elle-même dans la file
    dedans = {x for x in os.environ.get("FILE_PLACES_DEDANS", "").split(":") if x}
    ressources = [r for r in ressources if r not in dedans]
    if "groupe-" + groupe in dedans:
        if ressources or (o.seul and "seul-" + groupe not in dedans): dit("déjà dans ce groupe : --ressource et --seul se demandent à l'appel du dehors"); return 2
        return execute(cmd, o.duree, None)
    try: tenus = attend_son_tour(o, racine, groupe, ressources, cmd)
    except OSError as e: dit(f"verrous impossibles ({e}), la commande n'est JAMAIS partie"); return 75
    dedans |= {"groupe-" + groupe, *ressources} | ({"seul-" + groupe} if o.seul else set())
    return execute(cmd, o.duree, dict(os.environ, FILE_PLACES_DEDANS=":".join(sorted(dedans))), tenus)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
