import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(11)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("E","Oma macht Obstsalat! Und wir sind *DRIN!*",.2,"W0",{}),
("B","Immerhin noch ohne *Dressing.*",.3,"B",{}),
("P","",1.9,"SPL",{"akt":"splat"}),
("T","",2.3,"",{"scene":"titel"}),
("K","Ich habe Haare! Ich habe *Grip!*",.1,"K",{}),
("P","",2.95,"KLET",{"akt":"klettern"}),
("G","Das war kein *Grip.*",.3,"G",{}),
("K","Aber Oma nimmt nur *frisches* Obst!",.2,"K0",{}),
("E","Bernd! Du musst sofort *ALT* werden!",.3,"EB",{}),
("B","Früher kostete eine Kugel Eis *fünfzig Cent.*",.15,"B",{}),
("P","",1.5,"FL",{"akt":"fleck","reif":[0,.33]}),
("B","Das Internet hat damals noch *gepiepst.*",.15,"B2",{"reif":[.33,.33]}),
("P","",1.7,"FL2",{"akt":"fleck","reif":[.33,.66]}),
("B","Wir heizen nicht für *draußen!*",.15,"B3",{"reif":[.66,.66]}),
("P","",1.5,"FL3",{"akt":"fleck","reif":[.66,1]}),
("X","Bananen machen andere *auch* reif!",.2,"X",{}),
("P","",2.2,"GAS",{"akt":"gas"}),
("K","Ich muss um acht ins *Bett.*",.2,"K2",{}),
("E","Und diese Musik ist viel zu *LAUT!*",1.0,"E",{}),
("G","Endlich Leute in meinem *Alter.*",.35,"G",{}),
("B","Jetzt bin ich alt und *fleckig.*",.35,"B",{}),
("E","Braune Bananen sind viel *süßer.*",.45,"E2",{}),
("B","Sprich lauter. Ich höre *schlecht.*",.2,"B2",{}),
("E","Ich habe gesagt, du bist *SÜSS!*",.7,"ALL",{}),
("B","Das hatte ich schon *verstanden.*",.5,"B3",{}),
("P","",2.6,"OMA",{"akt":"oma"}),
("K","Sie will uns nicht *mehr!*",.15,"K3",{}),
("P","",3.5,"",{"scene":"hof"}),
("P","",1.3,"D0",{"scene":"tonne","akt":"an"}),
("E","Sind wir jetzt *gerettet?*",.3,"D1",{"scene":"tonne"}),
("B","Nein. Das ist der *Ruhestand.*",.5,"D2",{"scene":"tonne"}),
("P","",2.7,"D3",{"scene":"tonne","akt":"schild"}),
("Z","",4.5,"",{"scene":"tonne","akt":"ende"})]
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
            if any(q in txt for q in('DRIN!','LAUT','SÜSS')):loud=[words[-1][1],t]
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
# ---- Musik Folge 11: Küchen-Samba, alte Schellackplatte, Celesta, schiefe Spieluhr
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
sal=np.zeros(N);alt=np.zeros(N);zar=np.zeros(N);tie=np.zeros(N)
I={o.get('akt'):i for i,o in enumerate(out) if o.get('akt') and o.get('akt')!='fleck'};FL=[i for i,o in enumerate(out) if o.get('akt')=='fleck']
F0=FL[0]-1;LAUT=next(i for i,o in enumerate(out) if any('LAUT' in w[0] for w in o['words']));HOF=next(i for i,o in enumerate(out) if o.get('scene')=='hof')
def klar(m,d=.3):   # Klarinette: nur ungerade Teiltöne
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12)*(1+.006*np.sin(2*np.pi*5.5*x)*np.minimum(1,x/.15));p=2*np.pi*np.cumsum(f)/SR;return sum(np.sin(p*k)/k**1.5 for k in(1,3,5,7))*np.minimum(1,x/.02)*np.minimum(1,(d-x)/.05)*.4
# 1 Küchen-Samba: Zupfbass, Shaker, Holz und eine flinke Klarinette
b=60/126/4
for n in range(int(S[F0]/b)+1):
    t=n*b;r=[45,45,50,50,43,43,48,47][(n//16)%8]
    add(sal,t,shaker(),.9 if n%4==2 else .45)
    if n%16 in(0,3,6,10,12):add(sal,t,zupf(r+(7 if n%16 in(6,12) else 0),.35),1.2)
    if n%16 in(0,3,6,10,12):add(sal,t,rim(),.35)
    if n%16 in(2,5,8,11,14):
        for m in((60,64,69),(62,65,69),(59,62,67),(60,64,67))[(n//32)%4]:add(sal,t,marimba(m,.3),.28)
    m=[76,None,None,77,None,76,None,None,72,None,69,None,71,None,72,None,74,None,None,76,None,74,None,None,71,None,67,None,68,None,71,None][n%32]
    if m:add(sal,t,klar(m,b*1.8),.5)
# 2 Alte Schellackplatte: langsamer Swing, je älter Bernd wird, desto mehr Platte
a0=S[F0];b2=60/104/3;CH=[(41,[60,65,69]),(38,[60,65,69]),(43,[58,62,65]),(36,[58,64,67])]
ML=[77,None,79,81,None,77,84,None,None,81,None,None,82,None,81,79,None,74,76,None,None,None,None,None,77,None,76,77,None,81,79,None,None,74,None,None,76,None,77,79,None,82,81,None,None,None,None,None]
roh_alt=np.zeros(N)
for n in range(int((E(LAUT)-a0)/b2)+1):
    t=a0+n*b2;r,ch=CH[(n//12)%4]
    if n%6==0:add(roh_alt,t,tuba(r if n%12==0 else r+(7 if r<40 else -5),.3),1)
    if n%6==3:
        for m in ch:add(roh_alt,t,zupf(m,.22),.7)
    if n%3==0 or n%6==5:add(roh_alt,t,hat(.05),.5)
    m=ML[n%48]
    if m:add(roh_alt,t,klar(m-5+0,b2*1.9),.75)
funk=sosfilt(butter(2,[420,2900],'band',fs=SR,output='sos'),roh_alt)*1.9
x=np.arange(N)/SR;funk*=1+.18*np.sin(2*np.pi*1.25*x)
w=np.interp(x,[S[F0],S[FL[2]]],[0,1]);alt=roh_alt*(1-w)+funk*w
ks=rng.random(N)>.9996;kn=np.zeros(N);kn[ks]=rng.standard_normal(ks.sum())*1.1;kn=lfilter([1],[1,-.55],kn)+rng.standard_normal(N)*.008;alt+=kn*w
# 3 Zart: Celesta und Streicher
z0=S[LAUT+2];z1=S[I['oma']];dd=1.7
for n in range(int((z1-z0)/dd)+1):
    ch=[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,65]][n%4]
    for m in ch:add(zar,z0+n*dd,streich(m,dd+.1),.3)
    add(zar,z0+n*dd,zupf(ch[0]-12,1.3),1)
    for k in range(6):add(zar,z0+n*dd+k*dd/6,celesta(ch[[0,2,3,1,3,2][k]]+12,1),.38)
# 4 In der Tonne: tiefes Brummen, Spieluhr leicht schief
ft=S[I['an']]+.5
for n in range(int((T-ft)/.42)+1):
    t=ft+n*.42
    if n%4==0:add(tie,t,streich([33,34,33,32][(n//4)%4]+12,1.75),1.2)
    m=[69,76,72,75,69,77,72,None][n%8]
    if m:add(tie,t,celesta(m+(12 if n%16>7 else 0),1.2),.6)
z=[np.zeros(N) for _ in range(4)]
K6=S[I['klettern']];K8=I['klettern']+2
zone(z[0],0,S[2]-.05,1);zone(z[0],S[4],K6-.05,1);zone(z[0],S[K8],S[F0]-.1,1);zone(z[1],S[F0],W(LAUT,6)+.42,1);zone(z[2],z0,z1-.1,1);zone(z[3],ft,T-.15,1)
for m0,zz,q in zip((sal,alt,zar,tie),z,(1.15,1.05,1.05,1)):mus+=m0*glatt(zz,.05)*q
def tropf(t,g=.5):
    x=np.arange(int(.22*SR))/SR;add(fx,t,np.sin(2*np.pi*(700*x-900*x*x))*np.exp(-x*18),g)
def platsch(t,g=1):
    n=int(.5*SR);x=np.arange(n)/SR;add(fx,t,lfilter([.25],[1,-.75],rng.standard_normal(n))*np.exp(-x*13)*.7,g);plopp(t,.8*g,120);boom(t,.5*g)
boom(0,.8);sting(0,[57,60,64,69],.8,.12);sting(W(0,6)-.02,[60,63,66],.9,.13)
a=S[2];x=np.arange(int(.55*SR))/SR;add(fx,a,np.sin(2*np.pi*(1500*x-950*x*x))*np.minimum(1,x/.05)*np.minimum(1,(.55-x)/.03),.1);platsch(a+.55,1.1)
for k in range(3):tropf(a+.95+k*.17,.35)
pling(a+1.35,.3,1568);add(fx,a+1.4,tuba(41,.3),.45)
a=S[3];wusch(a,.5,2,True);boom(a+.4,1)
for k,m in enumerate([69,72,76,81,84,81,88,93]):add(fx,a+.35+k*.1,celesta(m,1.3),.8)
add(fx,a+1.75,tuba(40,.3),.6);add(fx,a+2.05,tuba(33,.5),.6)
a=K6   # Klettern: Töne steigen, oben Stille, dann quietschend runter
for k in range(11):add(fx,a+.05+k*.125,marimba(60+k*2,.35),.75);plopp(a+.05+k*.125,.18,200+20*k)
pling(a+1.5,.35,2637);x=np.arange(int(.85*SR))/SR;add(fx,a+1.85,np.sin(2*np.pi*np.cumsum(1900-1500*x/.85+60*np.sin(2*np.pi*23*x))/SR)*np.minimum(1,x/.04)*np.minimum(1,(.85-x)/.05),.13);boom(a+2.68,1.1);clack(a+2.68,1.2);add(fx,a+2.7,tuba(36,.35),.5)
sting(W(F0-1,4),[56,59,62,65],.9,.14)
def flecken(t,n,d):
    for k in range(n):plopp(t+k*d/n,.55,150+45*(k%5))
flecken(S[FL[0]]+.1,6,.8);pling(S[FL[0]]+1.05,.35,1175)
a=S[FL[1]]   # Piepsen und Rauschen, selbst erfunden
for k,(f1,f2) in enumerate([(980,1400),(1650,1100),(980,2100),(1850,1250),(1500,2300)]):
    x=np.arange(int(.1*SR))/SR;add(fx,a+k*.115,(np.sin(2*np.pi*f1*x)+np.sin(2*np.pi*f2*x))*np.minimum(1,x/.005)*np.minimum(1,(.1-x)/.005),.13)
n=int(.55*SR);x=np.arange(n)/SR;add(fx,a+.6,sosfilt(butter(2,[900,3200],'band',fs=SR,output='sos'),rng.standard_normal(n))*(1+.8*np.sign(np.sin(2*np.pi*31*x)))*np.minimum(1,(.55-x)/.05),.13)
flecken(a+.55,8,.9)
clack(W(FL[2]-1,1)+.3,1.6);boom(W(FL[2]-1,1)+.3,.6)
a=S[FL[2]];flecken(a+.05,12,.95);sting(a+1.0,[53,57,60,65],1.1,.15);boom(a+1.0,.8)
a=S[I['gas']];wusch(a,1.3,2.2,True)
for k in range(5):blub(a+.15+k*.2,.35)
for k in range(3):plopp(a+1.2+k*.3,.9,300);pling(a+1.24+k*.3,.3,1500+300*k)
# Nadel rutscht von der Platte
a=W(LAUT,6)+.42;n=int(.38*SR);x=np.arange(n)/SR;add(fx,a,sosfilt(butter(2,[500,5200],'band',fs=SR,output='sos'),rng.standard_normal(n))*np.abs(np.sin(2*np.pi*(7*x+13*x*x)))*np.minimum(1,(.38-x)/.03),.75);clack(a+.4,1.2)
SU=LAUT+5;a=W(SU,5);boom(a,.8);sting(a,[60,64,67,72],1.3,.13)
for k in range(3):pl_=out[SU]['words'];add(fx,E(SU)-.55+k*.2,celesta(84-k*3,.8),.5-.13*k)
harfe(E(SU+1)-.45,[72,76,79,84],.05,.3)
a=S[I['oma']];boom(a+.15,1.1);drone(a,a+2.5,49,.2);wusch(a+.9,.3,1.8,True);wusch(a+1.3,.3,1.8,True);sting(a+1.75,[50,53,56,62],1.0,.17)
add(fx,a+1.75,tuba(41,.25),.45);add(fx,a+2.05,tuba(35,.45),.5)
a=S[HOF];quietsch(a+.15,.5,.09,420)
x=np.arange(int(.9*SR))/SR;add(fx,a+.95,np.sin(2*np.pi*(1300*x-560*x*x))*np.minimum(1,x/.05)*np.minimum(1,(.9-x)/.05),.09)
for k in range(4):boom(a+1.75+k*.17,.55);plopp(a+1.75+k*.17,.5,130+30*k)
quietsch(a+2.45,.3,.08,600);knall(a+2.78,.3);boom(a+2.78,1.3);clack(a+2.78,1.6);sting(a+2.95,[45,48,51,57],1.1,.2)
a=S[I['an']];drone(a,a+1.2,46,.2);clack(a+.5,1.4);pling(a+.52,.25,2093);clack(a+.72,1.4);tropf(a+.95,.4)
pling(W(I['schild']-1,4)+.6,.3,880);add(fx,W(I['schild']-1,4)+.75,tuba(38,.35),.4)
a=S[I['schild']];wusch(a,.5,2);clack(a+.75,1.3);boom(a+.8,1.1);sting(a+.8,[48,51,54,60],1.5,.2)
for k in range(5):plopp(a+1.6+k*.19,.4,420+60*k)
a=S[I['ende']]
for k in range(6):plopp(a+.25+k*.16,.35,380+50*(k%3))
boom(a+1.2,1);sting(a+1.2,[45,51,57,60],1.6,.17)
for k in range(3):tropf(a+2.4+k*.8,.3)
herz(T-1.3,.8);herz(T-.7,.9)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.12
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
