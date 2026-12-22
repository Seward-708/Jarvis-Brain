import json,re,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
R=24000; L=json.load(open('lines.json')); k=Kokoro('../models/kokoro-v1.0.onnx','../models/voices-v1.0.bin')
rng=np.random.default_rng(4); out=[]; tl=[]; t=0.
for id,say in L:
    a,_=k.create(say.replace('András','Ahndrahsh').replace('2026','twenty twenty-six').replace('TEDx','Ted ex'),voice='am_fenrir',speed=1.14,lang='en-us')
    nz=np.where(abs(a)>.01)[0]; a=a[max(0,nz[0]-400):nz[-1]+900]; gap=.13 if id not in('poll','eyes','trash','end') else .4
    if id=='end': gap=1.5
    d=len(a)/R; W=say.split(); w=[(14 if x.startswith('2026') else len(re.sub(r'\W','',x)))+2+(4 if x[-1] in '.!?,' else 0) for x in W]; c=np.cumsum([0]+w)/sum(w)*d
    tl.append(dict(id=id,t0=t,d=d+gap,words=[[x,round(c[i],3),round(c[i+1],3)] for i,x in enumerate(W)]))
    out+=[a,np.zeros(int(gap*R))]; t+=len(a)/R+int(gap*R)/R
v=np.concatenate(out); N=len(v); T=np.arange(N)/R
def env(n,a,dc): x=np.arange(n)/R; return np.minimum(1,x/a)*np.exp(-x/dc)
fx=np.zeros(N+R*2)
def put(s,at,g): i=int(at*R); 
def add(s,at,g):
    i=max(0,int(at*R)); s=s[:len(fx)-i]; fx[i:i+len(s)]+=s*g
def sweep(f0,f1,d): x=np.linspace(0,1,int(d*R)); return np.sin(2*np.pi*np.cumsum(f0*(f1/f0)**x)/R)
def noise(d): return rng.normal(0,1,int(d*R))
def lp(x,a): 
    n=int(a); return np.convolve(x,np.ones(n)/n,'same')
def whoosh(): n=noise(.32); n=n-lp(n,30); return lp(n,3)*np.sin(np.linspace(0,np.pi,len(n)))**2
def pop(f=420): return sweep(f,f*2.4,.09)*env(int(.09*R),.003,.035)
def shutter(): a=noise(.03)*env(int(.03*R),.001,.008); return np.concatenate([a,np.zeros(int(.05*R)),a*.8])
def boing(): d=.45; x=np.arange(int(d*R))/R; return np.sin(2*np.pi*(180*x+14*np.sin(2*np.pi*9*x)*np.exp(-x*5)))*np.exp(-x*7)
def ding(): x=np.arange(int(.9*R))/R; return (np.sin(2*np.pi*1318*x)+.5*np.sin(2*np.pi*2637*x))*np.exp(-x*5)
def thud(): return sweep(150,45,.25)*env(int(.25*R),.002,.09)
S={x['id']:x for x in tl}
for x in tl[1:]: add(whoosh(),x['t0']-.14,.22)
at=lambda id,f:S[id]['t0']+S[id]['d']*f
for i in range(7): add(pop(300+60*i),at('lost',.35)+i*.13,.22)
for i in range(6): add(pop(500),at('vote',.15)+i*.2,.12)
add(boing(),at('poll',.55),.35)
add(shutter(),at('beach',.55),.35); add(shutter(),at('photog',.3),.35)
for i in range(6): add(shutter(),S['smiles']['t0']+.1+i*(S['smiles']['d']/6),.4)
add(boing(),at('eyes',.5),.3)
for i in range(14): add(noise(.012)*env(int(.012*R),.001,.004),at('search',.1)+i*.1,.12)
for i in range(8): add(pop(360+50*i),at('memes',.25)+i*.12,.25)
add(thud(),at('trash',.4),.7); add(boing(),at('trash',.6),.35)
add(thud(),at('owned',.55),.5); add(ding(),at('owned',.6),.12)
for i in range(3): add(ding(),S['wins']['t0']+i*S['wins']['d']/3+.1,.1)
for i in range(9): add(noise(.05)*.6,at('bill',.1)+i*.13,.08)
add(ding(),at('end',.45),.18); add(shutter(),at('end',.62),.4)
# original music: bouncy bass + plucks, 116 bpm
mus=np.zeros(N+R*2); b=60/116; ch=[(110,[220,262,330]),(87.3,[220,262,349]),(130.8,[196,262,330]),(98,[196,247,294])]
def tone(f,d,dc,h=.3): x=np.arange(int(d*R))/R; return (np.sin(2*np.pi*f*x)+h*np.sin(4*np.pi*f*x)+h*.4*np.sin(6*np.pi*f*x))*np.minimum(1,x/.004)*np.exp(-x/dc)
def madd(s,at,g):
    i=int(at*R); s=s[:max(0,len(mus)-i)]; mus[i:i+len(s)]+=s*g
for q in range(int(t/b)+1):
    r,c=ch[(q//4)%4]; madd(tone(r,b*.9,.18),q*b,.5); madd(tone(r*(1.5 if q%2 else 1),b*.4,.1),(q+.5)*b,.3)
    for f in c: madd(tone(f,.25,.07,.15),(q+.5)*b,.16)
    if q%2: n=noise(.09); madd((n-lp(n,8))*env(len(n),.001,.03),q*b,.13)
    else: madd(sweep(130,48,.16)*env(int(.16*R),.002,.07),q*b,.6)
    if q%4 in(1,3): madd(tone(c[(q//2)%3]*2,.3,.12,.2),(q+.25)*b,.14)
mus=mus[:N]; fx=fx[:N]; e=np.clip(lp(abs(v),R//8)*9,0,1); mus*=np.where(True,.30-.16*e,0); mus*=np.clip((t-T)/.8,0,1)
mix=v*.95+fx+mus; mix/=max(1,abs(mix).max()/.97); sf.write('mix.wav',mix,R); json.dump(dict(dur=t,shots=tl),open('timeline.json','w'),ensure_ascii=False); print(round(t,1),[(x['id'],round(x['d'],2)) for x in tl])
