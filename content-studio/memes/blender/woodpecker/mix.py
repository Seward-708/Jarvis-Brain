import json,subprocess,sys,wave,numpy as np
from plan import *
SR=48000; KIT=sys.argv[1]; T=TOTAL/FPS; at={p['name']:p['at'] for p in PLAN}
P=dict(dur=T,key=0,cartoon=False,honk=[],seed=70,lines=[dict(wav=f'{H}/voice/{p["line"]:02d}.wav',at=p['at']+p['lead'],cuts=[]) for p in PLAN],cues=[],moods=[[0,'bright'],[at['s4'],'tense'],[at['s7'],'bright']],hush=[])
json.dump(P,open('snd.json','w')); r=subprocess.run([sys.argv[2],KIT+'/sound.py','snd.json','base.wav'],capture_output=True,text=True); assert r.returncode==0,r.stderr[-900:]
import soundfile as sf
b,_=sf.read('base.wav'); b=b if b.ndim==2 else np.c_[b,b]; n=len(b); x=np.zeros((n,2)); R=np.random.default_rng(5)
def add(a,s,g=1,pan=0):
    i=int(a*SR); 
    if i<0: s=s[-i:]; i=0
    m=min(len(s),n-i)
    if m>0: x[i:i+m,0]+=s[:m]*g*(1-max(0,pan)); x[i:i+m,1]+=s[:m]*g*(1+min(0,pan))
def flt(s,lo=0,hi=20000): f=np.fft.rfft(s); q=np.fft.rfftfreq(len(s),1/SR); w=1/(1+(q/hi)**4); w=w*(q/lo)**4/(1+(q/lo)**4) if lo else w; return np.fft.irfft(f*w,len(s))
u=lambda d: np.arange(int(d*SR))/SR; N=lambda d: R.normal(size=int(d*SR))
def peck(a,g=.5,pan=0,hi=1.):
    t=u(.4); k=1+R.normal()*.05; s=sum(q*np.sin(2*np.pi*f*k*t+p)*np.exp(-t*d) for f,q,d,p in((185,1,30,0),(410,.7,45,1),(930*hi,.45,70,2),(2100*hi,.2,120,0)))+flt(N(.4),0,3800)*np.exp(-t*60)*1.4; add(a,s,g*.5,pan)
    c=N(.4)*np.exp(-t*9)*(R.random(len(t))>.985)*4; add(a+.03,flt(c,300,5200),g*.8,pan)
def pop(a,g=.3,f=600): t=u(.12); add(a,np.sin(2*np.pi*(f*t+2600*t*t))*np.exp(-t*38),g)
def whoosh(a,d=.35,g=.2,hi=1800): w=u(d)/d; add(a-d*.6,flt(N(d),150,hi)*np.sin(np.pi*w)**2,g)
def boom(a,g=.6): t=u(.6); add(a,np.sin(2*np.pi*(75*t-30*t*t))*np.exp(-t*7),g)
def tick(a,g=.1): t=u(.05); add(a,np.sin(2*np.pi*1900*t)*np.exp(-t*160),g)
def chirp(a,g=.05): 
    for k in range(3): t=u(.10); add(a+.13*k,np.sin(2*np.pi*(3100*t+5000*t*t))*np.sin(np.pi*t/.1)**2,g)
s1=at['s1']; [peck(s1+a,g) for a,g in((.0,.8),(.20,.8),(.40,.9),(2.30,1.5))]; boom(s1+2.30,.6); whoosh(s1+2.2,.3,.25)
s2=at['s2']; whoosh(s2,.4,.12); chirp(s2+2.2); chirp(s2+3.5,.04); [add(s2+2.0+.12*k,flt(N(.09),400,2500)*np.hanning(int(.09*SR)),.05) for k in range(22)]
s3=at['s3']; tp=say(2,'soft'); peck(s3+tp,.45,hi=.6); peck(s3+tp+.35,.4,hi=.6); chirp(s3+say(2,'perfect'),.07); chirp(s3+say(2,'nest')+.35,.06); whoosh(s3+say(2,'perfect')-.12,.25,.12)
s4=at['s4']; D4=PLAN[3]['frames']/FPS
for i in range(3):
    for a in np.arange(.10+.05*i,D4-.2,.27+.02*i): peck(s4+a,.24,(-.4,.4,0)[i])
for k in range(40): tick(s4+.2+(D4-1.0)*(k/40)**.75,.05)
boom(s4+D4-.72,.6)
s5=at['s5']; tw=say(4,'it')+.08; add(s5+.38,flt(N(.18),80,900)*np.exp(-u(.18)*22),.6); [add(s5+.55+.28*k,flt(N(.24),500,3000)*np.hanning(int(.24*SR)),.10) for k in range(3)]; t=u(.6); add(s5+tw,np.sin(2*np.pi*(900*t-620*t*t))*np.hanning(len(t)),.09); add(s5+tw+.55,flt(N(.3),60,600)*np.exp(-u(.3)*16),.8)
s6=at['s6']; d=4.4; t=u(d); add(s6,flt(N(d),30,170)*np.minimum(1,np.minimum(t/.4,(d-t)/.4))*(1+.4*np.sin(2*np.pi*3.4*t)),.5); [add(s6+.3+.45*k,flt(N(.12),300,1800)*np.exp(-u(.12)*40),.12) for k in range(6)]; pop(s6+say(5,'because')+.1,.14,420)
s7=at['s7']; te=say(6,'balloons')-.12; [peck(s7+a,.45) for a in(.35,.6,.85,1.5,1.75)]; t=u(.42); add(s7+te-.35,np.sin(2*np.pi*(260*t+700*t*t))*np.hanning(len(t)),.16); boom(s7+te+.05,.7); whoosh(s7+te,.35,.3)
t=u(1.0); add(s7+te+.35,flt(np.sign(np.sin(2*np.pi*np.cumsum(520+70*np.sin(2*np.pi*2.3*t))/SR)),500,2600)*np.hanning(len(t)),.018)
s8=at['s8']; whoosh(s8,.3,.12); [tick(s8+a,.09) for a in(1.02,1.58)]; t=u(.5); [add(s8+a,np.sin(2*np.pi*(330-40*t)*t)*np.hanning(len(t)),.13) for a in(1.15,)]
s9=at['s9']; [add(s9+a,flt(N(.05),900,5000)*np.exp(-u(.05)*90),.25) for a in(0,.07)]; [peck(s9+a,.35) for a in(.35,.62)]; tn=say(8,'night')
for k in range(7): t=u(.05); [add(s9+tn+.02+.085*k+.016*j,np.sin(2*np.pi*4300*t)*np.hanning(len(t)),.018) for j in range(3)]
s10=at['s10']; d=4.2; t=u(d); en=np.minimum(1,np.maximum(0,(t-.1)/.5))*np.minimum(1,(d-t)/.5); add(s10,(flt(N(d),28,260)*1.5+flt(N(d),200,1500)*.35*(R.random(len(t))>.4))*en,.55); boom(s10+.2,.8)
s11=at['s11']; j=say(10,'just'); whoosh(s11+.05,.4,.12,900); whoosh(s11+j-.1,.25,.2); whoosh(T-.08,.24,.22); chirp(s11+j+.05,.04)
sm=np.zeros(n)                                             # the voice stays in front of the sounds
for p in PLAN: a=int((p['at']+p['lead'])*SR); sm[a:a+int(V[p['line']]['dur']*SR)]=1
k=int(.06*SR); sm=np.convolve(sm,np.ones(k)/k,'same'); y=b+x*.62*(1-.45*sm)[:,None]; y=np.tanh(y*1.05); sf.write('mix.wav',y/np.abs(y).max()*.9,SR)
