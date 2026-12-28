import sys,json,base64,subprocess,os
from playwright.sync_api import sync_playwright
D=json.load(open('s.json'));mode=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page();g.goto('file://'+os.path.abspath('page.html'));g.evaluate("d=>{D=d}",D);g.evaluate("document.fonts.load('700 50px Poppins')")
    J=lambda t:base64.b64decode(g.evaluate("t=>{draw(t);return c.toDataURL('image/jpeg',.93).split(',')[1]}",t))
    if mode=='p':
        for k,t in enumerate(map(float,sys.argv[2:])):open(f'p{k:02}.jpg','wb').write(J(t))
    else:
        a,z=int(sys.argv[2]),int(sys.argv[3]);o=f'seg{mode}.mp4'
        f=subprocess.Popen(f'ffmpeg -y -loglevel error -f mjpeg -framerate 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset veryfast -crf 18 -threads 1 -colorspace bt709 -color_primaries bt709 -color_trc bt709 t{o}',shell=True,stdin=subprocess.PIPE)
        for n in range(a,z):f.stdin.write(J(n/30))
        f.stdin.close();assert f.wait()==0;os.rename('t'+o,o)
