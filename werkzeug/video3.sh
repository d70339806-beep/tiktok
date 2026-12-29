#!/bin/bash
# video3.sh NNN : wie video.sh, aber für 3D-Folgen. Dauert ca. 20-30 Min.: IMMER im Hintergrund starten (nohup … > video.log &) und auf "FERTIG" warten.
set -e; W="$(cd "$(dirname "$0")" && pwd)"; cd "$W/../folgen/$1"
N=$(python3 -c "import json;print(round(json.load(open('s.json'))['T']*30))"); H=$((N/2))
rm -f seg0.mp4 seg1.mp4
python3 "$W/3d/r3.py" 0 0 $H & A=$!; python3 "$W/3d/r3.py" 1 $H $N & B=$!; wait $A; wait $B
NUR_TON=1 "$W/video.sh" "$1"; echo FERTIG
