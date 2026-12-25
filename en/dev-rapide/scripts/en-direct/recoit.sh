#!/bin/bash
# Sur le portable : à côté du jeu ouvert avec --en-direct=<dossier>. Va chercher chaque envoi, renvoie l'état.
D=$1; R=${2:-source:/srv/en-direct}; H=${R%%:*}; C=${R#*:}; mkdir -p "$D/neuf"
O="-o ControlMaster=auto -o ControlPath=${XDG_RUNTIME_DIR:-/tmp}/en-direct -o ControlPersist=60 -o ServerAliveInterval=15"
( while sleep 1; do for f in reponse.json etat.json; do [ "$D/$f" -nt "$D/.$f" ] && touch "$D/.$f" && scp -q $O "$D/$f" "$H:$C/$f"; done
  [ -s "$D/demandes.jsonl" ] && [ "$D/demandes.jsonl" -nt "$D/.dem" ] && { touch -r "$D/demandes.jsonl" "$D/.dem.t"; [ -d "$D/vues" ] && rsync -a -e "ssh $O" "$D/vues" "$R/"; rsync -a -e "ssh $O" "$D/demandes.jsonl" "$R/" && touch -r "$D/.dem.t" "$D/.dem"; }
done ) & trap "kill $!" EXIT
while :; do
  ssh $O "$H" "mkdir -p $C; v=; while :; do n=\$(cat $C/num 2>/dev/null).\$(stat -c %s $C/journal.txt 2>/dev/null); [ \"\$n\" != \"\$v\" ] && { v=\$n; echo \"\$n\"; }; sleep 0.3; done" | while read -r n; do
    [ -n "$n" ] || continue
    rsync -a -e "ssh $O" "$R/journal.txt" "$D/" 2>/dev/null
    rsync -a -e "ssh $O" "$R/neuf/" "$D/neuf/" && rsync -a -e "ssh $O" "$R/envoi.json" "$D/envoi.tmp" && mv "$D/envoi.tmp" "$D/envoi.json"
  done
  sleep 3
done
