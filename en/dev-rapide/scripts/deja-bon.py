#!/usr/bin/env python3
"""deja-bon.py : ne rejoue pas un essai réussi dont rien n'a changé.

  deja-bon.py NOM [--dep CHEMIN]... [options] -- COMMANDE...

  --dep CHEMIN     fichier ou dossier dont dépend l'essai (répétable). Sans --dep : tous les fichiers du dépôt
                   git, même pas encore ajoutés, sauf ceux que git ignore. C'est le choix sûr.
  --exclut MOTIF   ne pas suivre ces chemins (répétable), par exemple '*/bin/*' ou '*.log'
  --env NOM        variable d'environnement dont dépend l'essai (répétable)
  --attendu TEXTE  l'essai n'est bon que si sa sortie contient ce texte (preuve qu'il a vraiment tourné)
  --interdit TEXTE l'essai est raté si sa sortie contient ce texte, même avec un code 0
  --perime HEURES  rejoue de toute façon passé ce délai (réseau, date, base partagée)
  --exact          lit aussi les fichiers de plus de 20 Mo (sinon : taille et dates)
  --tout           rejoue quoi qu'il arrive (ou TOUT=1) : à utiliser pour la série de livraison

Code rendu : celui de la commande ; 0 si l'essai est sauté ; 1 si le texte attendu manque ; 2 si mal appelé ;
126 ou 127 si la commande ne peut pas être lancée.
Suivi d'office : la commande, le dossier courant, le programme lancé, les fichiers nommés dans la commande.
Un essai raté est toujours rejoué. Un succès n'est pas retenu si un fichier suivi a changé pendant l'essai,
ni si la commande cache ses erreurs derrière un tube (« essai | tail » sans pipefail ni --attendu).
Pas vu : base de données, réseau, heure, variables sans --env, fichiers lus hors des --dep, programmes appelés par
la commande, paquets installés ignorés par git (suivre leur fichier de verrouillage).
Ne pas y passer : mesures de vitesse, essais qui réussissent une fois sur deux.
Contrôler ses --dep : remettre une faute exprès ; s'il répond « déjà bon », une dépendance manque.
Limite : tué par kill -9, il laisse finir l'essai lancé, qui sera rejoué la fois suivante.
Mémoire : $DEJA_BON, sinon ~/.cache/deja-bon. Python 3.8 ou plus, sans dépendance.
Essayé sous Linux ; macOS : pas essayé ; Windows : passer par WSL.
"""
import argparse, fnmatch, hashlib, json, os, re, shutil, signal, stat, subprocess, sys, tempfile, time

GROS = 20 << 20
IGNORES = (".git", "__pycache__", ".pytest_cache")
D_OFFICE = [f"*/{x}/*" for x in IGNORES]


def dit(texte): print(texte, file=sys.stderr, flush=True)


# --- ce dont dépend l'essai ---

def empreinte(f, exact):
    """Ce qui change quand le fichier change : son contenu ; pour un très gros fichier, sa taille et ses dates."""
    lien = "-> " + os.readlink(f) if os.path.islink(f) else ""
    try: s = os.stat(f)
    except OSError: return "absent" + lien
    # st_ctime : date que « touch » ne sait pas remettre en arrière
    dates = f"{s.st_size}:{s.st_mtime_ns}:{s.st_ctime_ns}"
    if stat.S_ISDIR(s.st_mode): return ("dossier" if os.access(f, os.R_OK | os.X_OK) else "illisible " + dates) + lien
    if not stat.S_ISREG(s.st_mode): return "tube ou appareil" + lien        # le lire bloquerait
    x = ("x" if s.st_mode & 0o111 else "-") + lien
    if s.st_size > GROS and not exact: return x + dates
    h = hashlib.sha256()
    try:
        with open(f, "rb") as d:
            for b in iter(lambda: d.read(1 << 20), b""): h.update(b)
    except OSError: return "illisible " + dates
    return x + h.hexdigest()[:24]


def marche(d):
    """Tout ce qui est sous d. Un dossier atteint par deux chemins n'est parcouru qu'une fois (liens en boucle)."""
    vus = set()
    for r, ds, fs in os.walk(d, followlinks=True):
        v = os.path.realpath(r)
        if v in vus: ds[:] = []; continue
        vus.add(v); ds[:] = sorted(x for x in ds if x not in IGNORES)
        for x in ds + fs: yield os.path.join(r, x)


def du_depot(nom):
    def git(*a): return subprocess.run(["git", *a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try: r = git("rev-parse", "--show-toplevel")
    except OSError: r = None
    if not r or r.returncode: raise SystemExit(f"{nom} : pas de dépôt git ici, dire de quoi dépend l'essai avec --dep")
    haut = os.fsdecode(r.stdout).rstrip("\n")
    r = git("-C", haut, "ls-files", "-coz", "--exclude-standard")
    if r.returncode: raise SystemExit(f"{nom} : git ne sait pas donner la liste des fichiers, utiliser --dep")
    for f in r.stdout.split(b"\0"):
        if f:
            f = os.path.join(haut, os.fsdecode(f)); yield f
            if os.path.isdir(f): yield from marche(f)


def fichiers(o, cmd):
    if not o.dep: yield from du_depot(o.nom)
    for d in o.dep:
        if not os.path.exists(d): raise SystemExit(f"{o.nom} : {d} n'existe pas")
        yield d
        if os.path.isdir(d): yield from marche(d)
    for a in cmd:                                # « essai.sh », « --conf=x.json », « bash -c "./essai.sh | tail" »
        sans_sorties = re.sub(r">+\s*\S+", " ", a)
        for mot in [a] + re.split(r"[\s;|&<>()='\"]+", sans_sorties):
            if os.path.isfile(mot): yield mot


def etat(o, cmd):
    motifs = D_OFFICE + o.exclut; e = {}
    for f in fichiers(o, cmd):
        a = os.path.abspath(f)
        noms = (a, f, a + "/", f + "/") if os.path.isdir(a) else (a, f)     # '*/bin/*' écarte aussi « bin » lui-même
        if a not in e and not any(fnmatch.fnmatch(n, m) for n in noms for m in motifs): e[a] = empreinte(a, o.exact)
    p = shutil.which(cmd[0])
    e["(commande)"] = json.dumps(cmd); e["(programme)"] = p and os.path.realpath(p) + " " + empreinte(p, o.exact)
    for v in o.env: e[f"(variable {v})"] = hashlib.sha256(os.fsencode(os.environ.get(v, "(vide)"))).hexdigest()[:24]
    e["(exigences)"] = json.dumps([o.attendu, o.interdit])
    return e


def differences(a, b): return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def court(l):
    l = [os.path.relpath(x) if x.startswith(os.sep) else x for x in l]
    return ", ".join(l[:3]) + (f" et {len(l)-3} autres" if len(l) > 3 else "")


def previent(o, cmd):
    """Dit ce qui rendrait un « déjà bon » trompeur. Rend vrai si le succès ne doit pas être retenu."""
    suivis = [os.path.join(os.path.realpath(d), "") for d in o.dep]
    for a in cmd[1:]:
        if suivis and os.path.isdir(a) and not os.path.join(os.path.realpath(a), "").startswith(tuple(suivis)):
            dit(f"{o.nom} : attention, le dossier « {a} » est dans la commande mais pas suivi. S'il compte : --dep {a}")
    shell = os.path.basename(cmd[0]) in ("sh", "bash", "dash", "zsh") and any(re.fullmatch(r"-\w*c", x) for x in cmd); tout = " ".join(cmd)
    return shell and not o.attendu and "pipefail" not in tout and bool(re.search(r"(?<!\|)\|(?!\|)", tout))


# --- la mémoire : {"etat": empreintes du dernier succès, ou None après un échec, "date", "duree"} ---

def lit_memo(f):
    try:
        with open(f, encoding="utf-8") as d: m = json.load(d)
        if isinstance(m["etat"], (dict, type(None))) and m["date"] + m["duree"] >= 0: return m
    except (OSError, ValueError, KeyError, TypeError): pass
    return {"etat": None, "date": 0, "duree": 0}


def oublie(f):
    try: os.remove(f)
    except OSError: pass


def ecrit_memo(f, etat, duree):
    tmp = f"{f}.{os.getpid()}"
    try:
        with open(tmp, "w", encoding="utf-8") as d: json.dump({"date": time.time(), "duree": duree, "etat": etat}, d)
        os.replace(tmp, f)
    except OSError as e: oublie(tmp); oublie(f); dit(f"résultat pas retenu : {e}")


def lance(cmd, garde):
    """Lance la commande, rend (code, sortie). Si garde : montre la sortie au fil de l'eau et la rend.
    Passe par un fichier, pas par un tuyau : un programme resté en fond ne bloque rien."""
    try: ecrit = tempfile.TemporaryFile() if garde else None
    except OSError as e: dit(f"dossier temporaire inutilisable : {e}"); return 126, ""
    try: p = subprocess.Popen(cmd, stdout=ecrit, stderr=subprocess.STDOUT if garde else None)
    except FileNotFoundError: dit(f"commande introuvable : {cmd[0]}"); return 127, ""
    except OSError as e: dit(f"commande impossible à lancer : {e}"); return 126, ""
    recus = []
    def transmet(n, _): recus.append(n); p.send_signal(n)
    for s in ("SIGINT", "SIGTERM", "SIGHUP"):
        if hasattr(signal, s) and signal.getsignal(getattr(signal, s)) != signal.SIG_IGN: signal.signal(getattr(signal, s), transmet)
    tout = b""; fini = False
    while garde and not fini:
        fini = p.poll() is not None              # regardé AVANT de lire : la fin de la sortie n'est jamais perdue
        ecrit_jusque = os.fstat(ecrit.fileno()).st_size
        if ecrit_jusque > len(tout):
            b = os.pread(ecrit.fileno(), ecrit_jusque - len(tout), len(tout)); tout += b
            try: sys.stdout.buffer.write(b); sys.stdout.flush()
            except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), 1)      # « | head » est parti
        elif not fini: time.sleep(.05)
    c = p.wait()
    # arrêté de l'extérieur : jamais un succès, même si la commande finit proprement
    return 128 + recus[0] if recus else 128 - c if c < 0 else c, tout.decode("utf-8", "replace")


def main():
    a = sys.argv[1:]; i = a.index("--") if "--" in a else len(a); cmd = a[i + 1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nom"); p.add_argument("--exact", action="store_true"); p.add_argument("--tout", action="store_true"); p.add_argument("--perime", type=float)
    for x in ("--dep", "--exclut", "--env", "--attendu", "--interdit"): p.add_argument(x, action="append", default=[])
    o = p.parse_args(a[:i])
    if not cmd: p.error("il manque « -- COMMANDE »")
    if "" in o.attendu + o.interdit + o.dep: p.error("texte ou chemin vide (variable non remplie ?)")
    d = os.environ.get("DEJA_BON") or os.path.join(os.path.expanduser("~"), ".cache", "deja-bon")
    memo = os.path.join(d, re.sub(r"[^\w.-]", "_", o.nom)[:60] + "-" + hashlib.sha256(os.fsencode(f"{os.getcwd()}\0{o.nom}")).hexdigest()[:10] + ".json")
    try: avant = etat(o, cmd)
    except SystemExit as e: dit(e); return 2
    suivis = sum(1 for k, v in avant.items() if not k.startswith("(") and not v.startswith("dossier"))
    if not suivis: dit(f"{o.nom} : aucun fichier suivi, vérifier --dep et --exclut"); return 2

    try: os.makedirs(d, exist_ok=True); inscriptible = os.access(d, os.W_OK | os.X_OK)
    except OSError: inscriptible = False
    if not inscriptible: dit(f"{o.nom} : mémoire non inscriptible ({d}) : l'essai est joué, rien n'est retenu")
    m = lit_memo(memo) if inscriptible else {"etat": None}
    if m["etat"] and not o.tout and os.environ.get("TOUT", "") in ("", "0"):
        diff = differences(m["etat"], avant); age = (time.time() - m["date"]) / 3600
        if not diff and (o.perime is None or 0 <= age <= o.perime):
            print(f"{o.nom} : déjà bon, rien n'a changé depuis le {time.strftime('%d/%m %H:%M', time.localtime(m['date']))} ({suivis} fichiers suivis, {m['duree']:.1f} s épargnées)"); return 0
        dit(f"{o.nom} : rejoué, " + (f"changé : {court(diff)}" if diff else "résultat périmé"))
    if m["etat"]: oublie(memo)                   # avant de lancer : une coupure brutale ne laisse pas un vieux succès
    tube = previent(o, cmd)

    sys.stdout.flush(); debut = time.time(); t = time.monotonic(); code, sortie = lance(cmd, bool(o.attendu or o.interdit)); t = time.monotonic() - t
    if not code:
        faute = next((f"« {x} » n'est pas dans la sortie" for x in o.attendu if x not in sortie), None) or next((f"« {x} » est dans la sortie" for x in o.interdit if x in sortie), None)
        if faute: dit(f"{o.nom} : RATÉ, code 0 mais {faute}"); code = 1
    if code:
        if inscriptible: ecrit_memo(memo, None, t)
        return code
    if not inscriptible: return 0
    try: diff = differences(avant, etat(o, cmd))
    except SystemExit as e: diff = [str(e)]
    m = lit_memo(memo)
    if tube: dit(f"{o.nom} : réussi mais pas retenu, un tube « | » peut cacher l'erreur de l'essai : ajouter « set -o pipefail; » ou --attendu")
    elif diff: dit(f"{o.nom} : réussi mais pas retenu, changé pendant l'essai : {court(diff)} (si c'est l'essai qui l'écrit : --exclut)")
    elif m["etat"] is None and m["date"] > debut: dit(f"{o.nom} : réussi mais pas retenu, le même essai lancé ailleurs vient de rater")
    else: ecrit_memo(memo, avant, t)
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")      # un nom mal codé n'arrête rien
    sys.exit(main())
