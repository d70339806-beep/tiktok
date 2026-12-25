import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(7)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("R","Bernd, hast du Erika *GEGESSEN?*",.25,"H",{"tgt":"B"}),
("B","Nur auf *Toast.*",.45,"B",{}),
("E","Wie *BITTE?!*",.3,"E",{"cry":1}),
("T","",2.7,"H",{}),
("R","Ich bin Richterin *Zitrone.* Und ich bin *sauer.*",.35,"R",{"klopf":1}),
("X","Ein Obst-Gericht? Ich nehme *zwei!*",.4,"D",{}),
("C","Er ist *SCHULDIG!*",.3,"C",{}),
("B","Wir haben noch gar nicht *angefangen.*",.35,"B",{}),
("G","Das sind meine *Enkel.*",.4,"C",{}),
("E","Beweis Nummer eins: die *Marmelade!*",.3,"H",{"tgt":"E"}),
("E","In dem Glas ist meine *TANTE GERDA!*",.35,"H",{"scene":"glas","cry":1}),
("B","Sie war sehr *süß.*",.55,"B",{}),
("R","Der Toaster ist ein *Lügendetektor.* Wer lügt, der *fliegt.*",.35,"T",{}),
("R","Hast du Erika *gebissen?*",.3,"R",{"tgt":"B"}),
("B","Nein. Das war ich *nicht.*",.2,"B",{}),
("P","",2.5,"M",{"test":1}),
("K","Frag ihn, ob er sie *mag!*",.35,"K",{}),
("B","Erika? Überhaupt *nicht.*",.35,"B",{}),
("P","",4.3,"M",{"flug":1}),
("E","Du … *magst* mich?",.55,"E",{"rot":1}),
("B","Der Toaster ist *kaputt.*",1.35,"B2",{"pop":1}),
("R","Wer hat sie dann *gebissen?*",.3,"R",{"tgt":"B"}),
("B","Fragt doch mal *Erika.*",.75,"B",{"tgt":"E"}),
("E","Ich? Ich weiß von gar *NICHTS!*",1.75,"H",{"pop":2,"sweat":1}),
("Z","",5.2,"H",{"sweat":1})]
SAY={"Du … magst mich?":"Du magst mich?","Ein Obst-Gericht? Ich nehme zwei!":"Ein Obstgericht? Ich nehme zwei!"}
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
            if 'BITTE' in txt or 'SCHULDIG' in txt or 'GERDA' in txt or 'NICHTS' in txt:loud=[words[-1][1],t]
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

def feder(t,g=.5,d=.75):   # Toaster-Feder: Boing
    x=np.arange(int(d*SR))/SR;f=130+190*np.exp(-x*3)+55*np.sin(2*np.pi*13*x)*np.exp(-x*4);p=2*np.pi*np.cumsum(f)/SR;add(fx,t,(np.sin(p)+.5*np.sin(2.01*p)+.25*np.sin(3.98*p))*np.exp(-x*5),g)
def toast(t,g=1):   # ausloesen: Klack, Glocke, Feder
    clack(t,1.3*g);pling(t+.02,.5*g,2100);feder(t+.02,.55*g)
def topf(t,g=.5):   # Kochloeffel auf Topf
    x=np.arange(int(.8*SR))/SR;add(fx,t,(np.sin(2*np.pi*420*x)+.8*np.sin(2*np.pi*1130*x)+.6*np.sin(2*np.pi*1890*x)+.3*np.sin(2*np.pi*2960*x))*np.exp(-x*9),g);add(fx,t,noise(.03,True),5)
def cemb(m,d=.3):   # Cembalo
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);y=sum(np.sin(2*np.pi*f*k*x)/k**.8*np.exp(-x*(5+k*1.6)) for k in range(1,11));return y*np.minimum(1,x/.002)*np.minimum(1,(d-x)/.03)*.42
# Barocke Gerichtsmusik in g-Moll, laufende Achtel und Schreitbass
BA=[43,50,46,43,48,43,50,50, 51,46,48,43,45,50,43,43]
LA=[[67,70,74,70],[69,72,74,66],[70,74,77,74],[67,70,74,79],[75,72,67,72],[70,67,74,70],[66,69,72,74],[69,66,62,66],[67,70,75,79],[77,74,70,74],[75,72,67,72],[74,70,67,70],[72,69,63,69],[66,69,74,72],[70,69,67,66],[67,74,67,55]]
def barock(t0,t1,q=.15,g=1,mel=True,off=0):
    n=0
    while t0+n*q*4<t1-.2:
        i=(n+off)%16;t=t0+n*q*4;add(mus,t,cemb(BA[i],q*3.6),.8*g);add(mus,t,pl(BA[i],.4),.5*g)
        for k,m in enumerate(LA[i]):
            if mel and t+k*q<t1-.12:add(mus,t+k*q,cemb(m,q*1.7),.36*g)
        n+=1
# 1) Haken: Schlag, tiefer Ton, dann Stille fuer die Pointe
topf(.0,.5);boom(0,.7);drone(0,S[1],49,.13)
boom(W(1,2)+.35,.6);sting(S[2],[55,58,61,66],1.1,.17)
# 2) Titel: jeder Buchstabe ein Stempel
a=S[3];wusch(a,.35,3)
for k in range(9):pauke(a+.4+k*.085,43-(k%2)*5,.42)
topf(a+1.3,.45);sting(a+1.3,[43,50,55,58,62],1.4,.2);boom(a+1.3,.8)
# 3) Prozess
topf(S[4]+.02,.5);topf(S[4]+.2,.5);barock(S[4]+.35,S[6],.15,.9)
sting(S[6]+.1,[55,59,62],.5,.12);pauke(S[6]+.2,38,.6);barock(S[8],S[10],.15,.8,True,8)
# 4) Tante Gerda: Orgel und ein einsames Gloeckchen
a=S[10]
for m in(43,50,55,58,62):
    x=np.arange(int(2.9*SR))/SR;f=440*2**((m-69)/12);add(mus,a,(np.sin(2*np.pi*f*x)+.5*np.sin(4*np.pi*f*x)+.25*np.sin(8*np.pi*f*x))*np.minimum(1,x/.08)*np.minimum(1,(2.9-x)/.5)*(1+.1*np.sin(2*np.pi*6*x)),.13)
for k,m in enumerate([86,82,79]):add(mus,a+.2+k*.6,pl(m,1.2),.25)
# 5) Luegendetektor: Schreitbass, dann nur Ticken
barock(S[12],S[14],.15,.75,False);clack(S[12]+.1,1)
def ticken(a,b,q=.3):
    t=a;k=0
    while t<b:add(fx,t,noise(.02,True),4 if k%2 else 6);pling(t,.05,1900 if k%2 else 1500);t+=q;k+=1
ticken(S[14],S[15]+1.55);drone(S[15],S[15]+1.6,52,.2)
a=S[15]+1.65;pling(a,.35,1568);pling(a+.13,.4,2093)
barock(S[16],S[17]+.5,.15,.8,True,4)
# 6) Flug: Zeiger, Feder, Aufstieg, Schweben mit Spieluhr, Herz platzt, Sturz
a=S[18];ticken(a,a+.7,.12);toast(a+.75);wusch(a+.8,.7,3.5)
for k in range(12):add(mus,a+.8+k*.06,pl(55+k*3,.35),.26)
for k,m in enumerate([86,91,95,98,95,91]):add(mus,a+1.6+k*.2,pl(m,1),.27)
pling(a+2.95,.3,3100);clack(a+2.95,1)
x=np.arange(int(.62*SR))/SR;add(fx,a+3.05,np.sin(2*np.pi*(1500*x-850*x*x))*np.minimum(1,x/.05)*np.minimum(1,(.62-x)/.03),.13)
boom(a+3.68,1);topf(a+3.68,.3);feder(a+3.7,.3,.5)
for k,m in enumerate([79,83,86,91]):add(mus,S[19]+.05+k*.14,pl(m,1.2),.28)
toast(S[20]+out[20]['popt'],.9)
# 7) Schlinge zieht sich zu
drone(S[21],S[23]+.4,41,.2);ticken(S[21],S[23]+out[23]['popt']-.45,.45)
sting(W(22,3)+.05,[43,49,55],1.3,.14)
a=S[23]+out[23]['popt'];toast(a,1.1);wusch(a+.05,.6,3);sting(a+.5,[43,49,55,58,61,64],1.5,.24);boom(a+.5,1)
barock(S[24]+.05,S[24]+4.6,.15,1);a=S[24]+2.3;boom(a,.7);feder(a+.03,.25,.5);topf(T-.6,.5);topf(T-.42,.5)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
duck[int(S[1]*SR):int((S[1]+1.2)*SR)]=1.0  # Pointe frei halten
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
