import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream,raw as roh,trim,warp,hear,N as NN,VO,align
import pyworld as pw,pickle,hashlib,os
SR=44100;rng=np.random.default_rng(12)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("B","Kartoffeln haben wirklich *Augen.*",.15,"H1",{"dunkel":1}),
("E","Und wie viele davon sind in dieser *TONNE?*",.1,"H2",{"dunkel":1}),
("P","",1.7,"H3",{"dunkel":1,"akt":"augen"}),
("T","",2.3,"TI",{"dunkel":1}),
("K","Das sind sechs Monster! Und alle starren auf *MICH!*",.15,"K",{"dunkel":1}),
("G","Dann mache ich mal *Licht.*",.35,"G",{"dunkel":1}),
("P","",2.3,"AN",{"akt":"an"}),
("M","Nicht sechs Monster. Eine *Mama.*",.3,"M1",{}),
("M","Und ich sehe *ALLES!*",.75,"M2",{"akt":"alles"}),
("M","Das sind ja meine *Brillen!*",.1,"EB",{}),
("P","",2.1,"FLUG",{"akt":"flug"}),
("E","Ich bin wieder *jung!*",.2,"E",{}),
("B","Und was ist mit *mir?*",.15,"B",{}),
("M","Du bist wirklich *alt.*",.5,"M3",{}),
("M","Mein Sohn ruft mich *nie* an.",.25,"M1",{}),
("E","Papa Frita? Der mit dem *Schnurrbart?*",.15,"E2",{}),
("M","Den hat er von *mir.*",.35,"M4",{"akt":"schal"}),
("P","",1.3,"M5",{"akt":"bart"}),
("M","Und wer hat ihm seine *Liebe* gestanden?",.35,"M3",{}),
("B","Das war der falsche *Blumentopf.*",.35,"B2",{"akt":"alleb"}),
("M","Willkommen in der Familie, *Schwiegersohn!*",.35,"UM",{"akt":"arm"}),
("E","Finger weg! Das ist *MEINE* Banane!",1.1,"E3",{"akt":"meine"}),
("K","Hat sie gerade *meine* gesagt?",.15,"K2",{}),
("E","*Eine!* Ich habe *eine* gesagt!",.35,"E",{"akt":"eine"}),
("P","",4.3,"",{"scene":"schacht"}),
("B","Seht ihr? Ich werde *gerettet!*",.3,"HO",{"akt":"hoch"}),
("G","Nein. Er wird *gebacken.*",.35,"G2",{}),
("E","Das ist doch *MEINE* Banane!",.4,"E4",{}),
("P","",1.5,"",{"scene":"ofen","akt":"ofen"}),
("B","Ein Solarium? Ich bin doch schon *braun!*",.5,"",{"scene":"ofen"}),
("Z","",4.5,"",{"scene":"ofen","akt":"ende"})]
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
            if any(q in txt for q in('TONNE','MICH','ALLES','MEINE')):loud=[words[-1][1],t]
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
# ---- weitere Instrumente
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
I={o.get('akt'):i for i,o in enumerate(out) if o.get('akt')};SCH=next(i for i,o in enumerate(out) if o.get('scene')=='schacht')
def akk(m,d):   # Akkordeon: zwei leicht verstimmte Zungen
    x=np.arange(int(d*SR))/SR;y=sum(np.sin(2*np.pi*440*2**((m-69)/12)*q*k*x+k)/k**1.1 for q in(1,1.007) for k in range(1,8));return y*np.minimum(1,x/.03)*np.minimum(1,(d-x)/.05)*.13
def mando(m,d=.3):  # Mandoline: schnell wiederholter Anschlag
    y=np.zeros(int((d+.3)*SR))
    for k in range(max(1,int(d/.075))):
        z=zupf(m,.22);i=int(k*.075*SR);y[i:i+len(z)]+=z[:len(y)-i]*(.8 if k else 1)
    return y
def sirene(m1,m2,d):  # Theremin
    x=np.arange(int(d*SR))/SR;m=m1+(m2-m1)*np.clip(x/(d*.6),0,1);f=440*2**((m-69)/12)*(1+.014*np.sin(2*np.pi*5.6*x));p=2*np.pi*np.cumsum(f)/SR;return (np.sin(p)+.2*np.sin(2*p))*np.minimum(1,x/.15)*np.minimum(1,(d-x)/.2)*.3
def tropf(t,g=.5):
    x=np.arange(int(.22*SR))/SR;add(fx,t,np.sin(2*np.pi*(700*x-900*x*x))*np.exp(-x*18),g)
def chor(m,d):  # Ah-Chor
    x=np.arange(int(d*SR))/SR;y=np.zeros(len(x))
    for q,o in((1,0),(1.006,1),(.994,2)):
        f=440*2**((m-69)/12)*q*(1+.006*np.sin(2*np.pi*5*x+o));p=2*np.pi*np.cumsum(f)/SR;f0=f.mean()
        for k in range(1,12):y+=np.sin(p*k+o)*(np.exp(-((k*f0-800)/260)**2)+.6*np.exp(-((k*f0-1150)/220)**2)+.25/k)
    return y*np.minimum(1,x/.35)*np.minimum(1,(d-x)/.5)*.07
gru=np.zeros(N);tar=np.zeros(N);him=np.zeros(N);bos=np.zeros(N)
# 1 Grusel in der Tonne: Theremin, tiefe Saiten, Puls
d0=S[I['an']];b=.46
for n in range(int(d0/b)+1):
    t=n*b
    if n%2==0:add(gru,t,zupf([33,33,36,35][(n//8)%4],.9),1.2)
    if n%4==3:add(gru,t,rim(),.5)
    if n%8==0:add(gru,t,streich([45,45,48,47][(n//8)%4],b*8),.9)
    if n%8==4:add(gru,t,sirene([69,72,75,71][(n//8)%4],[72,69,71,76][(n//8)%4],b*3.6),.55)
# 2 Mamas Tarantella im 6/8-Takt: Akkordeon, Mandoline, Tamburin (eigene Melodie)
a0=S[I['an']]+.95;b=60/152/3*1.5
HA=[(45,[57,60,64]),(45,[57,60,64]),(50,[57,62,65]),(45,[57,60,64]),(52,[56,59,62]),(52,[56,59,62]),(45,[57,60,64]),(52,[56,59,64])]
ME=[69,71,72,76,None,72, 71,72,71,69,None,None, 74,76,77,81,None,77, 76,None,72,69,None,None, 71,74,77,76,None,74, 71,None,68,64,None,68, 69,72,76,74,None,71, 68,71,74,76,None,None]
for n in range(int((S[I['meine']]-a0)/b)+4):
    t=a0+n*b;r,ch=HA[(n//6)%8]
    if n%6==0:add(tar,t,tuba(r if r<48 else r-12,.26),.8)
    if n%6==3:add(tar,t,tuba(r-5 if r>=45 else r+7,.2),.55)
    if n%6 in(2,5):
        for m in ch:add(tar,t,akk(m,b*.85),.42)
    add(tar,t,shaker(),.95 if n%3==0 else .4)
    m=ME[n%48]
    if m:
        add(tar,t,mando(m+(12 if (n//48)%2 else 0),b*(1.7 if ME[(n+1)%48] is None else .8)),.55)
        if (n//48)%2==0:add(tar,t,akk(m,b*(1.8 if ME[(n+1)%48] is None else .95)),.55)
# 3 Der Deckel geht auf: Chor und Harfe
h0=S[SCH]+.25;h1=S[I['hoch']+1]
for k,ch in enumerate([[53,60,65,69],[55,62,67,71],[53,60,65,72],[52,60,64,67]]):
    for m in ch:add(him,h0+k*1.75,chor(m,2.1),.9)
    for j in range(7):add(him,h0+k*1.75+j*.16,celesta(ch[j%4]+12*(1+j//4),1.2),.33)
# 4 Backofen-Bossa: warm, entspannt, mit tickender Eieruhr
o0=S[I['ofen']]+.3;b=60/132/2
for n in range(int((T-o0)/b)+1):
    t=o0+n*b;r,ch=[(45,[60,64,67,71]),(50,[60,65,69,72]),(43,[59,62,65,69]),(48,[59,64,67,71])][(n//8)%4]
    if n%8 in(0,3,4,7):add(bos,t,zupf(r+(7 if n%8 in(3,4) else 0),.5),1.25)
    if n%8 in(0,3,6):
        for m in ch:add(bos,t,marimba(m,.5),.3)
    if n%16 in(0,3,6,10,12):add(bos,t,rim(),.4)
    add(bos,t,shaker(),.35)
    m=[76,None,79,None,None,77,76,None,72,None,None,None,74,None,71,None][n%16]
    if m:add(bos,t,floete(m,b*1.8),.5)
z=[np.zeros(N) for _ in range(4)];STOP=W(I['meine'],4)+.05
zone(z[0],0,S[3]-.05,1);zone(z[0],S[4],S[I['an']]-.25,1);zone(z[1],a0-.02,STOP,1);zone(z[1],S[I['eine']],E(I['eine'])-.1,1);zone(z[2],h0,h1-.05,1);zone(z[3],o0,T-.12,1)
for m0,zz,q in zip((gru,tar,him,bos),z,(1.1,1.15,1.1,1.15)):mus+=m0*glatt(zz,.05)*q
# Effekte
boom(0,.8);drone(0,S[3]-.2,44,.13);tropf(.05,.4)
a=S[I['augen']]
for k in range(6):plopp(a+.1+k*.19,.8,240+55*k);pling(a+.12+k*.19,.22,1100+190*k)
sting(a+1.28,[45,51,57,60],1.1,.2);boom(a+1.28,1)
a=S[3];wusch(a,.5,2,True);boom(a+.3,1.1)
for k in range(11):plopp(a+.3+k*.08,.4,300+30*k)
add(fx,a+1.5,tuba(40,.25),.5);add(fx,a+1.8,tuba(33,.45),.55)
for k in range(5):herz(S[4]+.1+k*.62,.55)
a=S[I['an']];clack(a-.18,1.5);clack(a+.02,1.3);pling(a+.05,.3,2093);boom(a+.18,1.3);sting(a+.2,[48,55,60,64,70],.8,.2)
for k in range(3):pling(a+1.15+k*.16,.12,1900+300*k)
a=W(I['alles'],3)
for k in range(6):plopp(a+.35+k*.09,.45,380+70*k)
boom(a+.95,.7)
a=S[I['flug']]
for k in range(3):wusch(a+.05+k*.42,.45,2.6,True);plopp(a+.06+k*.42,.8,300);clack(a+.52+k*.42,1.2);pling(a+.53+k*.42,.4,1568*1.19**k)
harfe(a+1.55,[72,76,79,84,88],.05,.4)
pl3=I['flug']+3;add(fx,E(pl3)-.5,tuba(38,.22),.5);add(fx,E(pl3)-.22,tuba(33,.4),.5)
a=S[I['bart']];wusch(a-.3,.4,2.4);boom(a,1.2);sting(a,[52,56,59,64,68],1.1,.24);pling(a+.35,.35,2637)
a=S[I['alleb']-1];quietsch(E(I['alleb']-1)-.34,.28,.07,500)
a=W(I['alleb'],4);add(fx,a+.45,tuba(36,.3),.45)
a=S[I['arm']];wusch(a+.1,.5,2.2,True);quietsch(W(I['arm'],4)+.1,.3,.08,620);herz(W(I['arm'],4)+.3,.6)
# Musik bricht ab, Grille zirpt
a=STOP;n=int(.3*SR);x=np.arange(n)/SR;add(fx,a,sosfilt(butter(2,[500,5200],'band',fs=SR,output='sos'),rng.standard_normal(n))*np.abs(np.sin(2*np.pi*(7*x+13*x*x)))*np.minimum(1,(.3-x)/.03),.6);boom(a,.8)
for q in(E(I['meine'])-.85,E(I['meine'])-.4):
    for k in range(4):
        x=np.arange(int(.04*SR))/SR;add(fx,q+k*.06,np.sin(2*np.pi*4300*x)*np.sin(np.pi*x/.04),.12)
a=S[SCH];quietsch(a+.05,.6,.09,380);wusch(a+.1,.8,2,True);harfe(a+.3,[65,69,72,77,81,84,89],.07,.4)
pling(a+2.0,.3,1760);wusch(a+1.75,.35,1.8,True);add(fx,a+2.55,tuba(38,.3),.4);wusch(a+3.3,.7,2.8,True);boom(a+4.0,.9)
pauke(E(I['hoch']+1)-.55,38,.9);pauke(E(I['hoch']+1)-.3,33,1)
a=W(I['hoch']+2,3);boom(a,1);sting(a,[57,60,64,69],1.2,.16)
a=S[I['ofen']];clack(a+.05,1.6);boom(a+.05,1);drone(a,T-.2,58,.06)
for k in range(int((T-a-.4)/.5)):clack(a+.4+k*.5,.22 if k%2 else .32)
pling(a+.75,.35,1318)
a=S[I['ende']];boom(a+.55,.9);sting(a+.55,[57,60,64,67],1.5,.14)
pling(T-.75,.55,2489);pling(T-.55,.5,2489)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.12
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
