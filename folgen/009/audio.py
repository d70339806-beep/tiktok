import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(9)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("E","Bernd, warum brennt unter uns ein *FEUER?*",.25,"HOOK",{}),
("B","Das ist die *Fußbodenheizung.*",.35,"EB",{}),
("K","Da schwimmt ja ein *Marshmallow!*",.2,"K",{}),
("P","",3.0,"MM",{"mm":1}),
("K","Wo ist der denn *hin?*",.25,"K",{"weg":1}),
("B","Bestimmt in der *Sauna.*",.4,"EB",{"weg":1}),
("T","",2.4,"",{}),
("K","Ich bekomme ganz weiche *Haut!*",.25,"K",{}),
("B","Du bekommst eine *Glasur.*",.4,"KB",{}),
("G","Mein Cousin war auch im *Schokobad.*",.1,"G",{}),
("G","Jetzt wohnt er in einer *Tüte.*",.45,"",{"scene":"tuete"}),
("P","",2.1,"TU",{"tuch":1}),
("W","Fondue. Klingt *französisch.*",.35,"W",{"tuch":2}),
("E","Wir sind kein Besuch. Wir sind das *ESSEN!*",.3,"E",{"tuch":2}),
("W","Ach so. Oma sagte, es gibt *Obst.*",.35,"W",{"tuch":2}),
("P","",2.5,"OMA",{"tuch":2,"oma":1}),
("W","Gnädige Frau, darf ich *bitten?*",.3,"WO",{"tuch":2,"oma":2}),
("P","",2.6,"TANZ",{"tuch":2,"oma":3}),
("N","Meine Kinder waren auch mal baden. In *Öl.*",.35,"N",{"tuch":2,"rak":1}),
("B","Ist diese Rakete *sicher?*",.25,"BN",{"tuch":2,"rak":1}),
("N","Nein. Aber sehr *pünktlich.*",.3,"N",{"tuch":2,"rak":1}),
("K","Drei! Zwei! *EINS!*",.1,"SEIL",{"tuch":2,"rak":1}),
("P","",1.1,"START",{"tuch":2,"rak":2}),
("A","*AAAAAAAH!*",.1,"",{"scene":"himmel","akt":1}),
("B","Erika, du hast da *Schokolade.*",.3,"",{"scene":"himmel","akt":2}),
("E","Wo denn *genau?*",.3,"",{"scene":"himmel","akt":2}),
("B","Eigentlich so ziemlich *überall.*",.35,"",{"scene":"himmel","akt":2}),
("P","",2.5,"",{"scene":"schnee","akt":1}),
("E","Bernd? Ich kann mich nicht *BEWEGEN!*",.3,"",{"scene":"schnee","akt":2}),
("G","Willkommen in der *Familie.*",.3,"",{"scene":"schnee","akt":3}),
("Z","",4.9,"",{"scene":"schnee","akt":4})]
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
            if any(q in txt for q in('FEUER','ESSEN','EINS','BEWEGEN')):loud=[words[-1][1],t]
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
# ---- Musik Folge 9: Wellness-Klang, Bossa nova, Wiener Walzer, Raketenmarsch, Nachthimmel, Glockenspiel im Frost
def flaeche(ms,d):
    x=np.arange(int(d*SR))/SR;return sum(np.sin(2*np.pi*440*2**((m-69)/12)*q*x+m) for m in ms for q in(1,1.004))*np.minimum(1,x/.5)*np.minimum(1,(d-x)/.6)*.07
def floete(m,d):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12)*(1+.007*np.sin(2*np.pi*5*x)*np.minimum(1,x/.2));p=2*np.pi*np.cumsum(f)/SR
    return (np.sin(p)+.25*np.sin(2*p)+.08*np.sin(3*p))*np.minimum(1,x/.04)*np.minimum(1,(d-x)/.07)*.4
def celesta(m,d=1.4):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);return (np.sin(2*np.pi*f*x)+.3*np.sin(2*np.pi*f*4*x)*np.exp(-x*12))*np.exp(-x*3.4)*np.minimum(1,x/.002)*.4
def rim(d=.05):
    x=np.arange(int(d*SR))/SR;return (np.sin(2*np.pi*820*x)+.5*np.sin(2*np.pi*1610*x))*np.exp(-x*90)*.6
def snare(d=.12):
    n=int(d*SR);x=np.arange(n)/SR;return (rng.standard_normal(n)*.5+np.sin(2*np.pi*190*x))*np.exp(-x*30)*.35
spa=np.zeros(N);bos=np.zeros(N);wal=np.zeros(N);mar=np.zeros(N);him=np.zeros(N);fro=np.zeros(N)
AC=[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,65]]
for n in range(int(T/3)+1):add(spa,n*3,flaeche(AC[n%4],3.5),1.3);add(spa,n*3,flaeche([AC[n%4][0]-12],3.5),1.6)
for n,m in enumerate([76,None,79,83,None,84,None,79,81,None,76,None,79,72,None,74]*4):
    if m:add(spa,n*.5,celesta(m,1.6),.55)
b=60/132/2;CL=[1,0,0,1,0,0,1,0,0,0,1,0,0,1,0,0]
BC=[(45,[60,64,67,71]),(50,[60,65,66,69]),(43,[59,62,66,69]),(48,[59,64,67,71])]
ML=[76,None,None,79,None,None,78,None,76,None,74,None,None,71,None,None,72,None,None,74,None,None,76,None,None,None,69,None,71,None,None,None]
for n in range(int(T/b)+1):
    t=n*b;r,ch=BC[(n//16)%4]
    if CL[n%16]:add(bos,t,rim(),.6)
    add(bos,t,shaker(.06),.75 if n%2 else .4)
    if n%8 in(0,3,4,7):add(bos,t,zupf(r+(7 if n%8 in(3,4) else 0),.4),1.1)
    if n%16 in(2,5,8,12,15):
        for m in ch:add(bos,t,zupf(m,.35),.24)
    m=ML[n%32]
    if m and (n//32)%2==0:add(bos,t,floete(m-12,b*1.8),.5)
wt=S[16]+.0;b3=60/186;WA=[(43,[59,62,67]),(38,[60,62,66]),(38,[60,62,69]),(43,[59,62,67]),(45,[60,64,69]),(38,[60,66,69])]
WM=[74,None,79,83,None,None,81,None,78,81,None,None,84,None,81,78,None,None,79,None,83,86]
for n in range(int((S[18]-wt)/b3)+1):
    t=wt+n*b3;ba,ch=WA[(n//3)%6]
    if n%3==0:add(wal,t,zupf(ba,.6),1.3);add(wal,t,flaeche(ch,b3*3.1),1.4)
    else:
        for m in ch:add(wal,t,zupf(m,.25),.45)
    m=WM[n%22]
    if m:add(wal,t,floete(m,b3*(1.9 if WM[(n+1)%22] is None else .95)),.95)
b4=60/126/2
for n in range(int((S[22]-S[18])/b4)+1):
    t=S[18]+n*b4;v=.6+.4*n*b4/(S[22]-S[18])
    add(mar,t,snare(),(.8 if n%4==0 else .35)*v)
    if n%2==0:add(mar,t,tuba([36,43,36,43,37,44,38,45][(n//2)%8],.22),.8)
    m=[72,None,72,76,79,None,76,None,74,None,74,77,81,None,None,None][n%16]
    if m:add(mar,t,zupf(m,.3),.5)
ht=S[23];HA=[[60,67,72,76,79,84],[57,64,69,72,76,81],[53,60,65,69,72,77],[55,62,67,71,74,79]]
for n in range(int((S[27]-ht)/.16)+1):
    t=ht+n*.16;h=HA[(n//12)%4];add(him,t,celesta(h[[0,2,1,3,2,4,3,5,4,3,2,1][n%12]],.9),.55)
    if n%12==0:add(him,t,flaeche(h[:4],2.3),1.6);add(him,t,zupf(h[0]-24,1.0),1.0)
ft=S[27]
for n in range(int((T-ft)/.34)+1):
    t=ft+n*.34;m=[84,None,91,None,87,None,86,83][n%8]
    if m:add(fro,t,celesta(m,1.3),.5)
    if n%8==0:add(fro,t,flaeche([48,55,60,63],3.0),1.3)
z=[np.zeros(N) for _ in range(6)]
zone(z[0],0,S[6]-.05,1);zone(z[1],S[6],S[11]-.05,1);zone(z[1],S[12],S[15]-.1,.9);zone(z[2],S[16]+.0,S[18]-.05,1);zone(z[3],S[18],S[22],1);zone(z[4],S[23],S[27]+.1,1);zone(z[5],S[27]+.2,T-.2,1)
for m0,zz,q in zip((spa,bos,wal,mar,him,fro),z,(1.1,1,1.1,.9,1.15,1)):mus+=m0*glatt(zz)*q
def plopp(t,g=.5,f=260):
    x=np.arange(int(.16*SR))/SR;add(fx,t,np.sin(2*np.pi*(f*x+2600*x*x))*np.exp(-x*16)*np.minimum(1,x/.004),g)
def blub(t,g=.35):
    x=np.arange(int(.2*SR))/SR;add(fx,t,np.sin(2*np.pi*(110*x+500*x*x))*np.exp(-x*11)*np.minimum(1,x/.01),g)
def harfe(t,ns,dt=.06,g=.35):
    for k,m in enumerate(ns):add(fx,t+k*dt,pl(m,1.2),g)
def quietsch(t,d=.35,g=.09,f=700):
    x=np.arange(int(d*SR))/SR;add(fx,t,np.sin(2*np.pi*np.cumsum(f+500*np.sin(np.pi*x/d))/SR)*np.sin(np.pi*x/d),g)
def knall(t,g=1):
    n=int(1.3*SR);x=np.arange(n)/SR;y=lfilter([.3],[1,-.7],rng.standard_normal(n))*np.exp(-x*9)*.5;add(fx,t,y,g);boom(t,.5*g)
    for k in range(14):
        m=int(.02*SR);add(fx,t+.18+.055*k+rng.random()*.04,rng.standard_normal(m)*np.exp(-np.arange(m)/SR*300)*.3*(1-k/16),g*.7)
def knack(t,g=.8):
    for k in range(5):
        m=int(.03*SR);add(fx,t+k*.035+rng.random()*.015,rng.standard_normal(m)*np.exp(-np.arange(m)/SR*220)*.6,g)
# Blubbern in der Schokolade
t=.3
while t<S[15]:
    if not(S[6]<t<S[6] or S[10]<t<S[10]):blub(t,.22)
    t+=.55+rng.random()*.7
boom(0,.7);wusch(0,.5,1.5);sting(W(0,6)-.02,[50,56,61,65],.9,.16);add(fx,W(1,3)+1.05,tuba(41,.3),.4)
a=S[3];harfe(a+.1,[79,83,86],.09,.25);pling(a+.5,.3,1975);drone(a+1.0,a+1.9,49,.16);wusch(a+1.62,.28,2.6,True);clack(a+1.9,1.4);boom(a+1.9,1);wusch(a+2.15,.5,2);plopp(a+2.2,.9);plopp(a+2.7,.4,180)
add(fx,W(5,3)+.7,tuba(43,.25),.45);add(fx,W(5,3)+.95,tuba(38,.45),.45)
a=S[6];wusch(a,.5,2,True);boom(a+.45,1);blub(a+.5,1);blub(a+.62,.8);sting(a+.5,[60,64,67,71],1.2,.14)
for k,m in enumerate([72,76,79,83,88]):add(fx,a+.95+k*.1,celesta(m,1.4),.9)
pling(W(8,3)+.6,.35,2349)
a=S[10];wusch(a,.35,1.6);knack(a+.12,.5);sting(W(10,5)+.5,[55,58,61,64],.8,.12)
a=S[11];pauke(a+.05,36,.8);pauke(a+.4,36,.8);wusch(a+.65,.6,2.2);plopp(a+.75,.7);boom(a+1.15,1);sting(a+1.15,[48,54,57,63],1.0,.2)
sting(W(13,7)-.02,[50,56,59,65],1.0,.17);add(fx,W(14,6)+.6,tuba(43,.25),.45);add(fx,W(14,6)+.85,tuba(36,.5),.5)
a=S[15]
for k in range(4):pauke(a+.05+k*.5,33+k,1.0)
drone(a,a+2.7,41,.24);boom(a+1.5,1);sting(a+1.5,[49,52,55,61],1.3,.2);pling(a+2.0,.45,2637);clack(a+2.0,.8)
harfe(W(16,4),[72,76,79,84],.06,.22)
a=S[18];plopp(a+.02,.7);add(fx,W(18,7)+.55,tuba(38,.5),.5);wusch(W(18,7)+.1,.9,1.1)
pling(W(20,3)+.6,.3,1760)
for k in range(3):clack(W(21,k)-.02,1.2);pauke(W(21,k),40+k*2,.8)
a=S[22];wusch(a-.05,1.3,4,True);x=np.arange(int(1.2*SR))/SR;add(fx,a+.1,np.sin(2*np.pi*(500*x+900*x*x))*np.minimum(1,x/.1)*np.minimum(1,(1.2-x)/.1),.12);boom(a+.05,1)
a=S[23]
for o,q in((.15,.6),(.75,.8),(1.35,.7),(1.8,.9)):knall(a+o,q)
for i,o in((24,.2),(25,.5),(26,.1),(26,1.3)):knall(S[i]+o,.35)
add(fx,E(26)-.35,tuba(43,.3),.4)
a=S[27];x=np.arange(int(.6*SR))/SR;add(fx,a,np.sin(2*np.pi*(1500*x-900*x*x))*np.minimum(1,x/.05)*np.minimum(1,(.6-x)/.05),.1)
for k in range(4):plopp(a+.6+k*.3,.9,200+k*50);wusch(a+.6+k*.3,.3,1.6);pauke(a+.6+k*.3,38+k*2,.5)
knack(S[28]-.45,1.2);knack(S[28]-.2,.8)
sting(W(28,5),[52,58,61],.7,.12);knack(S[29]-.1,1);harfe(W(29,3)+.5,[63,67,70],.09,.2)
a=S[30];wusch(a+.9,.6,3,True);boom(a+1.5,1.1);clack(a+1.5,1.4);sting(a+1.55,[48,51,55,62],1.8,.2);pling(a+2.3,.35,1568);boom(T-.5,.9)
for k in range(3):knall(a+.1+k*.35,.2)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
