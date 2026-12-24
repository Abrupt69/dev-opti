#!/usr/bin/env python3
"""plusieurs.py : lance plusieurs commandes à la fois, une ligne de résumé chacune, et un code d'erreur juste.

  plusieurs.py [options] LISTE.txt          une commande par ligne : « nom :: commande », ou la commande seule
  plusieurs.py [options] -- "commande 1" "commande 2"
  (LISTE = - : lit l'entrée standard ; # en début de ligne : ignorée)

  -j N             au plus N à la fois (défaut : la moitié des cœurs, 4 au plus)
  --libre MO       ne lance pas une commande de plus sous cette mémoire libre (1000)
  --duree S        arrête une commande après S secondes : ratée
  --attendu TEXTE  chaque sortie doit contenir ce texte, sinon raté, même avec un code 0
  --interdit TEXTE raté si la sortie contient ce texte (répétable)
  --stop           s'arrête à la première ratée : pour la mise au point, jamais pour la série de livraison
  --nettoie        arrête aussi ce qu'une commande finie a laissé tourner. À éviter si un serveur de compilation est
                   partagé (dotnet, gradle) : la voisine raterait. Sans cette option, c'est seulement signalé.
  --journaux D     dossier des sorties complètes (défaut : ~/.cache/plusieurs) ; les 10 derniers passages sont gardés

Code rendu : 0 si TOUTES ont tourné et réussi ; 1 si une est ratée, arrêtée ou pas lancée ; 2 si mal appelé ou liste vide ;
128 + signal si on l'a arrêté.
Les plus longues la dernière fois partent d'abord, pour ne pas finir en attendant une seule.
Chaque commande reçoit ESSAI_PLACE (1 à N : pour choisir un port ou une base) et ESSAI_DOSSIER (dossier vide à elle).
Deux commandes qui écrivent au même endroit se gênent : les séparer avec ces variables, ou -j 1.
Lancées par « bash -o pipefail » : « essai | tail » garde l'erreur de l'essai. Commencer par « set +o pipefail; » pour l'éviter.
« a; b » ne rend que l'erreur de b : écrire « a && b ». --libre ne voit pas la mémoire que les commandes tout juste
parties n'ont pas encore prise : -j reste la vraie borne.
Python 3.8 ou plus, sans dépendance. Linux. macOS (pas essayé) : mémoire non surveillée. Windows : passer par WSL.
"""
import argparse, hashlib, json, os, re, shutil, signal, subprocess, sys, time
try: import fcntl
except ImportError: sys.exit("plusieurs.py : utiliser WSL sous Windows")


def libre_mo():
    try:
        with open("/proc/meminfo") as f: return next(int(l.split()[1]) // 1024 for l in f if l.startswith("MemAvailable"))
    except (OSError, StopIteration): return None


VEILLEUR = ("read fini && exit; kill -s TERM -- -$1; for i in 1 2 3 4 5; do sleep 1; kill -s 0 -- -$1 || exit; done; kill -s KILL -- -$1")


def veille(p):
    """Un petit programme qui attend « fini ». Si ce script est tué, même par kill -9, il arrête la commande et tout ce
    qu'elle a lancé. Rend de quoi le congédier."""
    lit, bout = os.pipe()
    v = subprocess.Popen(["sh", "-c", VEILLEUR, "veilleur", str(p.pid)], stdin=lit, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    os.close(lit)
    def fini(): os.write(bout, b"fini\n"); os.close(bout); v.wait()
    return fini


def groupe(pr, s):
    """Envoie un signal à la commande et à ses enfants (0 : regarder seulement). Faux s'il n'en reste aucun."""
    try: os.killpg(pr.pid, s); return True
    except (ProcessLookupError, PermissionError): return False


def fichier(nom): return re.sub(r"[^\w.@+-]", "_", nom)[:80]


def lit(o, directes, p):
    """La liste des (nom, commande)."""
    if directes:
        if any(not x.strip() or x.strip().startswith("#") for x in directes): p.error("commande vide (variable non remplie ?)")
        lignes = directes
    elif o.liste == "-": lignes = sys.stdin.read().split("\n")
    else:
        with open(o.liste, encoding="utf-8-sig", errors="surrogateescape") as f: lignes = f.read().split("\n")
    l = []
    for x in map(str.strip, lignes):
        if not x or x.startswith("#"): continue
        m = re.match(r"([\w.@+-]+)\s*::\s*(.+)$", x, re.S) or re.match(r"([\w.@+'’ -]+?)\s+::\s+(.+)$", x, re.S)
        l.append((m.group(1), m.group(2)) if m else (f"{len(l)+1:02d}", x))
    noms = [fichier(n) for n, _ in l]; doubles = {n for n in noms if noms.count(n) > 1}
    if doubles: p.error(f"noms en double : {', '.join(sorted(doubles))}")
    if not l: p.error("aucune commande à lancer")
    return l


def dossier_du_passage(base):
    """Crée le dossier de ce passage, efface les vieux. Un passage encore en cours garde un verrou : jamais effacé."""
    j = os.path.join(base, time.strftime("passage-%m%d-%H%M%S-") + str(os.getpid())); os.makedirs(j)
    verrou = open(os.path.join(j, "en-cours"), "w"); fcntl.flock(verrou, fcntl.LOCK_EX)
    vieux = [os.path.join(base, x) for x in os.listdir(base) if re.fullmatch(r"passage-\d{4}-\d{6}-\d+", x)]
    for v in sorted(vieux, key=lambda x: os.path.getmtime(x) if os.path.exists(x) else 0)[:-10]:
        try:
            with open(os.path.join(v, "en-cours"), "a") as f: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: continue
        shutil.rmtree(v, ignore_errors=True)
    return j, verrou


def main():
    a = sys.argv[1:]; i = a.index("--") if "--" in a else len(a)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("liste", nargs="?"); p.add_argument("-j", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2))); p.add_argument("--libre", type=int, default=1000)
    p.add_argument("--duree", type=float); p.add_argument("--attendu"); p.add_argument("--interdit", action="append", default=[])
    p.add_argument("--stop", action="store_true"); p.add_argument("--nettoie", action="store_true"); p.add_argument("--journaux"); o = p.parse_args(a[:i])
    if bool(a[i + 1:]) == bool(o.liste): p.error("donner une LISTE ou « -- commandes », pas les deux")
    if o.j < 1: p.error("-j : au moins 1")
    if o.attendu == "" or "" in o.interdit: p.error("texte vide (variable non remplie ?)")
    if not shutil.which("bash"): p.error("il faut bash")
    base = os.path.abspath(o.journaux or os.path.join(os.path.expanduser("~"), ".cache", "plusieurs", hashlib.sha256(os.fsencode(os.getcwd())).hexdigest()[:12]))
    try: reste = lit(o, a[i + 1:], p); j, verrou = dossier_du_passage(base)
    except OSError as e: p.error(str(e))
    total = len(reste); f_d = os.path.join(base, "durees.json")
    try:
        with open(f_d) as f: connues = {k: float(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, TypeError, AttributeError): connues = {}
    reste.sort(key=lambda x: -connues.get(x[1], 1e9))        # inconnue : d'abord, elle peut être longue
    large = min(28, max(len(n) for n, _ in reste)); cours, res, arret = {}, {}, [None]; t0 = time.monotonic()
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(s) != signal.SIG_IGN: signal.signal(s, lambda n, _: arret.__setitem__(0, 128 + n))      # respecte « nohup »

    def resultat(nom, d, pourquoi, fin, chemin):
        res[nom] = pourquoi
        print(f"{'RATÉ' if pourquoi else 'bon ':4} {nom:<{large}} {d:7.1f} s  " + (f"[{pourquoi}] " if pourquoi else "") + fin[:110], flush=True)
        if pourquoi: print(f"     {'':<{large}}            {chemin}", flush=True)
        if pourquoi and o.stop and not arret[0]: arret[0] = 1

    def lance(place, nom, cmd):
        chemin = os.path.join(j, fichier(nom)); os.mkdir(chemin + ".dossier")
        with open(chemin + ".log", "wb") as s:
            pr = subprocess.Popen(["bash", "-o", "pipefail", "-c", cmd], stdout=s, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                  env=dict(os.environ, ESSAI_PLACE=str(place), ESSAI_DOSSIER=chemin + ".dossier"))
        cours[place] = (nom, cmd, pr, time.monotonic(), None, veille(pr))

    def fini(place, code, pourquoi):
        nom, cmd, pr, deb, _, conge = cours.pop(place); d = time.monotonic() - deb; traine = groupe(pr, 0); tuer = traine and bool(o.nettoie or pourquoi)
        if tuer: groupe(pr, signal.SIGKILL)
        conge(); chemin = os.path.join(j, fichier(nom) + ".log")
        with open(chemin, encoding="utf-8", errors="replace") as f: sortie = f.read()
        if not pourquoi and code: pourquoi = f"code {128 - code if code < 0 else code}"
        if not pourquoi and o.attendu and o.attendu not in sortie: pourquoi = f"code 0 mais « {o.attendu} » absent"
        if not pourquoi: pourquoi = next((f"code 0 mais « {x} » présent" for x in o.interdit if x in sortie), None)
        if not pourquoi: connues[cmd] = d
        resultat(nom, d, pourquoi, next((re.sub(r"\x1b\[[\d;]*m", "", l).strip() for l in reversed(sortie.splitlines()) if l.strip()), "(aucune sortie)"), chemin)
        if traine: print(f"     {'':<{large}}            a laissé un programme en marche" + (", arrêté" if tuer else " (--nettoie pour l'arrêter)"), flush=True)

    while (reste and not arret[0]) or cours:
        while reste and len(cours) < o.j and not arret[0]:
            mo = libre_mo()
            if cours and mo is not None and mo < o.libre: break
            nom, cmd = reste.pop(0); place = next(n for n in range(1, o.j + 1) if n not in cours)
            try: lance(place, nom, cmd)
            except OSError as e: resultat(nom, 0, "impossible à lancer", str(e), j)
        for place, (nom, cmd, pr, deb, coupe, conge) in list(cours.items()):
            c = pr.poll()
            if c is not None: fini(place, c, coupe and coupe[1]); continue
            if coupe:
                if time.monotonic() > coupe[0]: groupe(pr, signal.SIGKILL)
            elif arret[0] or (o.duree and time.monotonic() - deb > o.duree):
                groupe(pr, signal.SIGTERM); cours[place] = (nom, cmd, pr, deb, (time.monotonic() + 5, "arrêté" if arret[0] else f"plus de {o.duree:g} s"), conge)
        time.sleep(.03)
    for nom, _ in reste: print(f"---- {nom:<{large}}   pas lancé", flush=True)
    tmp = f"{f_d}.{os.getpid()}"
    try:
        with open(tmp, "w") as f: json.dump(connues, f)
        os.replace(tmp, f_d)
    except OSError as e: print(f"durées pas retenues : {e}", file=sys.stderr)
    rates = [n for n, r in res.items() if r]; ok = len(res) - len(rates)
    print(f"{ok} bon(s) sur {total}, {len(rates)} raté(s), {len(reste)} pas lancé(s), {time.monotonic()-t0:.1f} s écoulées. Sorties : {j}")
    return arret[0] if arret[0] and arret[0] > 1 else 0 if ok == total else 1


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")
    sys.exit(main())
