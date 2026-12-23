#!/bin/bash
# ton.sh NNN : Stimmen, Musik, s.json fuer folgen/NNN (dauert ca. 5 Minuten)
set -e; cd "$(dirname "$0")/../folgen/$1"; ../../werkzeug/env/bin/python audio.py 2>err.txt || { tail -8 err.txt; exit 1; }
python3 -c "
import json
for i,o in enumerate(json.load(open('s.json'))['shots']):print(i,o['who'],o['t'],o['d'],' '.join(w[0] for w in o['words']))"
