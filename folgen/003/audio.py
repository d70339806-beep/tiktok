import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(7)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("X","Geht das Licht im Kühlschrank *wirklich* aus?",.35,"W",{"scene":"kuehl","open":1}),
("E","Da wohnt jemand im *KÜHLSCHRANK!*",.3,"W",{"lurk":1,"cry":1}),
("B","Frag ihn, ob noch *Käse* da ist.",.45,"B",{"lurk":1}),
("P","",2.3,"V",{"auf":1}),
("X","Ich bin *Dietmar.* Ein *DRACHE!*",.4,"D",{}),
("B","Du bist eine *Drachenfrucht.*",.5,"B",{}),
("T","",2.7,"V",{}),
("X","Ich kann *Feuer* speien!",.25,"D",{}),
("P","",2.7,"D",{"eis":1}),
("K","Praktisch. Für *Limo!*",.45,"K",{}),
("G","Wie lange wohnst du da *drin?*",.35,"G",{}),
("X","Seit *Ostern.* Hinter dem *Senf.*",.3,"W",{"scene":"senf"}),
("P","",2.9,"W",{"scene":"senf"}),
("E","Und warum sind deine Augen so *rot?*",.35,"E",{}),
("X","Das Licht … geht *nie* aus.",.6,"W",{"scene":"senf","wach":1}),
("K","Ich hab es immer *geahnt!*",.45,"K",{"sweat":1}),
("E","Hast du mich *GEBISSEN?!*",.35,"V",{"cry":1}),
("X","Ja. Ich dachte, du bist *Nachtisch.*",.35,"D",{}),
("E","Ich bin eine *HAUPTSPEISE!*",.4,"E",{}),
("X","Aber ich hab nur *einmal* gebissen.",.4,"D",{}),
("G","Eins. Zwei. *Drei.*",.6,"W",{"scene":"biss"}),
("X","Bernd … was hast du da am *Mund?*",.4,"V",{"tgt":"B"}),
("B","Das ist *Marmelade.*",.45,"J",{}),
("K","Welche *Sorte?*",.9,"K",{}),
("B","Nur … ein bisschen *Erdbeere.*",.7,"J",{"zoom":1}),
("Z","",5.4,"V",{"tgt":"B"})]
SAY={"Das Licht … geht nie aus.":"Das Licht geht nie aus.","Bernd … was hast du da am Mund?":"Bernd, was hast du da am Mund?","Nur … ein bisschen Erdbeere.":"Nur ein bisschen Erdbeere."}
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
            aud.append((t,a));it=iter(ws)
            assert len(ws)==len(shown),(s,ws)
            for k in tok:words.append([k[0],t+(next(it) if re.search(r'\w',k[0]) else (words[-1][1]-t+.15)),k[1]])
            t+=len(a)/SR
            if 'DRACHE!' in txt or 'KÜHLSCHRANK!' in txt or 'GEBISSEN' in txt or 'HAUPT' in txt:loud=[words[-1][1],t]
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
# 1) Kuehlschrank brummt, Lampe surrt
def W(i,k):return out[i]['words'][k][1]
def lampe(t,e,g=.05):
    x=np.arange(int((e-t)*SR))/SR;y=np.sign(np.sin(2*np.pi*100*x))*.5+np.sin(2*np.pi*3100*x)*.18;y=lfilter([.25],[1,-.75],y);add(fx,t,y*np.minimum(1,x/.05)*np.minimum(1,(x[-1]-x)/.05)*(.8+.2*np.sin(2*np.pi*7*x)),g)
def pling(t,g=.4,f=2300):
    x=np.arange(int(.5*SR))/SR;add(fx,t,(np.sin(2*np.pi*f*x)+.5*np.sin(2*np.pi*f*2.76*x)+.25*np.sin(2*np.pi*f*5.4*x))*np.exp(-x*13),g)
def wusch(t,d,g=2.5,auf=False):
    n=int(d*SR);x=np.arange(n)/n;y=lfilter([.2],[1,-.8],rng.standard_normal(n))*(x**2 if auf else np.exp(-x*4))*np.minimum(1,(1-x)/.05)*.12;add(fx,t,y,g)
def pauke(t,m=38,g=.8):
    x=np.arange(int(.9*SR))/SR;f=440*2**((m-69)/12);add(fx,t,np.sin(2*np.pi*(f*x+3*(1-np.exp(-x*20))))*np.exp(-x*5),g)
def tuba(m,d=.34):
    x=np.arange(int(d*SR))/SR;f=440*2**((m-69)/12);y=sum(np.sin(2*np.pi*f*k*x)/k**1.3 for k in range(1,7));return y*np.minimum(1,x/.02)*np.minimum(1,(d-x)/.08)*.4
boom(0,.5);drone(0,S[1],49,.16);lampe(0,S[1],.07)
for k,m in enumerate([86,85,86,81,77]):add(mus,.15+k*.33,pl(m,1.2),.24)
boom(S[1],.6)
# 2) Auftritt: Hopser, Landung, Licht
a=S[3];wusch(a+.2,.8,3,True);boom(a+1.02,1);pauke(a+1.02,33);lampe(a+1.02,a+1.3,.1);sting(a+1.3,[50,57,62,65],1.2,.22)
# 3) Drachen-Walzer in d-Moll: Tuba, Zupfer, Glockenspiel im Dreivierteltakt
beat=.3
AK=[(38,(57,62,65)),(45,(57,61,64)),(38,(57,62,65)),(41,(57,60,65)),(43,(58,62,67)),(38,(57,62,65)),(45,(55,61,64)),(38,(57,62,65))]
ME=[[74,None,77],[76,None,73],[74,77,81],[84,None,81],[82,79,None],[81,77,74],[73,76,79],[74,None,None]]
def walzer(t0,t1,beat,g=1,mel=True):
    n=0
    while t0+n*beat*3<t1-.25:
        b,ch=AK[n%8];t=t0+n*beat*3
        add(mus,t,tuba(b),.95*g)
        for q in(1,2):
            if t+q*beat<t1-.15:
                for c in ch:add(mus,t+q*beat,pl(c,.22,.3),.2*g)
                add(mus,t+q*beat,noise(.05,True),.5*g)
        if mel:
            for q,m in enumerate(ME[n%8]):
                if m and t+q*beat<t1-.15:add(mus,t+q*beat,pl(m+(12 if n//8%2 else 0),.5,.7),.24*g)
        n+=1
walzer(S[4]+.1,S[6],beat);walzer(S[9],S[11],beat);walzer(S[7],S[8],beat,1,False)
sting(S[6],[50,57,62,65,69],1.3,.2);pauke(S[6],38);pauke(S[6]+.45,38,.6);pauke(S[6]+.6,38,.6);sting(S[6]+.75,[46,58,62,65,70],1.8,.2);pauke(S[6]+.75,34)
# 4) Feuer? Einatmen, Eiswuerfel
a=S[8];wusch(a+.05,.88,4.5,True);wusch(a+.95,.35,2);pling(a+1.0,.18,3000)
for q,v in((1.32,.5),(1.62,.33),(1.8,.2)):pling(a+q,v)
for k,(f,l) in enumerate([(233,.22),(208,.45)]):add(fx,a+1.98+k*.24,buzz(f,l),.6)
# 5) Rueckblick: Spieluhr, vier Kalenderblaetter
for k,m in enumerate([74,78,81,86,81,78]):add(mus,S[11]+.1+k*.36,pl(m,1.1),.24)
for p,ns in enumerate([(79,83,86),(76,79,84),(81,85,88,93)]):
    a=S[12]+p*.9;wusch(a,.18,3)
    for k,m in enumerate(ns):add(mus,a+.1+k*.17,pl(m,1.1),.32)
walzer(S[13],S[14],beat,.8,False)
a=S[14];lampe(a,S[15],.12);boom(a,.7);drone(a,S[15],41,.2);sting(W(14,3),[41,47,53],1.6,.12)
sting(S[15],[53,59,62],.8,.14)
# 6) Verhoer: schneller Walzer, dann drei Schlaege
walzer(S[16],S[19]+.2,.24,.95)
for k in range(3):pauke(W(20,k)-.02,[41,38,34][k],1);sting(W(20,k)-.02,[[53,56],[56,59],[59,62,65]][k],1.0,.13)
# 7) nur noch die Uhr tickt
t=S[21];k=0
while t<S[24]:
    add(fx,t,noise(.02,True),4 if k%2 else 6);pling(t,.05,1900 if k%2 else 1500);t+=.45;k+=1
drone(S[22],S[24]-.3,49,.12)
e=S[25]-.62;boom(e,1);sting(e,[38,50,53,57,62],2.2,.22)
walzer(S[25]+.25,S[25]+5.0,beat,1.1);boom(T-.55,.8)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
duck[int((S[24]-.7)*SR):int(S[25]*SR)]=1.0  # Pointe frei halten
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
