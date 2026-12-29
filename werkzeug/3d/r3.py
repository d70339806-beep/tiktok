"""3D-Bilder: im Folgenordner aufrufen. python3 ../../werkzeug/3d/r3.py p ZEIT ... (Standbilder) | v (ganzes Video -> seg0.mp4, seg1.mp4)"""
import sys,json,base64,subprocess,os
from playwright.sync_api import sync_playwright
def lauf(mode,rest):
    D=json.load(open('s.json'))
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--allow-file-access-from-files']);g=b.new_page();g.on('pageerror',lambda e:print('FEHLER',e,flush=True));g.on('console',lambda m:m.type=='error' and print('KONSOLE',m.text,flush=True))
        g.goto('file://'+os.path.abspath('page.html'));g.evaluate("d=>{D=d}",D);g.evaluate("document.fonts.load('700 50px Poppins')")
        J=lambda t:base64.b64decode(g.evaluate("t=>{draw(t);return c.toDataURL('image/jpeg',.93).split(',')[1]}",t))
        if mode=='p':
            for k,t in enumerate(map(float,rest)):open(f'p{k:02}.jpg','wb').write(J(t))
            return
        a,z=int(rest[0]),int(rest[1]);o=f'seg{mode}.mp4'
        f=subprocess.Popen(f'ffmpeg -y -loglevel error -f mjpeg -framerate 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset veryfast -crf 18 -threads 1 -colorspace bt709 -color_primaries bt709 -color_trc bt709 t{o}',shell=True,stdin=subprocess.PIPE)
        for n in range(a,z):
            f.stdin.write(J(n/30))
            if n%150==0:print(mode,n,'von',z,flush=True)
        f.stdin.close();assert f.wait()==0;os.rename('t'+o,o)
if __name__=='__main__':lauf(sys.argv[1],sys.argv[2:])
