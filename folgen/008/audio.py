import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(8)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("K","Pilze sind näher mit Oma verwandt als mit *DIR.*",.3,"NA",{"nacht":1}),
("B","Warum erzählst du mir das *jetzt?*",.3,"NB",{"nacht":1,"tgt":"K"}),
("K","Weil da einer hinter dir *STEHT!*",.25,"NA",{"nacht":1}),
("P","",3.0,"NS",{"nacht":1,"riese":1}),
("W","Guten Abend. Sie haben meine *Zähne.*",.45,"NW",{"nacht":1,"nackt":1}),
("T","",2.7,"",{}),
("E","Oma hat einen *PILZ?*",.25,"ME",{"tgt":"W"}),
("B","Hoffentlich nicht am *Fuß.*",.4,"MB",{"tgt":"W"}),
("W","Nein, mein Herr. Im *Herzen.*",.4,"W",{"herz":1}),
("K","Hier die Pflanzen. Und da Pilze und *OMA.*",.45,"",{"scene":"baum"}),
("E","Dann sind Pilze ja halbe *OMAS!*",.35,"ME",{"tgt":"K"}),
("W","Sie fand mich im Wald, zum *Essen.*",.35,"",{"scene":"wald","akt":1}),
("W","Da zog ich meinen *Hut.*",.75,"",{"scene":"wald","akt":2}),
("W","Sie lachte, bis ihr das *Gebiss* rausfiel.",.2,"",{"scene":"wald","akt":3}),
("P","",2.3,"",{"scene":"wald","akt":4}),
("B","Romantisch. Holen Sie uns hier *raus?*",.3,"MB",{"tgt":"W"}),
("W","Ich drücke mal den roten *Knopf.*",.2,"W",{}),
("E","Nicht den *ROTEN!*",.05,"ME",{"tgt":"W"}),
("P","",.75,"SP",{"sprung":1}),
("A","*AAAAAAAH!*",.1,"SP",{"knopf":1}),
("P","",1.5,"SP",{"knopf":1,"stille":1}),
("K","Der Stecker ist gar nicht *DRIN.*",.4,"K2",{"knopf":1}),
("E","Und der *DECKEL?*",.3,"ME",{"tgt":"W","knopf":1}),
("W","Der war doch nie *zu.*",.35,"DE",{"knopf":1,"deckel":1}),
("P","",1.7,"HO",{"raus":1}),
("E","Bernd, ich *MAG* dich. Und du?",.35,"EB",{"frei":1,"tgt":"B"}),
("B","Ich bin noch am *Reifen.*",.55,"EB2",{"frei":1,"tgt":"E"}),
("W","Zu Silvester lädt Oma euch ins *Schokobad* ein.",.3,"WF",{"frei":1,"brief":1}),
("P","",2.2,"",{"scene":"karte"}),
("K","Ein warmes Bad für *ALLE!*",.3,"K",{"frei":1}),
("G","Lies mal das *Kleingedruckte.*",.15,"K",{"frei":1}),
("Z","",5.2,"",{"scene":"karte","lupe":1})]
SAY={}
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
            say=' '.join(soft(k) for k in SAY.get(s,s).split());a,ws=line(w,say)
            if w=='G':  # Praesenz anheben, damit die tiefe Stimme auch am Handy deutlich ist
                r0=np.sqrt(np.mean(a**2));a=a+1.6*sosfilt(butter(2,[1200,6000],'band',fs=SR,output='sos'),a);a*=r0/np.sqrt(np.mean(a**2))*1.1
            if w=='C':  # viele kleine Trauben: drei Schichten, leicht versetzt und verstimmt
                n=len(a);a=a+.4*np.interp(np.arange(n)*1.09,np.arange(n),a,right=0)+.4*np.concatenate([np.zeros(900),np.interp(np.arange(n)*.95,np.arange(n),a)])[:n];a*=.75
            aud.append((t,a));it=iter(ws)
            assert len(ws)==len(shown),(s,ws)
            for k in tok:words.append([k[0],t+(next(it) if re.search(r'\w',k[0]) else (words[-1][1]-t+.15)),k[1]])
            t+=len(a)/SR
            if any(q in txt for q in('PILZ','STEHT','ROTEN','DECKEL')):loud=[words[-1][1],t]
        if fl.get('pop'):fl=dict(fl,popt=round(t+.12,3))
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
for t,a in parts:add(voice,t,a,1.45 if any(o['who']=='G' and o['t']<=t<o['t']+o['d'] for o in out) else 1)
# Mundoeffnung: Lautstaerke der echten Stimme, 60 Werte pro Sekunde
hop=SR//60;e=np.sqrt(np.convolve(voice**2,np.ones(1500)/1500,'same'))[::hop];e=np.clip((e-.02)/.2,0,1)**.75;mouth=[round(float(v),2) for v in e]
json.dump(dict(T=T,mouth=mouth,shots=out),open('s.json','w'))
S={i:o['t'] for i,o in enumerate(out)}
def pl(m,d=.35,b=.5):
    f=440*2**((m-69)/12);t=np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*f*t)+b*np.sin(4*np.pi*f*t)*np.exp(-t*9)+.25*np.sin(6*np.pi*f*t)*np.exp(-t*16))*np.exp(-t*9)*np.minimum(1,t/.004)
def sting(t,notes,d=1.6,g=.22):
    x=np.arange(int(d*SR))/SR
    y=sum(2*((440*2**((m-69)/12)*x)%1)-1 for m in notes);y=lfilter([.12],[1,-.88],y)
    add(fx,t,y*np.exp(-x*2.2)*np.minimum(1,x/.01),g)
def boom(t,g=.9):
    x=np.arange(int(1.2*SR))/SR;add(fx,t,np.sin(2*np.pi*(45*x+12*(1-np.exp(-x*12))))*np.exp(-x*4),g)
def buzz(f,d):
    x=np.arange(int(d*SR))/SR;y=2*((f*x)%1)-1;return lfilter([.1],[1,-.9],y)*np.minimum(1,x/.02)*np.exp(-x*2.5)*np.minimum(1,(d-x)/.05)
def clack(t,g=1):
    x=np.arange(int(.07*SR))/SR;add(fx,t,(np.sin(2*np.pi*1750*x)+.7*np.sin(2*np.pi*2630*x))*np.exp(-x*85),.55*g)
def jingle(t,g=.05):
    x=np.arange(int(.16*SR))/SR;add(mus,t,sum(np.sin(2*np.pi*f*x) for f in(4210,5130,6470,7350))*np.exp(-x*32),g)
def pfiff(t,g=.13):
    x=np.arange(int(.2*SR))/SR;add(fx,t,np.sin(2*np.pi*(2500*x+2200*x*x))*np.sin(np.pi*x/.2),g)
def drone(t,e,f=55,g=.16):
    x=np.arange(int((e-t)*SR))/SR;add(fx,t,(np.sin(2*np.pi*f*x)+.6*np.sin(2*np.pi*f*1.06*x)+.3*np.sin(2*np.pi*f*2.01*x))*np.minimum(1,x/.3)*np.minimum(1,(x[-1]-x)/.3),g)
def W(i,k):return out[i]['words'][k][1]
def pling(t,g=.4,f=2300):
    x=np.arange(int(.5*SR))/SR;add(fx,t,(np.sin(2*np.pi*f*x)+.5*np.sin(2*np.pi*f*2.76*x)+.25*np.sin(2*np.pi*f*5.4*x))*np.exp(-x*13),g)
def wusch(t,d,g=2.5,auf=False):
    n=int(d*SR);x=np.arange(n)/n;y=lfilter([.2],[1,-.8],rng.standard_normal(n))*(x**2 if auf else np.exp(-x*4))*np.minimum(1,(1-x)/.05)*.12;add(fx,t,y,g)
def pauke(t,m=38,g=.8):
    x=np.arange(int(.9*SR))/SR;f=440*2**((m-69)/12);add(fx,t,np.sin(2*np.pi*(f*x+3*(1-np.exp(-x*20))))*np.exp(-x*5),g)
def tuba(m,d=.34):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);y=sum(np.sin(2*np.pi*f*k*x)/k**1.3 for k in range(1,7));return y*np.minimum(1,x/.02)*np.minimum(1,(d-x)/.08)*.4

def saege(m,d,cut=.25):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);y=(2*((f*x)%1)-1)+(2*((f*1.007*x)%1)-1);return lfilter([cut],[1,cut-1],y)*np.minimum(1,x/.004)*np.minimum(1,(d-x)/.03)*.4
def kick(d=.32):
    x=np.arange(int(d*SR))/SR;return np.sin(2*np.pi*(46*x+7*(1-np.exp(-x*30))))*np.exp(-x*9)
def hat(d=.06):
    n=int(d*SR);return np.diff(rng.standard_normal(n),prepend=0)*np.exp(-np.arange(n)/SR*70)*.3
def klatsch():
    n=int(.18*SR);x=np.arange(n)/SR;return sosfilt(butter(2,[900,4500],'band',fs=SR,output='sos'),rng.standard_normal(n))*(np.exp(-x*26)+.6*np.exp(-np.abs(x-.02)*200))*.5
def E(i):return S[i]+out[i]['d']
def zone(b,t0,t1,v):b[int(t0*SR):int(t1*SR)]=v
def glatt(b,d=.08):
    k=int(d*SR);return np.convolve(b,np.ones(k)/k,'same')
def zupf(m,d=.5):   # gezupfte Saite
    n=int(d*SR);f=440*2**((m-69)/12);x=np.arange(n)/SR;return sum(np.sin(2*np.pi*f*k*x+k)*np.exp(-x*(5+3.2*k))/k**.9 for k in range(1,8))*np.minimum(1,x/.002)*.45
def marimba(m,d=.6):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);return (np.sin(2*np.pi*f*x)*np.exp(-x*7)+.35*np.sin(2*np.pi*f*3.93*x)*np.exp(-x*22))*np.minimum(1,x/.003)
def shaker(d=.07):
    n=int(d*SR);return np.diff(rng.standard_normal(n),prepend=0)*np.hanning(n)*.22
def pfeife(m,d):   # gepfiffene Melodie
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12)*(1+.006*np.sin(2*np.pi*5.5*x)*np.minimum(1,x/.15));return np.sin(2*np.pi*np.cumsum(f)/SR)*np.minimum(1,x/.03)*np.minimum(1,(d-x)/.06)*.5
# ---- Musik Folge 8: Geistersäge (Nacht), Swing mit Laufbass (Küche), Akkordeon-Walzer (Wald), Spieluhr (Einladung)
def geige(m0,m1,d,g=1):   # singende Säge
    x=np.arange(int(d*SR))/SR;m=m0+(m1-m0)*np.clip(x/d*1.6,0,1)**2;f=440*2**((m-69)/12)*(1+.012*np.sin(2*np.pi*5.8*x)*np.minimum(1,x/.3));p=2*np.pi*np.cumsum(f)/SR
    return (np.sin(p)+.12*np.sin(2*p))*np.minimum(1,x/.12)*np.minimum(1,(d-x)/.2)*.4*g
def akk(m,d):   # Akkordeon
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);y=sum((2*((f*q*x+h)%1)-1) for q,h in((1,0),(1.006,.3),(.994,.6)));y=lfilter([.35],[1,-.65],y);return y*np.minimum(1,x/.03)*np.minimum(1,(d-x)/.06)*.16
def besen(d=.12):
    n=int(d*SR);return np.diff(rng.standard_normal(n),prepend=0)*np.exp(-np.arange(n)/SR*28)*.16
nac=np.zeros(N);swi=np.zeros(N);wal=np.zeros(N);uhr=np.zeros(N)
for k,(m0,m1) in enumerate([(64,69),(69,68),(65,71),(72,70),(64,69),(69,68)]):add(nac,.1+k*2.1,geige(m0,m1,2.0),.55)
for n in range(int(16/.42)):add(nac,n*.42,zupf([40,None,40,41][n%4] or 28,.35),.7 if n%4!=1 else .2)
b=60/138;WB=[48,52,55,57,58,57,55,52,53,57,60,62,63,62,60,57,55,59,62,65,64,62,59,55,48,55,52,57,50,53,55,47]
for n in range(int(T/b)+1):
    t=n*b;add(swi,t,zupf(WB[n%32]-12,.42),1.15);add(swi,t,besen(),.9 if n%2 else .4)
    if n%2:add(swi,t+b*.66,besen(.07),.6)
    if n%8 in(1,4):
        c=[[64,70,74],[63,69,74],[65,71,74],[64,70,74]][(n//8)%4]
        for m in c:add(swi,t+b*.66,marimba(m,.35),.3)
    r=[None,76,79,None,None,75,None,None,77,None,81,79,None,None,None,None][(n)%16]
    if r and (n//16)%2==0:add(swi,t+(b*.66 if n%3==0 else 0),marimba(r,.4),.42)
b3=60/168;AK=[(48,[60,64,67]),(43,[59,62,67]),(45,[60,64,69]),(41,[60,65,69]),(48,[60,64,67]),(43,[59,62,65]),(48,[60,64,67]),(43,[59,62,67])]
WM=[76,None,79,84,None,83,81,None,79,77,None,None,76,None,79,77,None,74,72,None,None,74,76,77]
wt=S[11]
for n in range(int((E(14)-wt)/b3)+1):
    t=wt+n*b3;ba,ch=AK[(n//3)%8]
    if n%3==0:add(wal,t,zupf(ba,.6),1.2)
    else:
        for m in ch:add(wal,t,akk(m,b3*.5),.5)
    m=WM[n%24]
    if m:add(wal,t,akk(m,b3*(1.9 if WM[(n+1)%24] is None else .95)),1.25)
def dose(m,d=1.3):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);return (np.sin(2*np.pi*f*x)+.4*np.sin(2*np.pi*f*3.01*x)*np.exp(-x*9))*np.exp(-x*4)*np.minimum(1,x/.002)*.4
ut=S[27];SM=[84,88,91,88,86,89,93,89,83,86,91,86,84,88,96,91]
for n in range(int((T-ut)/.27)+1):
    t=ut+n*.27;v=1 if t<S[31] else 1+.0
    m=SM[n%16]-(0 if t<S[31]+1.9 else 3);add(uhr,t,dose(m if t<S[31]+1.9 or n%4!=3 else m-1),.5)
    if n%4==0:add(uhr,t,dose(SM[n%16]-24),.45)
zn=np.zeros(N);zs=np.zeros(N);zw=np.zeros(N);zu=np.zeros(N)
zone(zn,0,E(4)-.2,1);zone(zs,S[6]-.1,E(10),1);zone(zs,S[15],E(17)-.1,1);zone(zs,S[21],S[27]-.1,.95);zone(zw,S[11],E(14),1);zone(zu,S[27],T-.2,1)
mus+=nac*glatt(zn)+swi*glatt(zs)+wal*glatt(zw)*1.1+uhr*glatt(zu)
def plopp(t,g=.5):
    x=np.arange(int(.16*SR))/SR;add(fx,t,np.sin(2*np.pi*(260*x+2600*x*x))*np.exp(-x*16)*np.minimum(1,x/.004),g)
def quietsch(t,d=.35,g=.09,f=700):
    x=np.arange(int(d*SR))/SR;add(fx,t,np.sin(2*np.pi*np.cumsum(f+500*np.sin(np.pi*x/d))/SR)*np.sin(np.pi*x/d),g)
def klapp(t,n=4,dt=.085,g=.8):
    for k in range(n):clack(t+k*dt,g*(1 if k%2==0 else .7))
def grille(t,g=.09):
    for k in range(4):
        x=np.arange(int(.035*SR))/SR;add(fx,t+k*.055,np.sin(2*np.pi*4300*x)*np.sin(np.pi*x/.035),g)
def harfe(t,ns,dt=.06,g=.35):
    for k,m in enumerate(ns):add(fx,t+k*dt,pl(m,1.2),g)
def feder(t,g=.4,f=180):   # Sprungfeder
    x=np.arange(int(.5*SR))/SR;add(fx,t,np.sin(2*np.pi*np.cumsum(f+90*np.sin(2*np.pi*13*x)*np.exp(-x*5)+160*x)/SR)*np.exp(-x*6),g)
# 1) Nacht, Schatten, Taschenlampe
boom(0,.8);pling(.02,.25,1200);sting(W(1,5)+.4,[50,56,59],.9,.12);sting(W(2,5)-.02,[49,55,61,67],1.3,.2)
a=S[3];drone(a,a+1.9,41,.22)
for k in range(3):pauke(a+.1+k*.55,34+k,.9)
klapp(a+1.0,3,.13,1.2);pling(a+1.35,.45,2637);wusch(a+1.75,.5,2);plopp(a+2.35,.9);pling(a+2.5,.3,1568);pling(a+2.62,.3,2093)
# 2) Titel: Pilz schießt hoch
a=S[5];wusch(a+.1,.5,2,True);boom(a+.55,1);feder(a+.55,.5)
for k in range(9):plopp(a+.72+k*.055,.4)
for k,m in enumerate([60,64,67,72,76]):add(fx,a+1.0+k*.09,marimba(m,.5),.4)
boom(a+1.6,.9);sting(a+1.6,[60,64,67,70],1.0,.15)
# 3) Pilz am Fuß, Herz
sting(W(6,3),[58,62,65,68],.7,.13);add(fx,W(7,3)+.5,tuba(41,.4),.5);add(fx,W(7,3)+.8,tuba(36,.5),.5);harfe(W(8,4),[72,76,79,84],.05,.26)
a=S[9]
for k,o in enumerate((.2,.45,.7)):plopp(a+o,.45)
for k in range(3):pling(W(9,2)+k*1.0*.55,.22,1568+k*262)
sting(W(10,5),[60,65,69],.7,.1)
# 4) Wald
a=S[11];wusch(a,.5,1.6);harfe(a+.05,[60,67,72,76],.06,.2);add(fx,E(11)-.35,tuba(38,.3),.35)
plopp(W(12,4)+.02,1);feder(W(12,4)+.05,.35,260);pling(W(12,4)+.45,.35,2093)
a=S[13];plopp(W(13,5)+.1,.9);wusch(W(13,5)+.1,.6,1.6)
a=S[14];klapp(a+.45,3,.09,1.2);boom(a+.45,.5);harfe(a+.7,[76,79,84,88,91],.07,.3)
for k in range(4):plopp(a+1.0+k*.22,.3)
# 5) Knopf
add(fx,W(16,5)+.45,tuba(39,.35),.45);boom(W(17,2),.6);a=S[18];feder(a+.02,.45,220);wusch(a+.05,.6,1.5,True);clack(E(18)-.02,1.3);boom(E(18),1)
a=S[20]
for t in(a+.35,a+.95):grille(t,.12)
add(fx,W(21,5)+.55,tuba(43,.25),.5);add(fx,W(21,5)+.8,tuba(38,.5),.5);sting(W(22,2),[58,62,67],.6,.1)
quietsch(W(23,3),.4,.07,500);wusch(W(23,4)+.3,.3,2);clack(E(23)-.03,1);clack(E(23)+.08,.7);boom(E(23)-.03,.5)
a=S[24];feder(a+.05,.45);feder(a+.6,.45,150);boom(a+.55,.5);boom(a+1.15,.6)
# 6) Antwort, Einladung
harfe(W(25,2),[72,76,79],.06,.22);add(fx,W(26,4)+.75,tuba(43,.3),.4);add(fx,W(26,4)+1.0,tuba(36,.45),.4);pling(W(27,1),.25,2349)
a=S[28];wusch(a,.4,2);boom(a+.38,.6);harfe(a+.5,[72,76,79,84,88],.06,.26)
sting(W(29,4),[60,64,67,72],.8,.12)
# 7) Lupe
a=S[31];boom(a,.9);wusch(a+.1,.8,1.4,True)
for k in range(3):pauke(a+.6+k*.42,33+k,.7)
boom(a+1.9,1);sting(a+1.9,[49,52,55,61],1.8,.2);drone(a+2.1,T-.3,46,.15)
for k in range(4):pauke(a+2.8+k*.6,35,.6)
pling(a+3.6,.35,1760);boom(T-.5,1)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
