import numpy as np,json,re,sys
sys.path.insert(0,'../../werkzeug')
from scipy.signal import lfilter,butter,sosfilt
from scipy.io import wavfile
from sprich import line,scream
SR=44100;rng=np.random.default_rng(4)
# who,text,Pause danach (bzw. feste Dauer ohne Text),cam,flags   *Wort* = gelb hervorgehoben, AAAAH = Schrei
L=[("G","Ich hab alles … *gesehen.*",.35,"U",{"dark":1,"eyes":1}),
("B","Mach erst mal das *Licht* an.",.5,"W",{"dark":1,"eyes":1}),
("P","",1.9,"G",{"teeth":1,"reveal":1}),
("E","Das ist eine … *ROSINE?!*",.6,"E",{"teeth":1}),
("T","",2.8,"W",{"teeth":1}),
("G","Früher war ich mal *Traube.*",.4,"G",{"teeth":1}),
("K","Und deine gelben *Augen?*",.4,"K",{"teeth":1,"sweat":1}),
("G","Das ist eine *Lichterkette.*",.45,"G",{"teeth":1,"blink":1}),
("B","Und warum machst du das *Licht* aus?",.4,"B",{"teeth":1}),
("G","Strom ist *teuer.*",.6,"G",{"teeth":1}),
("E","Und wer hat mich *angebissen?*",.4,"E",{"teeth":1}),
("G","Jemand … mit *Zähnen.*",.45,"G",{"teeth":1}),
("B","Super. Fall *gelöst.*",.8,"B",{"teeth":1}),
("E","*KEVIN!* Gib die Zähne her!",.45,"W",{"teeth":1,"sweat":1}),
("K","Die gehören *Oma!* Aus dem Glas im *Bad!*",.6,"K",{"teeth":1,"sweat":1}),
("P","",3.3,"W",{"scene":"tisch"}),
("B","Omas Gebiss hat *keine* Lücke.",.45,"W",{"scene":"tafel"}),
("E","Dann war es jemand mit *ZAHNLÜCKE!*",.6,"W",{"scene":"tafel","luecke":1}),
("K","Sag ich doch! Ich bin *unschuldig!*",.6,"K",{}),
("G","Er kommt aus dem *Kühlschrank.*",.5,"G",{}),
("B","Da ist seit Montag niemand *reingegangen.*",.5,"B",{}),
("G","Rein nicht. Aber … *raus.*",.5,"W",{"dim":1}),
("P","",2.7,"W",{"scene":"kuehl"}),
("X","Gibt es noch *Nachtisch?*",.8,"W",{"scene":"kuehl","open":1}),
("Z","",5.2,"W",{"scene":"kuehl","open":1})]
SAY={"Ich hab alles … gesehen.":"Ich hab alles gesehen.","Das ist eine … ROSINE?!":"Das ist eine Rosine?!","Jemand … mit Zähnen.":"Jemand mit Zähnen.","Rein nicht. Aber … raus.":"Rein nicht. Aber raus."}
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
            if 'KEVIN!' in txt:loud=[0,.9]
            if 'ROSINE' in txt:loud=[words[-1][1],t]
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
licht=S[2];kalt=S[21]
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
# 1) dunkel, dann Lichtschalter und ein enttaeuschtes "wa waaa"
boom(0,.8);drone(0,licht,49,.2)
add(fx,licht,noise(.02,True),5)
for k,(f,l) in enumerate([(233,.32),(220,.32),(208,.32),(196,.8)]):add(fx,licht+.35+k*.3,buzz(f,l),.75)
# 2) eigener Detektiv-Swing: gehender Bass, Besen, Schellen (h-Moll)
beat=.4;walk=[47,50,54,56,57,56,54,50,40,43,47,49,50,49,47,42,43,47,50,52,54,52,50,47,42,46,49,52,54,52,49,46]
mel=[(0,66),(1.67,69),(2,71),(4,74),(5.67,73),(6,69),(8,67),(9.67,71),(11,76),(13,74),(14.67,71),(16,66),(18,67),(19.67,71),(20,74),(22,78),(24,76),(25.67,73),(27,70),(29,66)]
t0=S[4]+.1;i=0;ruhe=[(S[12]+1.0,S[13]),(S[15],S[16])]
frei=lambda t:not any(a<=t<b for a,b in ruhe)
while t0+i*beat<kalt-.3:
    t=t0+i*beat
    if frei(t):
        add(mus,t,pl(walk[i%32],.55,.35),.62)
        if i%2:add(mus,t,noise(.09,True),.75);jingle(t)
        add(mus,t+beat*.67,noise(.03,True),.4)
    i+=1
for r in range(5):
    for b,m in mel:
        t=t0+(r*32+b)*beat
        if t<kalt-.4 and frei(t):add(mus,t,pl(m,.4,.2),.2)
boom(S[4]);sting(S[4],[47,59,62,66],1.4,.2);sting(S[4]+.8,[46,58,61,66],1.8,.18)
for k in range(3):add(mus,S[7]+.2+k*.12,pl(83+k*4,.5),.18)      # Lichterkette glitzert
boom(S[13]+.2,.6);boom(S[12]+1.5,.35)
# 3) Gebiss huepft, beisst in den Lebkuchen
a=S[15]
for k in range(5):clack(a+.12+k*.3);clack(a+.2+k*.3,.6)
for k in range(3):
    add(fx,a+1.75+k*.33,noise(.13,True),5);clack(a+1.75+k*.33,1.1);boom(a+1.75+k*.33,.3)
for k,m in enumerate([71,78,83]):add(mus,a+2.8+k*.09,pl(m,.7),.3)
sting(S[17]-.05,[47,53,59],1.2,.13)
ws=[w for w in out[18]['words']];pfiff(ws[0][1]-.1);pfiff(ws[2][1]+.35,.08);pfiff(out[18]['t']+out[18]['d']-.5)
# 4) Kuehlschrank: Brummen, Knarren, Licht
k0=S[22];drone(kalt,T,46,.2);boom(kalt,.6)
x=np.arange(int(1.9*SR))/SR;fr=55+70*x/1.9+14*np.sin(2*np.pi*2.3*x);y=2*(np.cumsum(fr)/SR%1)-1;y=np.diff(y,prepend=0)+.15*y;y=lfilter([.5],[1,-.5],y);y*=np.minimum(1,x/.1)*np.minimum(1,(1.9-x)/.2);add(fx,k0+.6,y,.55)
for k,m in enumerate([71,74,77,80]):add(mus,k0+.7+k*.4,pl(m,1.4),.3)
sting(k0+2.35,[35,47,53],1.6,.2);boom(k0+2.35)
for k,m in enumerate([83,82,83,77,74]):add(mus,S[24]+.2+k*.3,pl(m,1.3),.3)   # schiefe Spieluhr
boom(S[24]+2.1,.8);sting(S[24]+2.1,[35,47,50,53,59],2.8,.2)
# Musik und Effekte leiser, solange gesprochen wird
k=int(.12*SR);on=(np.convolve(np.abs(voice),np.ones(k)/k,'same')>.008).astype(float);k=int(.18*SR);duck=np.convolve(on,np.hanning(k)/np.hanning(k).sum(),'same')
duck[int(S[23]*SR):int(S[24]*SR)]=1.4  # Pointe frei halten
duck[:int(S[1]*SR)]=1.3
gg=np.ones(N)  # unter Günthers tiefer Stimme Bass fast weg
for o in out:
    if o['who']=='G':gg[int(o['t']*SR):int((o['t']+o['d']-.4)*SR)]=.35
k=int(.15*SR);gg=np.convolve(gg,np.ones(k)/k,'same');mus*=gg;fx*=gg
m=voice*1.0+mus*.42*(1-.68*duck)+fx*.8*(1-.5*duck);m=np.tanh(m*1.1);m*=.85/np.abs(m).max()
wavfile.write('a.wav',SR,(np.stack([m,m],1)*32767).astype(np.int16));print(T)
