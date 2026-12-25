#!/bin/bash
# Écrit une ligne dans la petite boîte du jeu ouvert chez le joueur : dit.sh "en cours : je baisse le brouillard"
D=${EN_DIRECT:-/srv/en-direct}; mkdir -p "$D"; printf '%s\n' "${*//$'\n'/ }" >> "$D/journal.txt"
