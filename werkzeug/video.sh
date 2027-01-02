#!/bin/bash
# video.sh NNN : rendern, Ton auf -14 LUFS, pruefen -> videos/obstdrama-NNN.mp4
set -e; W="$(cd "$(dirname "$0")" && pwd)"; cd "$W/../folgen/$1"; O="$W/../videos/obstdrama-$1.mp4"
N=$(python3 -c "import json;print(round(json.load(open('s.json'))['T']*30))"); H=$((N/2))
if [ -z "$NUR_TON" ]; then python3 r.py 0 0 $H & A=$!; python3 r.py 1 $H $N & B=$!; wait $A; wait $B; fi
printf "file seg0.mp4\nfile seg1.mp4\n" > l.txt
F=$(ffmpeg -hide_banner -i a.wav -af loudnorm=I=-14:TP=-2:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' | python3 -c "import json,sys;d=json.load(sys.stdin);print(f\"loudnorm=I=-14:TP=-2:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
ffmpeg -y -loglevel error -f concat -i l.txt -i a.wav -map 0:v -map 1:a -c:v copy -af "$F,aresample=192000,alimiter=limit=.58:level=false:attack=4:release=80,aresample=48000" -c:a aac -b:a 256k -movflags +faststart -shortest "$O"
ffprobe -v error -show_entries stream=codec_name,width,height,duration -of compact "$O"
ffmpeg -y -loglevel error -i "$O" -ac 1 -ar 44100 chk.wav
PYTHONPATH="$W" "$W/env/bin/python" - 2>/dev/null <<'P'
import json,soundfile as sf,sprich as s,difflib
x,_=sf.read('chk.wav');D=json.load(open('s.json'));print('Laenge',D['T'],'OK' if D['T']>61 else 'ZU KURZ')
for o in D['shots']:
    if o['words'] and o['who']!='A':
        t=' '.join(w[0] for w in o['words']);h=s.hear(x[int(o['t']*44100):int((o['t']+o['d'])*44100)])[0];r=difflib.SequenceMatcher(None,s.N(t),s.N(h)).ratio();print('ok ' if r>.75 else 'PRUEFEN',f'{r:.2f}',t,'->',h)
P
