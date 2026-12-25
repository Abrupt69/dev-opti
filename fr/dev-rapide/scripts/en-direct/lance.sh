#!/bin/bash
# le jeu, bêta en direct : prend les nouveautés sur la machine source, ouvre le jeu, et le garde relié pendant qu'on joue.
# La machine source éteint ou absent : le jeu s'ouvre quand même, avec les derniers fichiers reçus.
F="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; D="$F/direct"; R=source:/srv/en-direct
exec 9>"$D/verrou"; flock -n 9 || exit 0      # déjà ouvert
dit() { command -v notify-send >/dev/null && notify-send -a "le jeu" -i "$F/jeu/images/icone.png" "le jeu" "$1"; echo "$(date +%T) $1"; }
exec >>"$D/journal-lanceur.txt" 2>&1
rm -f "$D"/{reponse,etat}.json
if e=$(ssh -o BatchMode=yes -o ConnectTimeout=3 source 'test -f /srv/projet/VERSION.txt && { test -e /srv/projet/.pas-pret && echo attend || echo pret; }'); then
	n=0      # .pas-pret : un gros versement est en cours là-bas, on joue avec les fichiers déjà reçus, mais relié
	[ "$e" = pret ] && n=$(rsync -a --out-format=%n --exclude /.git --exclude /outils --exclude /sorties --exclude /log source:/srv/projet/ "$F/jeu/" | grep -vc '/$')
	rsync -a "$R/envoi.json" "$R/journal.txt" "$D/" 2>/dev/null
	[ "$n" -gt 0 ] && dit "$n fichiers mis à jour"
	setsid "$F/recoit.sh" "$D" "$R" 9>&- & L=$!
	trap 'kill -- -$L 2>/dev/null' EXIT      # tout le groupe : la liaison ne reste pas ouverte après le jeu
else
	dit "machine source absente : le jeu s'ouvre sans le direct"
fi
"$F/godot" --path "$F/jeu" "$@" -- --sans-film "--en-direct=$D"
