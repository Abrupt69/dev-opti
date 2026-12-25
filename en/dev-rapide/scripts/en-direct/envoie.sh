#!/bin/bash
# Sur le machine source : envoie un changement au jeu ouvert chez le joueur.
#   envoie.sh <dossier du jeu> "ce qui change" fichier [fichier…]       chemins depuis le dossier du jeu
#   REGLES='[["res://scripts/x.gd","vitesse",2.0]]' envoie.sh <jeu> "ce qui change"
# Chaque script est lu par Godot avant de partir. Puis on attend la réponse du jeu (30 s au plus).
J=$1; NOM=$2; shift 2; D=${EN_DIRECT:-/srv/en-direct}; G=${GODOT:-godot}
mkdir -p "$D/neuf"; exec 9>"$D/verrou"; flock 9
for f in "$@"; do
  [ -f "$J/$f" ] || { echo "absent : $f"; exit 1; }
  case $f in *.gd) XDG_DATA_HOME=$(mktemp -d) timeout 60 "$G" --headless --audio-driver Dummy --path "$J" --check-only -s "res://$f" 2>&1 | grep -E "Parse Error|Compile Error" && { echo "refusé avant l'envoi : $f"; exit 1; };; esac
  mkdir -p "$D/neuf/$(dirname "$f")"; cp "$J/$f" "$D/neuf/$f"
done
N=$(( $(cat "$D/num" 2>/dev/null || echo 0) + 1 )); rm -f "$D/reponse.json"
python3 - "$D" "$N" "$NOM" "${REGLES:-[]}" "$@" <<'P'
import json,sys,os
d,n,nom,r,*f=sys.argv[1:]
open(d+'/envoi.tmp','w').write(json.dumps({"num":int(n),"nom":nom,"fichiers":f,"regles":json.loads(r)},ensure_ascii=False)); os.replace(d+'/envoi.tmp',d+'/envoi.json')
P
echo $N > "$D/num"
for i in $(seq 60); do grep -q "\"num\":$N[,}.]" "$D/reponse.json" 2>/dev/null && { cat "$D/reponse.json"; echo; exit; }; sleep 0.5; done
echo "envoyé, pas de réponse : le jeu n'est pas ouvert en direct"
