#!/usr/bin/env python3
"""ou-passe-le-temps.py : où part le temps d'un développement, avant de toucher à quoi que ce soit.

  1. Transcriptions d'agents (fichiers .jsonl de Claude Code, ou dossiers qui en contiennent)
       ou-passe-le-temps.py DOSSIER_OU_FICHIER... [--depuis HEURES]
  2. Sans transcription : chronométrer ses commandes, puis lire la liste
       ou-passe-le-temps.py --note temps.tsv -- COMMANDE...      (rend le code de la commande)
       ou-passe-le-temps.py temps.tsv
     Une liste faite à la main convient aussi : « secondes<TAB>commande » par ligne.
     --note relève aussi le temps de calcul (pas sous Windows) : une commande longue qui ne calcule presque pas est
     signalée « dort ou attend ». Avec une file d'attente, mettre --note APRÈS elle : file-places.py -- … --note F -- COMMANDE

  --essais "expression"      ce qui lance les essais dans CE projet (le moteur, un script maison…), répétable
  --regle "nom=expression"   classer d'abord ainsi les commandes qui contiennent l'expression (répétable)
  --depuis HEURES            seulement les fichiers modifiés depuis ce nombre d'heures
  --longues N                nombre de commandes longues affichées (8)

Le classement se fait par mots-clés : il est approximatif. Donner --essais et --regle pour les outils du projet,
puis regarder la liste des plus longues pour voir si elles sont bien rangées.
Compté comme attente : aussi le temps d'une autorisation à donner. Ce qui tourne en arrière-plan n'est pas
compté comme attente, sauf si l'agent s'arrête jusqu'à la notification. Une machine en veille est comptée en réflexion.
La sortie montre des commandes : la relire avant de la partager. Rien n'est envoyé nulle part.
Python 3.8 ou plus, sans dépendance. Lecture seule. Essayé sous Linux ; rien de propre à Linux dedans.
"""
import argparse, collections, glob, json, os, re, signal, subprocess, sys, time
from datetime import datetime

ESSAI, FILE, DORT = "essais et contrôles", "attendre son tour dans la file", "attendre sans rien faire (sleep)"
FOND, AGENT, PERSONNE = "attendre une tâche de fond", "attendre un autre agent", "attendre une personne"
FABRIQUE, COPIE, CALCUL = "fabrication et installation", "copies et réseau", "autres scripts et calculs"
LONG, PART = 5, 4                          # « dort ou attend » : au moins 5 s, dont moins d'un quart à calculer
REGLES = [
    (ESSAI, r"\b(pytest|unittest|jest|vitest|playwright|cypress|phpunit|pest|paratest|ctest|mocha|rspec|phpstan|eslint|mypy)\b"
            r"|\b(dotnet|cargo|go|npm|pnpm|yarn|bun|mvn|gradlew?|make|composer|artisan)\s+(run\s+)?(test|check|lint)|--headless|node --test"
            r"|(^|[;&|(]\s*)(timeout\s+\S+\s+)?(bash |sh |python3? |node |php )?\S*(test|essai|bench|banc|verif|controle)\S*\.(sh|py|js|mjs|ts|php)\b"),
    (DORT, r"(^|[;&|]|\bdo\b|\bthen\b)\s*sleep\s+\d|\btail\s+--pid|\bpgrep\b.*\bsleep\b"),
    (FABRIQUE, r"\b(npm|pnpm|yarn|bun|pip3?|composer|cargo|dotnet|go|docker|gradlew?|mvn|ng|vite|webpack)\s+(run\s+)?(ci|install|build|restore|publish|package|compile|add)\b"
               r"|\b(make|cmake|ninja|tsc|gcc|g\+\+|clang|scons)\b|--export|--import"),
    (COPIE, r"\b(rsync|scp|curl|wget|sftp)\b|\bgit\s+(clone|fetch|pull|push)\b|\bcp\s+-\w*[ar]"),
    (CALCUL, r"\b(python3?|node|php|ruby|perl|dotnet|java)\b"),
]


def sans_texte_colle(c):
    """Retire le contenu des fichiers écrits dans la commande (<<MOT … MOT) : ce n'est pas exécuté."""
    return re.sub(r"<<-?\s*(['\"]?)(\w+)\1(.*?)\n.*?\n\s*\2\b", r"<<\2 \3", c, flags=re.S)


def classe(outil, commande, regles):
    if outil in ("Read", "Grep", "Glob", "NotebookRead"): return "lire des fichiers"
    if outil in ("Edit", "Write", "MultiEdit", "NotebookEdit"): return "écrire des fichiers"
    if outil in ("Agent", "Task"): return AGENT
    if outil in ("Monitor", "TaskOutput", "BashOutput"): return FOND
    if outil not in ("Bash", "PowerShell"): return "autres outils"
    c = sans_texte_colle(commande)
    for nom, motif in regles:
        if re.search(motif, c, re.M): return nom
    return "petites commandes"


def textes(contenu):
    if isinstance(contenu, str): return contenu
    if isinstance(contenu, list): return "\n".join(x.get("text", "") for x in contenu if isinstance(x, dict) and isinstance(x.get("text"), str))
    return ""


def lit_transcription(chemin, regles):
    """Rend (durée totale, intervalles, commandes, passages identiques sans écriture)."""
    pend, inter, cmds, vus = {}, [], [], {}
    debut = fin = dernier = None; dernier_type = ""; ecritures = 0
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            try: j = json.loads(ligne); t = datetime.fromisoformat(j["timestamp"].replace("Z", "+00:00")).timestamp()
            except (ValueError, KeyError, TypeError, AttributeError): continue
            if j.get("type") not in ("assistant", "user"): continue
            m = j.get("message"); c = m.get("content") if isinstance(m, dict) else None
            # départ à la première réponse de l'agent : son premier message peut porter une date bien plus ancienne
            if debut is None:
                if j["type"] != "assistant": continue
                debut = fin = t
            fin = max(fin, t)
            blocs = [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []
            reponse = False
            for x in blocs:
                if x.get("type") == "tool_use":
                    i = x.get("input") if isinstance(x.get("input"), dict) else {}
                    pend[x.get("id")] = (t, x.get("name", ""), str(i.get("command", "")), str(i.get("description", "")))
                    if x.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit"): ecritures += 1
                elif x.get("type") == "tool_result":
                    reponse = True
                    if x.get("tool_use_id") not in pend: continue
                    a, outil, cmd, desc = pend.pop(x["tool_use_id"]); k = classe(outil, cmd, regles)
                    att = re.findall(r"file : (?:parti|abandon) après (\d+(?:\.\d+)?) s", textes(x.get("content")))
                    att = min(sum(map(float, att)), t - a)         # une commande peut passer plusieurs fois par la file
                    if att: inter.append((a, a + att, FILE))
                    inter.append((a + att, t, k))
                    pour_rien = bool(cmd) and k == ESSAI and vus.get(cmd) == ecritures
                    if cmd: vus[cmd] = ecritures
                    cmds.append((t - a, k, cmd or desc or outil, pour_rien))
            if j["type"] == "user" and not reponse and dernier_type == "assistant" and not j.get("isMeta") and dernier is not None:
                inter.append((dernier, t, FOND if "<task-notification>" in textes(c) else PERSONNE))
            dernier, dernier_type = fin, j["type"]
    return ((fin - debut) if debut is not None else 0), inter, cmds


def couvre(inter):
    """Temps réellement couvert : deux outils lancés ensemble ne comptent pas double."""
    u, bout = collections.Counter(), float("-inf")
    for a, b, k in sorted(inter, key=lambda x: (x[0], -x[1])):   # partis ensemble : c'est le plus long qu'on attend
        d = b - max(a, bout)
        if d > 0: u[k] += d; bout = b
    return u


def lit_liste(chemin, regles):
    """Rend (intervalles, commandes, celles qui dorment ou attendent, nombre de celles qu'on ne peut pas juger)."""
    inter, cmds, dorment, flous = [], [], [], 0; t = 0.0
    for n, l in enumerate(open(chemin, encoding="utf-8", errors="replace"), 1):
        if not l.strip() or l.startswith("#"): continue
        p = l.rstrip("\n").split("\t"); calcul = None
        try:
            if len(p) >= 5 and re.fullmatch(r"calcul=\d+\.\d+", p[3]): calcul = float(p.pop(3)[7:])     # absent des anciennes notes
            if len(p) >= 4: a, d, cmd = float(p[0]), float(p[1]), "\t".join(p[3:])
            else: a, d, cmd = t, float(p[0].replace(",", ".")), p[1]
        except (ValueError, IndexError): sys.exit(f"{chemin}, ligne {n} : attendu « secondes<TAB>commande »")
        t = a + d; k = classe("Bash", cmd, regles); inter.append((a, a + d, k)); cmds.append((d, k, cmd, False))
        if calcul is None or d < LONG or calcul >= d / PART: continue
        # l'attente dans la file n'est pas un sommeil ; une commande coupée perd le calcul de ses enfants
        if k == FILE or "file-places" in cmd or p[2] == "124" or re.fullmatch(r"1(29|[345]\d)", p[2]): flous += 1
        else: dorment.append((d, calcul, cmd))
    return inter, cmds, dorment, flous


def duree(s): return f"{s:.1f} s" if s < 90 else f"{s/60:.1f} min" if s < 5400 else f"{s/3600:.1f} h"


def note(fichier, cmd):
    a = time.time(); m = time.monotonic(); c = os.times()
    try:
        p = subprocess.Popen(cmd)
        for s in (signal.SIGTERM, signal.SIGINT): signal.signal(s, lambda n, _: p.send_signal(n))     # une commande coupée est notée aussi
        code = p.wait()
    except FileNotFoundError: print(f"commande introuvable : {cmd[0]}", file=sys.stderr); code = 127
    except OSError as e: print(f"commande impossible à lancer : {e}", file=sys.stderr); code = 126
    code = 128 - code if code < 0 else code; e = os.times()
    calcul = e.children_user + e.children_system - c.children_user - c.children_system       # la commande et les enfants qu'elle a attendus
    calcul = "" if os.name == "nt" else f"calcul={calcul:.2f}\t"                               # Windows rend toujours 0
    try:
        with open(fichier, "a", encoding="utf-8", errors="replace") as f:
            f.write(f"{a:.2f}\t{time.monotonic()-m:.2f}\t{code}\t{calcul}{' '.join(' '.join(cmd).split())}\n")
    except OSError as e: print(f"durée pas notée : {e}", file=sys.stderr)      # le code de la commande compte plus que la note
    return code


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["--note"]:
        if len(argv) < 4 or argv[2] != "--": sys.exit("usage : --note FICHIER.tsv -- COMMANDE...")
        return note(argv[1], argv[3:])
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sources", nargs="+"); p.add_argument("--regle", action="append", default=[]); p.add_argument("--essais", action="append", default=[])
    p.add_argument("--depuis", type=float); p.add_argument("--longues", type=int, default=8)
    o = p.parse_args(argv); regles = []
    for r in o.regle + [f"{ESSAI}={x}" for x in o.essais]:
        nom, _, motif = r.partition("=")
        if not motif: p.error(f"règle sans « = » : {r}")
        try: re.compile(motif)
        except re.error as e: p.error(f"règle illisible : {r} ({e})")
        regles.append((nom, motif))
    regles += REGLES
    fichiers = []
    for s in o.sources:
        if os.path.isdir(s): fichiers += glob.glob(os.path.join(glob.escape(s), "**", "*.jsonl"), recursive=True)
        elif os.path.isfile(s): fichiers.append(s)
        else: p.error(f"introuvable : {s}")
    fichiers = sorted(f for f in set(fichiers) if os.path.isfile(f))
    if o.depuis: fichiers = [f for f in fichiers if os.path.getmtime(f) > time.time() - o.depuis * 3600]
    if not fichiers: p.error("aucun fichier à lire")

    total, n_ag, u, cmds, listes, dorment, flous = 0.0, 0, collections.Counter(), [], 0, [], 0
    for f in fichiers:
        if f.endswith(".jsonl"):
            t, inter, c = lit_transcription(f, regles)
            if not t: continue
            n_ag += 1
        else: inter, c, z, n = lit_liste(f, regles); dorment += z; flous += n; t = sum(couvre(inter).values()); listes += 1
        total += t; u.update(couvre(inter)); cmds += c
    actif = total - u.pop(PERSONNE, 0)
    if actif <= 0: sys.exit("rien de mesurable dans ces fichiers")
    quoi = " et ".join(x for x in (f"{n_ag} transcription(s)" if n_ag else "", f"{listes} liste(s)" if listes else "") if x)
    print(f"{quoi} : {duree(actif)} cumulées" + (f", plus {duree(total-actif)} à attendre une personne (hors calcul)" if total - actif > 1 else ""))
    nb = collections.Counter(k for _, k, _, _ in cmds)
    for k, v in u.most_common(): print(f"  {100*v/actif:3.0f} %  {duree(v):>9}  {nb[k] or '':>5}  {k}")
    if n_ag: print(f"  {100*(actif-sum(u.values()))/actif:3.0f} %  {duree(actif-sum(u.values())):>9}         réfléchir et écrire (le reste)")

    rejoues = [x for x in cmds if x[3]]; memes = collections.Counter(c for _, k, c, _ in cmds if k == ESSAI)
    plus = sum(v - 1 for v in memes.values() if v > 1)
    if plus: print(f"\nessais relancés avec la même commande : {plus}" + (f", dont {len(rejoues)} sans fichier modifié par l'outil d'écriture entre les deux ({duree(sum(x[0] for x in rejoues))}, au plus : une écriture par commande n'est pas vue)" if n_ag else ""))
    print("\nplus longues commandes :")
    for d, k, c, _ in sorted(cmds, reverse=True)[:o.longues]: print(f"  {duree(d):>9}  [{k}] {' '.join(c.split())[:100]}")

    part = lambda k: u.get(k, 0) / actif; pistes = []
    if dorment:
        print("\ndort ou attend (longue, moins d'un quart du temps à calculer) :")
        for d, x, c in sorted(dorment, reverse=True)[:o.longues]: print(f"  {duree(d):>9}  dont {duree(x)} de calcul  {' '.join(c.split())[:100]}")
        pistes.append(f"dort ou attend, {len(dorment)} commande(s), {duree(sum(x[0] for x in dorment))} : trouver quoi avant d'optimiser un calcul (sommeil caché, délai fixe, réseau, verrou, autre programme). "
                      "Godot sans fenêtre : references/godot-essais.md, point 3 (sommeil caché). Pas vu, donc fausse alerte possible : le calcul d'un programme détaché, d'un serveur, d'un conteneur ou d'une autre machine ; une machine surchargée")
    if flous: print(f"\npas jugées : {flous} commande(s) longue(s) avec peu de calcul, passées par la file (mettre --note après elle) ou coupées")
    if part(ESSAI) > .2:
        ess = sorted(d for d, k, _, _ in cmds if k == ESSAI)
        pistes.append(f"essais {100*part(ESSAI):.0f} % (moitié au-dessus de {duree(ess[len(ess)//2])}) : cas 1 et 3 si chaque essai est long, cas 6 s'ils sont trop larges")
    if plus and (not n_ag or sum(x[0] for x in rejoues) > .03 * actif): pistes.append("essais relancés à l'identique : cas 2")
    if part(FILE) > .05: pistes.append("file d'attente : cas 4")
    if part(DORT) + part(FOND) + part(AGENT) > .05: pistes.append("attente sans rien faire : cas 5")
    if part(FABRIQUE) > .15: pistes.append("fabrication : cas 1 (garder les caches) et cas 3 (morceaux)")
    print("\npistes (à vérifier, ce ne sont pas des preuves) :" if pistes else "\naucun poste ne domine : l'optimisation rapportera peu.")
    for x in pistes: print("  -", x)
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")      # une commande mal codée n'arrête rien
    try: sys.exit(main())
    except BrokenPipeError: os._exit(0)
