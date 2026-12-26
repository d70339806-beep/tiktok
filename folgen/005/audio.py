import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(7)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("H","Stopp! Du bist keine *BEERE!*",.2,"EH",{"tgt":"E"}),
("E","Ich heiße *ERDBEERE!*",.3,"E",{"tgt":"H"}),
("H","Das ist nur dein *Künstlername.*",.5,"H",{"tgt":"E"}),
("T","",2.7,"EH",{}),
("H","Hier kommen nur echte *Beeren* rein.",.9,"PAN",{"tgt":"B"}),
("B","Ich bin eine *Banane.*",.3,"B",{"tgt":"H"}),
("P","",3.0,"EH",{"scan":["B"]}),
("H","Die Banane *ist* eine Beere.",.3,"H",{"tgt":"B"}),
("E","Was? Der ist doch *KRUMM!*",.3,"E",{"tgt":"H"}),
("B","Das ist der schönste Tag meines *Lebens.*",.7,"C",{}),
("P","",3.75,"EH",{"scan":["K","X","G"]}),
("H","Auf dem Foto sind Sie viel *glatter.*",.35,"EH",{"scene":"ausweis"}),
("G","Das war vor dem *Urlaub.*",.5,"G",{}),
("E","Und was bin dann *ICH?*",.3,"E2",{"tgt":"H"}),
("P","",3.7,"EH",{"scan":["E"]}),
("H","Du bist eine *SAMMEL-* *NUSSFRUCHT!*",.35,"H",{"tgt":"E"}),
("K","Erika ist eine *NUSS?!*",.6,"K",{"tgt":"E"}),
("E","Ja! Das war mein großes *GEHEIMNIS!*",.3,"E2",{"cry":1}),
("E","Jeder Punkt auf mir ist eine kleine *Nuss.*",.6,"EH",{"scene":"nuesse"}),
("B","Ich mag Nüsse sehr *gern.*",.6,"C",{"tgt":"E","herz":1}),
("G","Da bist du nicht der *Einzige.*",.5,"G",{"tgt":"E"}),
("P","",3.0,"E2",{"auftritt":1}),
("Q","Hat hier jemand *NÜSSE* gesagt?",.5,"Q",{}),
("K","Zwei Zähne, zwei Bisse: *ER* war es!",.4,"K",{"tgt":"E"}),
("Z","",5.3,"Z",{})]
SAY={"Du bist eine SAMMEL- NUSSFRUCHT!":"Du bist eine Sammel Nussfrucht!","Zwei Zähne, zwei Bisse: ER war es!":"Zwei Zähne, zwei Bisse: Er war es!"}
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
            if any(q in txt for q in('ERDBEERE','KRUMM','NUSSFR','NUSS?!','GEHEIMNIS')):loud=[words[-1][1],t]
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
# Clubmusik, 120 Schläge pro Minute, Raster beginnt bei 0 (die Figuren tanzen im Bild im selben Takt)
club=np.zeros(N);BS=[45,45,41,43];AK=[[57,60,64],[57,60,64],[53,57,60],[55,59,62]]
ME=[76,None,72,76,None,79,None,76, 74,None,72,None,69,None,72,None, 77,None,72,77,None,81,None,77, 79,None,74,None,71,None,74,79]
for n in range(int(T/.5)+1):
    t=n*.5;b=(n//4)%4
    add(club,t,kick(),1.1);add(club,t+.25,hat(),.8);add(club,t+.125,hat(.03),.35);add(club,t+.375,hat(.03),.35)
    if n%2:add(club,t,klatsch(),.7)
    for k in(.125,.25,.375):add(club,t+k,saege(BS[b]-12+(12 if k==.375 else 0),.11,.12),.75)
    for m in AK[b]:add(club,t+.25,saege(m,.13,.3),.22)
    for k in(0,1):
        m=ME[(n*2+k)%32]
        if m:add(club,t+k*.25,pl(m,.3),.3)
dumpf=sosfilt(butter(3,260,fs=SR,output='sos'),club)*1.25   # vor der Tür: nur Wummern
off=np.ones(N);auf=np.zeros(N)
def zone(b,t0,t1,v):b[int(t0*SR):int(t1*SR)]=v
def E(i):return S[i]+out[i]['d']
for i in(3,9,12,19):zone(auf,S[i],E(i),1)
zone(auf,S[10],E(10),.75);zone(off,S[1]+.0,S[1]+.0,0)
zone(off,S[14]+1.9,S[17],0);zone(off,S[18],S[19],0);zone(off,S[20]+.4,T,0);zone(off,S[11],S[12],.35)
k=int(.05*SR);w=np.ones(k)/k;auf=np.convolve(auf,w,'same');off=np.convolve(off,w,'same')
mus+=(club*auf*.95+dumpf*(1-auf))*off
def scan(t,d):   # aufsteigendes Surren
    x=np.arange(int(d*SR))/SR;f=180+520*(x/d)**1.5;p=2*np.pi*np.cumsum(f)/SR;add(fx,t,(np.sin(p)+.4*np.sin(3*p))*(.6+.4*np.sign(np.sin(2*np.pi*22*x)))*np.minimum(1,x/.05)*np.minimum(1,(d-x)/.05),.13)
def ding(t):pling(t,.35,1319);pling(t+.1,.42,1976);boom(t,.35)
def alarm(t,n=3):
    x=np.arange(int(.2*SR))/SR
    for k in range(n):add(fx,t+k*.42,np.sign(np.sin(2*np.pi*620*x))*np.minimum(1,(.2-x)/.02),.1);add(fx,t+.2+k*.42,np.sign(np.sin(2*np.pi*440*x))*np.minimum(1,(.2-x)/.02),.1)
def kratz(t):   # Platte bleibt hängen
    n=int(.42*SR);x=np.arange(n)/SR;f=500+1500*np.abs(np.sin(2*np.pi*4.2*x))*np.exp(-x*2);y=np.sin(2*np.pi*np.cumsum(f)/SR)*.4+lfilter([.4],[1,-.6],rng.standard_normal(n))*.5;add(fx,t,y*np.sin(np.pi*np.minimum(1,x/.42))**.5,.4)
def knack(t,g=1):   # Nuss knacken
    for k,(o,h) in enumerate(((0,1),(.018,.7),(.05,.5))):
        n=int(.045*SR);x=np.arange(n)/SR;add(fx,t+o,(rng.standard_normal(n)*.5+np.sin(2*np.pi*(1300-k*250)*x))*np.exp(-x*110),.8*h*g)
# 1) Haken
boom(0,.8);pauke(0,38,.6);boom(W(0,4),.5);sting(S[1]+.02,[57,60,64,68],.7,.1)
a=S[2]+out[2]['words'][-1][1]-S[2]+.75;pauke(a,43,.5);pauke(a+.12,38,.6)
# 2) Titel: Neon flackert an
a=S[3];boom(a,.9)
for k in range(9):pling(a+.25+k*.09,.14,1200+k*130);add(fx,a+.25+k*.09,buzz(120,.07),.5)
sting(a+1.25,[57,60,64,69,72],1.2,.16);boom(a+1.25,.9)
# 3) Schlange, erster Scan
wusch(S[4]+.3,.9,1.6)
a=S[6];scan(a+.25,1.3);ding(a+1.7);jingle(a+1.75,.2)
sting(S[8]+.02,[56,59,62],.5,.1)
# 4) drei Scans hintereinander
for k in range(3):a=S[10]+k*1.25;scan(a+.05,.55);ding(a+.68)
clack(S[11]+.08,1);wusch(S[11],.3,2)
# 5) Erikas Scan: Zählwerk, dann Alarm
a=S[14];scan(a+.2,1.6)
for k in range(24):clack(a+.3+k*.066,.22)
kratz(a+1.88);alarm(a+2.15,3);boom(a+2.15,1)
sting(W(15,3),[45,51,57,60],1.6,.2);boom(W(15,3),.8);pauke(S[16]+out[16]['d']-.55,38,.7)
for k,m in enumerate([76,72,69,68]):add(mus,S[17]+.1+k*.42,pl(m,1.2),.4)
# 6) Nüsse winken: Spieluhr
for k,m in enumerate([84,88,91,88,86,89,93,89,84,88,91,96]):add(mus,S[18]+.1+k*.25,pl(m,.8),.3)
for k,m in enumerate([79,83,86,91]):add(fx,E(19)-.75+k*.12,pl(m,1.1),.22)
# 7) Der Schatten
drone(S[20]+.5,E(21)-.6,46,.2)
a=S[21];knack(a+.15);knack(a+.75,1.1);knack(a+1.3,1.2)
for k,m in enumerate([45,46,45,46,45,46,45,46]):add(fx,a+.1+k*.23,pl(m,.3),.4)
wusch(a+1.9,.35,3);sting(a+2.1,[45,51,54,57,60,63],1.5,.25);boom(a+2.1,1.1)
knack(E(22)-.4,1);sting(S[23]+.02,[56,62],.4,.09);boom(W(23,4),.7)
# 8) Schluss: schleichendes Zupfen
a=S[24];boom(a+.1,.9)
for k in range(16):add(mus,a+.2+k*.3,pl([45,52,51,52,45,53,52,48][k%8],.5),.75);add(mus,a+.35+k*.3,pl([69,None,68,None,69,72,None,68][k%8] or 57,.25),.3)
for o in(1.2,2.75,3.3):knack(a+o,1)
knack(T-.55,1.3);boom(T-.5,1)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
