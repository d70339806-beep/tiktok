import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(10)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("B","Schokolade schmilzt schon bei *34 Grad.*",.25,"EB",{}),
("E","Super. Und wie warm bin *ICH?*",.25,"E",{}),
("B","Du bist kaltes Obst. *Zwölf Grad.*",.4,"TH",{"gr":[12,12]}),
("K","Dann kommen wir hier *nie wieder raus!*",.15,"K",{"gr":[12,12]}),
("T","",2.4,"",{"scene":"balkon"}),
("G","Wer rot wird, wird *warm.*",.4,"G",{"gr":[12,12]}),
("E","Bernd, sag mir sofort etwas *Nettes!*",.3,"E",{"gr":[12,12]}),
("B","Du bist gar nicht so *matschig.*",.75,"TH",{"gr":[12,14]}),
("X","Ich fand dich wirklich *köstlich!*",.75,"X",{"gr":[14,9]}),
("P","",1.5,"TH",{"gr":[14,9],"kalt":1}),
("W","Pralinen! Da freut sich die *Dame!*",.3,"W",{"scene":"balkon"}),
("P","",2.7,"TAG",{"scene":"balkon","schreib":1}),
("K","Hilfe, die Schachtel *FLIEGT!*",.25,"K",{"gr":[9,9],"flug":1}),
("E","Bernd! Noch mal! Aber *EHRLICH!*",.35,"EB",{"gr":[9,9],"flug":1}),
("B","Als du weg warst, hat mir keiner *widersprochen.*",.45,"B",{"gr":[9,16]}),
("B","Das war ganz *furchtbar.*",.7,"BN",{"gr":[16,24]}),
("P","",3.5,"SCHM",{"gr":[24,34],"schm":1}),
("E","Bernd, du wirst ja auch *rot!*",.25,"EB",{"gr":[36,37],"frei":1}),
("B","Das ist nur die *Beleuchtung.*",.35,"B",{"gr":[37,38],"frei":1}),
("G","Welche *Beleuchtung?*",.45,"G",{"gr":[38,38],"frei":1}),
("P","",2.9,"AUF",{"scene":"stube","akt":1}),
("P","",2.5,"L1",{"scene":"stube","akt":2}),
("K","Keine Schokolade! Wir sind *gerettet!*",.3,"KS",{"scene":"stube","akt":3}),
("B","Kevin, lies mal *Nummer zwei.*",.3,"BS",{"scene":"stube","akt":3}),
("P","",2.2,"L2",{"scene":"stube","akt":4}),
("E","Bernd, nimm das Kompliment *ZURÜCK!*",.3,"ES",{"scene":"stube","akt":3}),
("Z","",5.0,"",{"scene":"stube","akt":5})]
SAY={"Schokolade schmilzt schon bei 34 Grad.":"Schokolade schmilzt schon bei vierunddreißig Grad."}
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
            if any(q in txt for q in('FLIEGT','EHRLICH','ZURÜCK')):loud=[words[-1][1],t]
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
for t,a in parts:add(voice,t,a,1.75 if any(o['who']=='G' and o['t']<=t<o['t']+o['d'] for o in out) else 1)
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
# ---- Musik Folge 10: Uhrwerk in der Schachtel, Tango, Neujahrs-Pfeifen, Herzklopfen, Polka, tiefe Streicher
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

def streich(m,d):   # Streicher, weich
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12)*(1+.005*np.sin(2*np.pi*5.3*x));p=np.cumsum(f)/SR;y=sum(2*((p*q)%1)-1 for q in(1,1.004,.997));return lfilter([.09],[1,-.91],y)*np.minimum(1,x/.12)*np.minimum(1,(d-x)/.15)*.3
def herz(t,g=.8):
    x=np.arange(int(.22*SR))/SR
    for o,q in((0,1),(.17,.7)):add(fx,t+o,np.sin(2*np.pi*(52*x+5*(1-np.exp(-x*40))))*np.exp(-x*16),g*q)
tick=np.zeros(N);tan=np.zeros(N);hir=np.zeros(N);sch=np.zeros(N);pol=np.zeros(N);fin=np.zeros(N)
# 1 Tick-tack in der Schachtel: Marimba und Uhr, c-Moll
b=60/104/2
for n in range(int(T/b)+1):
    t=n*b;m=[60,None,63,67,None,63,60,None,58,None,62,65,None,62,55,59][n%16]
    add(tick,t,rim(),.4 if n%2 else .25)
    if m:add(tick,t,marimba(m,.5),.6);add(tick,t,marimba(m+12,.3),.15)
    if n%8==0:add(tick,t,zupf([36,36,34,43][(n//8)%4],.7),1.2)
# 2 Tango fuers Kompliment
b2=60/112/2;tt=S[5];TC=[(45,[60,64,69]),(45,[60,64,69]),(50,[62,65,69]),(40,[59,62,68])]
TM=[76,None,75,76,81,None,80,None,77,None,76,77,74,None,None,None,74,None,73,74,77,None,76,None,71,None,72,71,68,None,None,None]
for n in range(int((S[10]-tt)/b2)+1):
    t=tt+n*b2;r,ch=TC[(n//8)%4]
    if n%8 in(0,3,4,6):add(tan,t,zupf(r if n%8!=3 else r+7,.4),1.3)
    if n%8 in(0,3,4,6):
        for m in ch:add(tan,t,saege(m,.12,.12),.32)
    m=TM[n%32]
    if m:add(tan,t,streich(m-0,b2*1.5),.75)
# 3 Neujahrsmorgen: gepfiffene Melodie, Waldemar
b3=60/138/2;ht=S[10]
for n in range(int((S[12]-ht)/b3)+1):
    t=ht+n*b3;r,ch=[(48,[64,67]),(43,[62,67]),(45,[64,69]),(43,[62,65])][(n//8)%4]
    if n%4==0:add(hir,t,zupf(r,.4),1.1)
    if n%4==2:
        for m in ch:add(hir,t,zupf(m,.25),.5)
    m=[79,None,76,79,84,None,None,83,81,None,79,None,74,None,None,None,76,None,77,79,81,None,79,77,74,None,71,None,72,None,None,None][n%32]
    if m:add(hir,t,pfeife(m,b3*1.7),.55)
# 4 Herzklopfen und Schmelzen: Flaechen steigen, Celesta blueht auf
ct=S[14];dd=(S[16]-ct)/4
for n,ch in enumerate([[57,60,64],[53,57,60,64],[50,57,62,65],[52,56,59,62]]):add(sch,ct+n*dd,flaeche(ch,dd+.5),1.5);add(sch,ct+n*dd,streich(ch[0]-12,dd+.1),.8)
mt=S[16]
for n in range(int((S[20]-mt)/1.5)+1):
    ch=[[60,64,67,72],[65,69,72,76],[62,65,69,74],[67,71,74,77]][n%4]
    for m in ch:add(sch,mt+n*1.5,streich(m,1.6),.35)
    add(sch,mt+n*1.5,zupf(ch[0]-24,1.2),1.2)
    for k in range(8):add(sch,mt+n*1.5+k*.1875,celesta(ch[[0,1,2,3,2,3,1,2][k]]+12,.9),.42)
# 5 Rettungspolka in der Stube, bricht bei Nummer zwei ab
b5=60/150/2;pt=S[22]
for n in range(int((S[23]-pt)/b5)+1):
    t=pt+n*b5;add(pol,t,tuba([36,43][(n//2)%2],.2),.9) if n%2==0 else [add(pol,t,zupf(m,.2),.6) for m in(64,67,72)]
    m=[79,76,79,84,83,81,79,None,77,74,77,81,79,77,76,None][n%16]
    if m:add(pol,t,floete(m,b5*.9),.8)
# 6 Schluss: tiefe Streicher, Uhr
ft=S[25]
for n in range(int((T-ft)/.3)+1):
    t=ft+n*.3;add(fin,t,streich([36,37][(n//4)%2]+12,.24),1.3)
    if n%2==0:add(fin,t,marimba([72,75,78,73][(n//2)%4],.4),.6)
z=[np.zeros(N) for _ in range(6)]
zone(z[0],0,S[4]-.05,1);zone(z[0],S[12],S[14]-.1,1);zone(z[1],S[5],S[8]+1.2,1);zone(z[2],S[10],S[12]-.1,1);zone(z[3],S[14],S[20]-.1,1);zone(z[4],S[22],S[23]-.05,1);zone(z[5],S[25],T-.15,1)
for m0,zz,q in zip((tick,tan,hir,sch,pol,fin),z,(1.2,1,1,1.05,.9,1)):mus+=m0*glatt(zz)*q
boom(0,.8);sting(W(0,4)-.02,[60,64,67],.8,.1);pling(W(0,5)+.35,.3,2093)
def grad(t0,d,n,auf=True):
    for k in range(n):pling(t0+k*d/n,.16,1200*2**((k if auf else -k)/7))
pling(W(2,4),.4,880);add(fx,W(2,5)+.55,tuba(38,.35),.45)
sting(W(3,4),[51,54,57],.9,.13)
a=S[4];wusch(a,.5,2,True);boom(a+.45,1);sting(a+.5,[60,63,67,72],1.2,.14)
for k,m in enumerate([72,75,79,84,87]):add(fx,a+.9+k*.1,celesta(m,1.4),.9)
grad(W(5,4)+.1,.5,3)
grad(E(7)-.65,.4,2);add(fx,E(7)-.2,tuba(41,.25),.4)
grad(E(8)-.7,.6,5,False);a=S[9];wusch(a,.7,1.6);knack(a+.25,.7);add(fx,a+.55,tuba(43,.25),.5);add(fx,a+.85,tuba(36,.5),.55)
for k in range(4):plopp(S[10]-.02+k*.13,.35,300)
a=S[11]
for k in range(9):   # Stift kratzt
    n=int(.13*SR);add(fx,a+.45+k*.15,sosfilt(butter(2,[1800,5200],'band',fs=SR,output='sos'),rng.standard_normal(n))*np.hanning(n),.4)
sting(a+1.95,[48,54,57,63],1.0,.2);boom(a+1.95,.9)
a=S[12];wusch(a,.8,2.6);quietsch(a+.1,.5,.06,500);wusch(S[13],.6,1.8)
for i in(12,13):
    for k in range(3):plopp(S[i]+.3+k*.6,.3,150)
t=S[14]+.2;q=.95
while t<S[16]+1.1:herz(t,.75);t+=q;q=max(.34,q*.93)
a=S[16];grad(a+.1,1.0,9);x=np.arange(int(1.3*SR))/SR;add(fx,a,np.sin(2*np.pi*(300*x+420*x*x))*np.minimum(1,x/.3)*np.minimum(1,(1.3-x)/.1),.07);pling(a+1.2,.6,2637);boom(a+1.2,1);knack(a+1.15,1)
for k in range(9):blub(a+1.4+k*.23,.4);plopp(a+1.5+k*.22,.35,170+20*(k%4))
add(fx,W(19,1)+.75,tuba(43,.25),.4)
a=S[20];wusch(a+.1,.8,3,True);harfe(a+.7,[67,72,76,79,84,88],.07,.35);drone(a+1.3,a+2.8,41,.2);boom(a+1.35,1);sting(a+1.35,[49,52,55,61],1.2,.18)
a=S[21];wusch(a,.35,2);clack(a+.3,1.2);clack(a+.95,1.2);sting(a+1.0,[60,64,67,72],1.2,.16)
quietsch(S[23]-.03,.3,.12,900);add(fx,W(23,3)+.7,tuba(43,.2),.35)
a=S[24];wusch(a,.35,2);clack(a+.35,1.2);boom(a+.9,1.2);sting(a+.9,[48,54,57,63],1.2,.24);pauke(a+.9,33,1)
a=S[26];wusch(a+.1,.6,3,True);boom(a+.75,1.3);knall(a+.75,.35);clack(a+.75,1.5);sting(a+1.5,[48,51,54,60],1.8,.2);pling(a+2.2,.35,1568)
for k in range(5):clack(a+.85+k*.09,.7-.12*k)
herz(T-1.3,.8);herz(T-.7,.9)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.12
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
