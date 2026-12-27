import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(7)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("Q","Gute Nacht, kleine *NUSS!*",.25,"LOCH",{"scene":"erde","auf":1,"tgt":"E"}),
("E","Ich bin kein *VORRAT!*",.3,"LE",{"scene":"erde","auf":1}),
("Q","Doch. Du bist mein *Februar.*",.75,"LQ",{"scene":"erde","auf":1,"zu":1}),
("T","",2.8,"",{}),
("B","Eichhörnchen, wo ist *Erika?*",.3,"B",{"tgt":"Q"}),
("Q","Sehr gut *vergraben.*",.35,"Q",{"tgt":"B"}),
("B","Und in welchem *Topf?*",.45,"BQ",{"tgt":"Q"}),
("Q","Das habe ich ... *VERGESSEN.*",.35,"Q",{"tgt":"B"}),
("P","",3.0,"PAN",{}),
("G","Eichhörnchen vergessen viele ihrer *Nüsse.*",.3,"G",{"tgt":"B"}),
("K","Und daraus wachsen dann *BÄUME!*",.45,"K",{"tgt":"B"}),
("E","Ich will kein Baum *WERDEN!*",.75,"UE",{"scene":"erde","keim":1}),
("E","Hallo? Können Sie mir *helfen?*",.35,"U",{"scene":"erde","wurm":1}),
("P","",3.9,"U",{"scene":"erde","wurm":2}),
("B","Ich grabe nur, weil mir *langweilig* ist.",.4,"B",{"tgt":"P9","grab":1}),
("P","",4.65,"",{"scene":"funde"}),
("G","Die suchen sie seit drei *Jahren.*",.5,"G",{"tgt":"B"}),
("B","Erika, ich muss dir etwas *sagen.*",.5,"L",{"tgt":"P9","liebe":1}),
("B","Ohne dich schmeckt alles nur nach *Banane.*",.7,"L2",{"tgt":"P9","liebe":1}),
("E","Bernd? Ich bin hier *DRÜBEN!*",.5,"E",{"tgt":"B","plopp":1}),
("B","Das hat niemand *gehört.*",.4,"B",{"tgt":"E"}),
("K","Ich habe alles *mitgeschrieben.*",.55,"K",{"tgt":"B","block":1}),
("G","Und wer ist dann in *diesem* Topf?",.5,"G",{"tgt":"B"}),
("N","Ich mag dich *auch.*",.5,"N",{"tgt":"P9"}),
("Z","",5.2,"Z",{"tgt":"P9"})]
SAY={"Das habe ich ... VERGESSEN.":"Das habe ich vergessen."}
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
            if any(q in txt for q in('VORRAT','BÄUME','WERDEN','DRÜBEN','VERGESSEN')):loud=[words[-1][1],t]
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
# Gartenmusik: Ukulele im Swing, 116 Schläge pro Minute
garten=np.zeros(N);b4=60/116;AK=[[67,72,76],[69,72,77],[67,71,74],[67,72,76]];BA=[48,53,43,48]
ME=[79,None,76,79,81,79,None,None, 77,None,81,77,84,81,None,None, 79,None,74,79,83,81,79,None, 76,79,84,None,72,None,None,None]
for n in range(int(T/b4)+1):
    t=n*b4;k=(n//4)%4;sw=b4*.64
    add(garten,t,zupf(BA[k]+(7 if n%4==2 else 0),.5),.9 if n%2==0 else 0)
    if n%2:
        for j,m in enumerate(AK[k]):add(garten,t+j*.012,zupf(m,.35),.42)
    for j,m in enumerate(AK[k][::-1]):add(garten,t+sw+j*.012,zupf(m,.25),.24)
    add(garten,t,shaker(),.5);add(garten,t+sw,shaker(),.8)
    for j in(0,1):
        m=ME[(n*2+j)%32]
        if m:add(garten,t+j*sw,pfeife(m,.24),.26)
# Unter der Erde: Marimba mit Echo, langsam und tief
unten=np.zeros(N)
for n in range(int(T/.42)+1):
    m=[45,52,57,51,45,52,56,50][n%8]
    for e,q in((0,1),(.21,.4),(.42,.2)):add(unten,n*.42+e,marimba(m),.6*q)
    if n%4==2:
        for e,q in((0,1),(.21,.45),(.42,.25)):add(unten,n*.42+e,marimba([76,75,72,71][(n//4)%4]),.3*q)
zg=np.zeros(N);zu=np.zeros(N)
zone(zg,S[4],E(6),1);zone(zg,S[8],E(10),1);zone(zg,S[14],E(16),1);zone(zg,S[20],E(21),1)
zone(zu,S[0],E(2)-.5,1.05);zone(zu,S[11],E(13),1.05)
mus+=garten*glatt(zg)+unten*glatt(zu)
def schaufel(t,g=1):   # Löffel in die Erde, Erde fliegt
    n=int(.3*SR);x=np.arange(n)/SR;y=sosfilt(butter(2,[500,3200],'band',fs=SR,output='sos'),rng.standard_normal(n));add(fx,t,y*(np.exp(-x*22)+.7*np.exp(-((x-.17)/.05)**2)),.42*g);add(fx,t+.01,np.sin(2*np.pi*2900*x)*np.exp(-x*40),.07*g)
def klumpen(t,g=1):   # Erde plumpst
    n=int(.22*SR);x=np.arange(n)/SR;add(fx,t,np.sin(2*np.pi*(80*x+2*(1-np.exp(-x*40))))*np.exp(-x*20)+lfilter([.12],[1,-.88],rng.standard_normal(n))*np.exp(-x*24),.6*g)
def plopp(t,g=.5):
    x=np.arange(int(.16*SR))/SR;add(fx,t,np.sin(2*np.pi*(260*x+2600*x*x))*np.exp(-x*16)*np.minimum(1,x/.004),g)
def quietsch(t,d=.35,g=.09):
    x=np.arange(int(d*SR))/SR;add(fx,t,np.sin(2*np.pi*np.cumsum(700+500*np.sin(np.pi*x/d))/SR)*np.sin(np.pi*x/d),g)
# 1) Haken: Erde fällt
boom(0,.6);schaufel(0,1.1)
for o in np.arange(.35,E(2)-.6,.62):klumpen(o,.55)
boom(W(0,2),.45);sting(W(1,3),[51,57,60,66],.9,.13)
for k in range(9):klumpen(E(2)-.62+k*.07,1.1)
wusch(E(2)-.65,.7,2.6,True);boom(E(2)-.02,1)
# 2) Titel: Buchstaben wachsen
a=S[3]
for k in range(9):plopp(a+.2+k*.11,.34);add(mus,a+.2+k*.11,zupf([60,64,67,72,76,79,84,88,91][k],.6),.8)
boom(a+1.4,.9);sting(a+1.4,[60,64,67,72],1.1,.15)
# 3) Verhör am Fenster
quietsch(S[5]+.05,.25,.05)
drone(S[7],E(7)-.5,49,.13);pauke(W(7,3)-.02,38,.6);kr=E(7)-.3
for k,m in enumerate([67,66,65,60]):add(fx,S[8]+.05+k*.2,tuba(m-19,.3 if k<3 else .7),.5)
for k in range(10):plopp(S[8]+.5+k*.22,.13)
sting(W(10,4),[60,64,67],.6,.09)
# 4) Unter der Erde
plopp(E(11)-.6,.7);pling(E(11)-.55,.25,1760);sting(W(11,4),[50,56,59,65],1,.13)
quietsch(S[12]+.2);quietsch(S[12]+1)
a=S[13];plopp(a+.35,.5);klumpen(a+1.55,.8);plopp(a+1.6,.6);quietsch(a+1.75);plopp(a+2.45,.5);pling(a+2.5,.3,2093);pling(a+2.62,.3,2637)
# 5) Graben und Funde
for o in(.1,.9,1.7,2.4):schaufel(S[14]+o,.55)
for k in range(3):
    a=S[15]+k*1.55;schaufel(a+.03,1);schaufel(a+.25,1);wusch(a+.42,.2,1.6);plopp(a+.5,.5)
    for j,m in enumerate([72,76,79]):add(fx,a+.56+j*.06,pl(m+[0,5,2][k],.7),.3)
# 6) Geständnis: Spieluhr im Dreivierteltakt, bricht ab
a=S[17]
WA=[(76,0),(79,1),(84,2),(83,3),(79,4),(76,5),(77,6),(81,7),(86,8),(84,9),(81,10),(79,11),(76,12),(79,13),(84,14),(88,15)]
q=(E(18)-a)/17
for m,k in WA:add(mus,a+k*q,pl(m,1.1),.42)
for k in range(17):add(mus,a+k*q,zupf([48,60,64,43,59,62,41,57,60,43,59,65][k%12],.6),.5 if k%3==0 else .28)
a=S[19];klumpen(a,1.2);plopp(a+.05,.8);boom(a,.6);sting(W(19,4),[62,66,69],.6,.09)
pling(E(21)-.45,.35,2093)
# 7) Stimme aus dem Topf
drone(S[22]+.3,S[23]+.3,46,.2);a=S[23]
for k in range(4):klumpen(a-.35+k*.12,.35)
for k,m in enumerate([88,91,95,100]):add(fx,W(23,3)+.25+k*.09,pl(m,1.2),.16)
a=S[24];boom(a,1.1);sting(a,[45,51,54,60],1.8,.2)
for k in range(12):add(mus,a+.5+k*.36,zupf([45,52,51,52,45,53,52,48][k%8],.6),.9);add(mus,a+.68+k*.36,marimba([69,72,75,72,69,77,76,72][k%8]),.28)
quietsch(a+1.1,.5,.06);plopp(a+1.6,.5);plopp(T-.75,.6);boom(T-.5,1)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
