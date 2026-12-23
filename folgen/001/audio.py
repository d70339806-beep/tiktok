import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(4)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("E","AAAAH! Mir fehlt ein *STÜCK!*",0.72,"E",{}),
("B","Erika. Es ist *sieben Uhr* morgens.",0.77,"W",{}),
("E","Jemand hat mich *ANGEBISSEN!*",0.72,"E",{}),
("B","Vielleicht bist du einfach *geschrumpft.*",0.82,"B",{}),
("E","Das ist ein *ZAHNABDRUCK,* Bernd!",0.82,"X",{}),
("T","",3.6,"W",{}),
("E","Niemand verlässt die *Obstschale!*",0.72,"W",{}),
("B","Wir haben keine *Beine.*",0.97,"B",{}),
("E","Kevin! Wo warst du *heute Nacht?*",0.72,"W2",{}),
("K","Ich? Ähm … im *Kühlschrank!*",0.77,"K",{"sweat":1}),
("B","Der ist seit Montag *kaputt.*",0.87,"B",{}),
("K","Ich war's nicht! Ich hab nicht mal *ZÄHNE!*",0.57,"K",{"sweat":1,"teeth":1}),
("P","",1.8,"K",{"sweat":1,"teeth":1}),
("B","Kevin. Du *hast* Zähne.",0.97,"B",{"teeth":1}),
("K","Die sind … nur *geliehen!*",0.72,"K",{"sweat":1,"teeth":1}),
("E","Geliehen?! *VON WEM?!*",0.82,"E",{"teeth":1}),
("B","Wer hat das *Licht* ausgemacht?",1.5,"W",{"dark":1}),
("U","Von … *mir.*",0.92,"U",{"dark":1,"eyes":1}),
("A","*AAAAAAAAH!*",0.57,"W",{"dark":1,"eyes":1}),
("Z","",7.0,"W",{"dark":1,"eyes":1})]
SAY={"Ich? Ähm … im Kühlschrank!":"Ich? Ähm, im Kühlschrank!","Die sind … nur geliehen!":"Die sind, nur geliehen!","Von … mir.":"Von, mir."}
LEAD=.24
def soft(t):return t[0]+t[1:].lower() if t.upper()==t and len(t)>2 else t
parts=[];out=[];t0=0
for w,txt,D,cam,fl in L:
    words=[];aud=[];t=LEAD;loud=None
    if txt:
        raw=txt.split();hl=False;tok=[]
        for q in raw:
            if q.startswith('*'):hl=True
            tok.append([q.replace('*',''),hl])
            if q.endswith('*'):hl=False
        if w=="A":
            for v,o,f in(("E",0,760),("B",.05,330),("K",.1,560)):aud.append((t+o,scream(v,1.75,f,int(f))*.62))
            words=[[tok[0][0],t,True]];t+=1.85;loud=[0,9]
        else:
            if 'AAA' in tok[0][0]:
                aud.append((t,scream(w,1.05,720)));words.append([tok[0][0],t,tok[0][1]]);t+=1.05+.16;loud=[0,t-.1];tok=tok[1:]
            shown=[k for k in tok if re.search(r'\w',k[0])];s=' '.join(k[0] for k in tok);cl=' '.join(k[0] for k in shown)
            say=' '.join(soft(k) for k in SAY.get(s,s).split());a,ws=line(w,say);aud.append((t,a));it=iter(ws)
            assert len(ws)==len(shown),(s,ws)
            for k in tok:words.append([k[0],t+(next(it) if re.search(r'\w',k[0]) else (words[-1][1]-t+.15)),k[1]])
            t+=len(a)/SR
            if 'WEM' in txt:loud=[words[1][1],t]
        D=t+D
    if w=="T":loud=[0,1.3]
    D=round(D*30)/30
    for o,a in aud:parts.append((t0+o,a))
    s=dict(who=w,t=round(t0,4),d=round(D,4),cam=cam,words=[[a,round(t0+b,3),c] for a,b,c in words],**fl)
    if loud:s['loud']=loud
    out.append(s);t0+=D
T=t0;print('Laenge',T);assert T>61,T;N=int((T+.05)*SR);voice=np.zeros(N);mus=np.zeros(N);fx=np.zeros(N)
def add(b,t,s,g=1):
    i=int(t*SR);n=min(len(s),N-i)
    if n>0:b[i:i+n]+=s[:n]*g
def noise(d,hp):
    n=int(d*SR);x=rng.standard_normal(n)
    if hp:x=np.diff(x,prepend=0)
    return x*np.hanning(n)*.12
for t,a in parts:add(voice,t,a,1.45 if any(o['who']=='U' and o['t']<=t<o['t']+o['d'] for o in out) else 1)
# Mundoeffnung: Lautstaerke der echten Stimme, 60 Werte pro Sekunde
hop=SR//60;e=np.sqrt(np.convolve(voice**2,np.ones(1500)/1500,'same'))[::hop];e=np.clip((e-.02)/.2,0,1)**.75;mouth=[round(float(v),2) for v in e]
json.dump(dict(T=T,mouth=mouth,shots=out),open('s.json','w'))
S={i:o['t'] for i,o in enumerate(out)}
def pl(m,d=.35,b=.5):
    f=440*2**((m-69)/12);t=np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*f*t)+b*np.sin(4*np.pi*f*t)*np.exp(-t*9)+.25*np.sin(6*np.pi*f*t)*np.exp(-t*16))*np.exp(-t*9)*np.minimum(1,t/.004)
# sneaky pizzicato, own tune
beat=.3;bass=[45,None,52,None,45,None,51,50,43,None,50,None,40,None,44,47]
mel=[69,None,72,71,None,69,None,68,67,None,71,69,None,68,None,64]
dark=S[16];t=0;i=0
while t<dark-.3:
    if not S[12]-.1<t<S[13]:
        a=bass[i%16];b=mel[(i)%16]
        if a:add(mus,t,pl(a,.5),.5)
        if b and (i//16)%2:add(mus,t,pl(b,.3),.2)
        if i%2:add(mus,t,noise(.03,True),.5)
    t+=beat;i+=1
def sting(t,notes,d=1.6,g=.22):
    x=np.arange(int(d*SR))/SR
    y=sum(2*((440*2**((m-69)/12)*x)%1)-1 for m in notes);y=lfilter([.12],[1,-.88],y)
    add(fx,t,y*np.exp(-x*2.2)*np.minimum(1,x/.01),g)
def boom(t,g=.9):
    x=np.arange(int(1.2*SR))/SR;add(fx,t,np.sin(2*np.pi*(45*x+12*(1-np.exp(-x*12))))*np.exp(-x*4),g)
boom(S[5]);sting(S[5],[45,57,60,64]);sting(S[5]+.45,[44,56,59,64]);sting(S[5]+.9,[45,57,63,69],2.2);boom(S[5]+.9)
boom(S[4]+.1,.5);boom(S[12]+.1,.7);sting(S[13]+1.0,[50,56,62],1.,.15)
# click + drone
add(fx,dark,noise(.02,True),4);boom(dark,.6)
x=np.arange(int((T-dark)*SR))/SR
add(fx,dark,(np.sin(2*np.pi*55*x)+.6*np.sin(2*np.pi*58.3*x)+.3*np.sin(2*np.pi*110.5*x))*np.minimum(1,x)*np.minimum(1,(x[-1]-x)/.8),.16)
boom(S[17]-.25,.7);sting(S[17]-.25,[33,45,51],2,.16);sting(S[18],[57,58,63,64],2,.25);boom(S[18])
for k,m in enumerate([57,60,63,66,69]):add(mus,S[19]+.3+k*.22,pl(m,1.2),.35)
boom(S[19]+1.6,.7);sting(S[19]+1.6,[45,57,60,63],2.6,.2)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
duck[int((S[17]+.1)*SR):int((S[18]-.3)*SR)]=1.5  # Pointe frei halten
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
