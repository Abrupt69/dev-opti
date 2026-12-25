#!/bin/bash
# Sur le machine source : attend ce que le joueur écrit dans le jeu (F12), l'affiche avec sa photo. attends-demande.sh <dernier numéro lu>
D=${EN_DIRECT:-/srv/en-direct}; N=${1:-0}; F=$D/demandes.jsonl
until [ "$(cat "$F" 2>/dev/null | wc -l)" -gt "$N" ]; do sleep 1; done
sleep 1; tail -n +$((N+1)) "$F"; echo "--- photos : $D/vues/<n>.jpg ; à relancer avec : attends-demande.sh $(wc -l < "$F")"
