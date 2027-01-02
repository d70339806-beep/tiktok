"""Echte deutsche Stimmen (Supertonic 3, OpenRAIL-M, kommerziell erlaubt, KI-Hinweis Pflicht).
line(figur,text) -> (audio 44.1 kHz, [Startzeit je Wort]); scream(figur,sekunden) -> Schrei in der Stimmfarbe der Figur."""
import os,re,difflib,hashlib,numpy as np,sherpa_onnx as s,pyworld as pw,pickle
from scipy.signal import fftconvolve,butter,sosfilt
H=os.path.dirname(os.path.abspath(__file__));M=H+'/modelle/stimme/';A=H+'/modelle/asr/';SR=44100
# Sprecher-Nr, Tonhoehen-/Klangfaktor, Sprechtempo am Ende, Zittern
VO={"E":(3,1.13,.86,0),"B":(6,.94,.78,0),"K":(8,1.5,.92,.022),"U":(9,.76,.52,0),"G":(9,.76,.6,0),"X":(1,1.22,.74,.008),"R":(0,1.1,.84,0),"C":(4,1.42,.8,.01),"H":(7,.86,.8,0),"Q":(5,1.3,.8,.006),"N":(2,.84,.76,0),"W":(4,.88,.76,.008),"M":(0,.82,.8,.004)}  # G = Günther Rosine (dieselbe Stimme wie U, nur zügiger), X = Dietmar, R = Richterin Zitrone, H = Holger Heidelbeere (Türsteher), Q = Eichhörnchen, N = Papa Frita, Kartoffel (ab 006), M = Mama Frita (ab 012, Sprecher der Richterin, aber tief), W = Waldemar Steinpilz (ab 008, Sprecher der Trauben, aber tief), C = Trauben (Jury, in audio.py dreifach geschichtet)
DEHN={"U":2.1,"G":1.2}  # gedehnt sprechen
HOCH={"K":1.35,"C":1.3}  # zusaetzlich nur die Tonhoehe
_t=_r=None
def T():
    global _t
    if _t is None:_t=s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(supertonic=s.OfflineTtsSupertonicModelConfig(*[M+x for x in('duration_predictor.int8.onnx','text_encoder.int8.onnx','vector_estimator.int8.onnx','vocoder.int8.onnx','tts.json','unicode_indexer.bin','voice.bin')]),num_threads=2)))
    return _t
def R():
    global _r
    if _r is None:_r=s.OfflineRecognizer.from_transducer(*[A+x for x in('encoder.int8.onnx','decoder.int8.onnx','joiner.int8.onnx','tokens.txt')],model_type='nemo_transducer',num_threads=2)
    return _r
def raw(txt,sid,speed,steps):
    g=s.GenerationConfig();g.sid=sid;g.speed=speed;g.num_steps=steps;g.extra={'lang':'de'}
    return np.array(T().generate(txt,g).samples,dtype=float)
def trim(x):
    w=441;e=np.sqrt(np.convolve(x**2,np.ones(w)/w,'same'));i=np.where(e>e.max()*.03)[0]
    a,b=max(0,i[0]-600),min(len(x),i[-1]+2600);y=x[a:b].copy();y[:300]*=np.linspace(0,1,300);y[-2000:]*=np.linspace(1,0,2000);return y
def warp(x,f,vib):  # hoehere Lage durch Umspulen, Tempo gleicht der Generator aus
    n=int(len(x)/f);t=np.arange(n)/SR
    st=f*(1+vib*np.sin(2*np.pi*7.5*t)*(1+.5*np.sin(2*np.pi*1.3*t)));p=np.cumsum(st);return np.interp(p,np.arange(len(x)),x)
def hoch(x,q):
    p,t=pw.harvest(x,SR,f0_floor=60,f0_ceil=800);return pw.synthesize(p*q,pw.cheaptrick(x,p,t,SR),pw.d4c(x,p,t,SR),SR)
def dehn(x,q):
    p,t=pw.harvest(x,SR,f0_floor=40,f0_ceil=400);return pw.synthesize(p,pw.cheaptrick(x,p,t,SR),pw.d4c(x,p,t,SR),SR,5*q)
def f0(x):
    f,_=pw.harvest(x,SR,f0_floor=50,f0_ceil=800);v=f[f>0];return np.percentile(v,[10,50,90]) if len(v) else np.zeros(3)
N=lambda q:re.sub('[^a-zäöüß]','',q.lower())
def hear(x):
    q=R().create_stream();q.accept_waveform(SR,np.concatenate([np.zeros(SR//4),x,np.zeros(SR//2)]).astype(np.float32));R().decode_stream(q);r=q.result
    ch=[(c,a-.25) for t,a in zip(r.tokens,r.timestamps) for c in N(t)];return r.text,ch
def align(txt,ch,D):
    ws=txt.split();a=''.join(map(N,ws));b=''.join(c for c,_ in ch);at={}
    for m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(m.size):at[m.a+k]=ch[m.b+k][1]
    xs=sorted(at);o=[];p=0
    for w in ws:
        o.append(float(np.interp(p,[-1]+xs+[len(a)],[0]+[at[x] for x in xs]+[D])));p+=len(N(w))
    o=[max(0,q-.04) for q in o];o[0]=0;return list(np.maximum.accumulate(o))
def line(who,txt,takes=4):
    key=hashlib.md5(repr((who,txt,VO[who],HOCH.get(who),takes)).encode()).hexdigest()[:12];C=os.path.join(os.getcwd(),'cache');os.makedirs(C,exist_ok=True);fn=f'{C}/{key}.pkl'
    if os.path.exists(fn):return pickle.load(open(fn,'rb'))
    sid,f,sp,vib=VO[who];best=None
    for k in range(takes):
        x=trim(warp(raw(txt,sid,sp/f*(1+.03*(k%3-1)),16+2*k),f,vib));x=hoch(x,HOCH[who]) if who in HOCH else x;x=dehn(x,DEHN[who]) if who in DEHN else x;t,ch=hear(x);ok=difflib.SequenceMatcher(None,N(txt),''.join(c for c,_ in ch)).ratio()
        p=f0(x);live=np.log2(max(p[2],1)/max(p[0],1))
        sc=ok*4+(.35*min(live,1.5) if who in'EK' else 0)   # verstaendlich zuerst, dann lebendig
        if best is None or sc>best[0]:best=(sc,x,align(txt,ch,len(x)/SR),t,ok,p)
    _,x,w,t,ok,p=best;print(f'{who} {len(x)/SR:4.2f}s ok={ok:.2f} f0={p.round()} | {txt} -> {t}',flush=True)
    if who in 'UG':  # Hall
        h=np.random.default_rng(1).standard_normal(int(1.3*SR))*np.exp(-np.arange(int(1.3*SR))/SR*4.5);h=sosfilt(butter(2,2500,fs=SR,output='sos'),h);h/=np.sqrt((h**2).sum())
        x=np.concatenate([x,np.zeros(SR//2)]);x=x+(.35 if who=="U" else .12)*fftconvolve(x,h)[:len(x)]
    a=np.abs(x);r=np.sqrt(np.mean(x[a>a.max()*.05]**2));x=np.tanh(x/r*.17*1.3)/1.3
    pickle.dump((x,w),open(fn,'wb'));return x,w
def scream(who,d,top,seed=0):
    """Vokal A der Figur, gehalten und hochgezogen"""
    sid,f,_,_=VO[who];x=trim(warp(raw('Ja! Aaah! Naaa!',sid,.7,16),f,0));p,t=pw.harvest(x,SR,f0_floor=60,f0_ceil=800);sp=pw.cheaptrick(x,p,t,SR)
    fr=np.arange(sp.shape[1])*SR/2/(sp.shape[1]-1);e=(sp[:,(fr>700)&(fr<1500)].sum(1))*(p>0);i=np.argsort(e)[-12:]
    env=np.exp(np.log(sp[i]+1e-16).mean(0));n=int(d/.005);u=np.arange(n)*.005;g=np.random.default_rng(seed)
    j=np.convolve(g.standard_normal(n+20),np.ones(6)/6,'same')[:n]
    F=top*(.72+.28*np.minimum(1,u/.13))*(1-.16*np.clip((u-d*.7)/(d*.3),0,1))*(1+.018*np.sin(2*np.pi*6.3*u+seed))*(1+.012*j)
    env=env*(1+(fr/2500)**2)/(1+(fr/6500)**4)
    S=np.tile(env,(n,1));ap=np.tile(np.clip(.08+fr/9000,0,.75)**1.2,(n,1));y=pw.synthesize(F,S.copy(order='C'),ap.copy(order='C'),SR)
    y=y[:int(d*SR)];q=np.arange(len(y))/SR;y*=np.minimum(1,q/.03)*np.minimum(1,(d-q).clip(0)/.16);y/=np.sqrt(np.mean(y**2));return np.tanh(y*.22*1.5)/1.5
