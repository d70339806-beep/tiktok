import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(7)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("B","Warum sitze ich in einem *Mixer?*",.3,"MB",{"tgt":"K"}),
("K","Oma findet ihre *ZÄHNE* nicht!",.3,"K",{"tgt":"M"}),
("E","Und was isst man ohne *ZÄHNE?*",.3,"ME",{"tgt":"K"}),
("P","",2.5,"M",{"zettel":1}),
("T","",2.8,"",{}),
("E","Bernd! Dann sind wir endlich *ZUSAMMEN!*",.3,"ME",{"tgt":"B"}),
("B","Ja, aber leider *püriert.*",.45,"MB",{"tgt":"E"}),
("B","Kevin, gib Oma das *Gebiss* zurück!",.35,"MB",{"tgt":"K"}),
("K","Aber es will nicht *MEHR!*",.45,"K2",{"weg":1}),
("P","",3.2,"",{"scene":"jagd"}),
("X","Können Sie nicht *anklopfen?*",.3,"X",{"scene":"bad"}),
("K","Dietmar, was machst du im *Waschbecken?*",.3,"KB",{"scene":"bad"}),
("X","Ich wasche meine *Schuppen.*",.45,"X",{"scene":"bad"}),
("K","Los, Gebiss, zurück ins *GLAS!*",.3,"KB",{"scene":"bad"}),
("P","",4.0,"SP",{"scene":"bad","paste":1}),
("X","Dreißig Jahre gekaut, und nie *Urlaub.*",.4,"X",{"scene":"bad"}),
("P","",2.4,"M",{"finger":1}),
("E","Falls das schiefgeht: Ich mag dich *AUCH!*",.4,"ME",{"tgt":"B","finger":2}),
("B","Das hat gestern schon eine *Kartoffel* gesagt.",.4,"MB",{"tgt":"E","finger":2}),
("K","Moment! Das Glas ist *BESETZT!*",.3,"GL",{"scene":"bad"}),
("P","",3.6,"GL2",{"scene":"bad","liebe":1}),
("P","",2.3,"MO",{"grins":1}),
("E","Oma hat wieder Zähne! Wir sind *GERETTET!*",.3,"ME",{"tgt":"B"}),
("B","Jetzt kann sie uns wieder *beißen.*",.45,"MB",{"tgt":"E"}),
("K","Und wem gehören die *ANDEREN* Dritten?",.3,"K",{"tgt":"M"}),
("G","Das sind die *Vierten.*",.1,"K",{}),
("Z","",5.2,"Z",{})]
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
            if any(q in txt for q in('ZÄHNE','ZUSAMMEN','MEHR','BESETZT','GERETTET')):loud=[words[-1][1],t]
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
# ---- Musik Folge 7: Zeitbomben-Pizzicato (Küche), Blech-Galopp (Jagd), Fahrstuhl-Bossa (Bad), Harfe (Liebe)
kue=np.zeros(N);b1=60/104
for n in range(int(T/b1*2)+1):
    t=n*b1/2;m=[45,None,48,None,51,None,48,50,45,None,48,None,52,51,50,48][n%16]
    if m:add(kue,t,zupf(m,.4),.9);add(kue,t,zupf(m+12,.3),.35)
    if n%2==0:
        x=np.arange(int(.03*SR))/SR;add(kue,t,np.sin(2*np.pi*(2100 if n%4 else 1600)*x)*np.exp(-x*160),.33)   # Uhr tickt
    if n%16 in(10,13):add(kue,t,marimba([69,72,71,75][(n//16)%4]),.4)
bad=np.zeros(N);b2=60/126;BK=[[60,64,67,71],[57,60,64,67],[62,65,69,72],[55,59,62,65]];BB=[48,45,50,43]
MEL=[79,None,None,76,None,77,79,None,76,None,None,72,None,None,None,None,77,None,None,74,None,76,77,None,74,None,71,None,None,None,None,None]
def orgel(m,d):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);return (np.sin(2*np.pi*f*x)+.4*np.sin(4*np.pi*f*x)+.2*np.sin(6*np.pi*f*x))*(1+.12*np.sin(2*np.pi*6*x))*np.minimum(1,x/.01)*np.minimum(1,(d-x)/.05)*.3
for n in range(int(T/b2*2)+1):
    t=n*b2/2;k=(n//8)%4
    if n%8 in(0,3,4,7):add(bad,t,zupf(BB[k]+(7 if n%8>3 else 0),.5),1.0)
    if n%16 in(0,3,6,10,13):
        for m in BK[k]:add(bad,t,orgel(m,.16),.26)
    add(bad,t,shaker(),.8 if n%2 else .45)
    m=MEL[n%32]
    if m:add(bad,t,orgel(m,.26),.6)
zk=np.zeros(N);zb=np.zeros(N)
zone(zk,W(0,5)+.6,E(3),1);zone(zk,S[5],E(8),1);zone(zk,S[16],E(18),1.15);zone(zk,S[22],E(24),1)
zone(zb,S[10],W(13,4)+.2,1);zone(zb,S[14]+2.6,E(15),1);zone(zk,E(6)-.5,E(6),0)
mus+=kue*glatt(zk)+bad*glatt(zb)
def plopp(t,g=.5):
    x=np.arange(int(.16*SR))/SR;add(fx,t,np.sin(2*np.pi*(260*x+2600*x*x))*np.exp(-x*16)*np.minimum(1,x/.004),g)
def quietsch(t,d=.35,g=.09,f=700):
    x=np.arange(int(d*SR))/SR;add(fx,t,np.sin(2*np.pi*np.cumsum(f+500*np.sin(np.pi*x/d))/SR)*np.sin(np.pi*x/d),g)
def klapp(t,n=4,dt=.085,g=.8):   # Gebiss klappert
    for k in range(n):clack(t+k*dt,g*(1 if k%2==0 else .7))
def mixer(t,d,g=.3):   # Mixer heult auf
    x=np.arange(int(d*SR))/SR;f=60+190*(1-np.exp(-x*3.5));p=np.cumsum(f)/SR;y=(2*(p%1)-1)+.6*(2*((p*3.01)%1)-1)+.5*rng.standard_normal(len(x));y=lfilter([.3],[1,-.7],y);add(fx,t,y*np.minimum(1,x/.05)*np.minimum(1,(d-x)/.12),g)
def tropf(t,g=.2):
    x=np.arange(int(.12*SR))/SR;add(fx,t,np.sin(2*np.pi*(900*x+5200*x*x))*np.exp(-x*32),g)
def harfe(t,ns,dt=.06,g=.35):
    for k,m in enumerate(ns):add(fx,t+k*dt,pl(m,1.2),g)
def blech(m,d=.2):return saege(m,d,.3)+saege(m+.08,d,.3)*.6
# 1) Haken
boom(0,.8);pling(.02,.35,1500);sting(W(0,5)+.55,[50,56,59,65],1.1,.16);sting(W(1,3),[55,58,61],.8,.12)
a=S[3];wusch(a,.35,2);clack(a+.42,.9);boom(a+.42,.6);pling(a+1.05,.3,1760);sting(a+1.45,[48,54,57,63],1.0,.18)
# 2) Titel: Mixer
a=S[4];mixer(a+.02,1.05,.2)
for k in range(9):plopp(a+.95+k*.055,.4)
boom(a+1.65,1);sting(a+1.65,[60,64,67,72],1.1,.16);harfe(a+1.65,[72,76,79,84],.05,.2)
# 3) zusammen/püriert
harfe(W(5,5),[67,71,74,79,83],.05,.26);add(fx,W(6,3)+.62,tuba(41,.5),.55);add(fx,W(6,3)+.95,tuba(36,.6),.55)
klapp(S[7]+.5,3);klapp(E(7)-.35,4)
a=E(8);klapp(a-.55,5);wusch(a-.2,.3,2.5)
# 4) Jagd: Galopp
a=S[9];q=3.2/20
for n in range(20):
    t=a+n*q;add(fx,t,kick(),.6 if n%2==0 else 0)
    if n%2:add(fx,t,klatsch(),.35)
    add(fx,t,blech([48,60,55,60][n%4]+(5 if 8<=n<12 else 0)-12*(n%2==0),.12),.24)
    clack(t+.02,.35)
for n,m in enumerate([72,72,72,76,79,76,79,84, 77,77,77,81,84,81,77,None,79,83,86,91]):
    if m:add(fx,a+n*q,blech(m,.11),.26)
    if m and n%2==0:add(fx,a+n*q+q/2,blech(m,.06),.16)
quietsch(E(9)-.5,.45,.12,900);boom(E(9)-.05,.9)
# 5) Bad
for t in np.arange(S[10],E(15),.83):
    if not S[14]<t<E(14)-1:tropf(t,.11)
for k in range(3):quietsch(S[12]+.15+k*.3,.2,.05,1300)
pling(W(12,3)+.6,.35,2093);klapp(W(13,1),2)
a=S[14];klapp(a+.12,2,.12,1.1);wusch(a+.36,1.9,1.5)
for k in range(11):plopp(a+.45+k*.17+(.12 if k>2 else 0),.26)
boom(a+2.6,1);sting(a+2.6,[53,57,60,65],1.2,.18);klapp(a+3.1,4)
# 6) Finger am Mixer
a=S[16];drone(a,E(18)-.2,46,.13)
for k in range(5):pauke(a+.15+k*.42,36+k,.6)
wusch(a,.5,1.8,True);pling(a+1.75,.3,1320)
harfe(W(17,3),[72,76,79,84],.07,.26);add(fx,W(18,5)+.75,tuba(43,.3),.4)
# 7) Glas und Liebe
sting(W(19,4),[60,64,69],.7,.1);a=S[20]
for k,m in enumerate([60,64,67,71,72,76,79,83,84,88,91,95]):add(fx,a+.1+k*.07,pl(m,1.4),.24)
wusch(a+.95,.3,1.6);plopp(a+1.25,1);wusch(a+1.25,.5,2.4)
for k,m in enumerate([76,79,84,83,79,76,77,81,86]):add(mus,a+1.5+k*.23,pl(m,1.0),.6);add(mus,a+1.5+k*.23,zupf([48,64,67][k%3],.5),.7)
klapp(a+1.8,3);klapp(a+2.3,3);klapp(a+2.8,4)
# 8) Oma lächelt
a=S[21];boom(a,1);drone(a,a+1.2,44,.16);klapp(a+1.0,2,.16,1.3);pling(a+1.35,.5,2637);pling(a+1.45,.35,3520)
harfe(W(22,6),[72,76,79,84,88],.05,.26);add(fx,W(23,5)+.62,tuba(40,.35),.5);add(fx,W(23,5)+.95,tuba(34,.6),.5)
sting(W(25,3),[50,53,56,62],1.4,.15)
# 9) Schluss
a=S[26];boom(a,1);drone(a+.2,T-.3,46,.16)
for k in range(5):pauke(a+.8+k*.62,36,.7)
for k in range(9):add(mus,a+.4+k*.5,zupf([45,52,51,52][k%4],.6),.8)
klapp(a+2.2,2,.16,1.2);klapp(a+3.1,2,.16,1.2);pling(a+3.4,.5,2637);boom(T-.5,1)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
