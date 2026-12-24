import numpy as np,soundfile as sf
R=48000; o=np.zeros(int(6.2*R)); rng=np.random.default_rng(4)
def add(x,t,g=1.): i=int(t*R); n=min(len(x),len(o)-i); o[i:i+n]+=x[:n]*g
def bp(x,a,b):
    n=len(x); f=np.fft.rfftfreq(2*n,1/R)+1e-6; return np.fft.irfft(np.fft.rfft(x,2*n)/np.sqrt((1+(a/f)**4)*(1+(f/b)**4)),2*n)[:n]
def voice(f): y,sr=sf.read(f); return np.interp(np.arange(int(len(y)*R/sr))*sr/R,np.arange(len(y)),y)
def honk(d,f0):
    t=np.arange(int(d*R))/R; f=f0*(1+.22*np.sin(np.pi*np.clip(t/d,0,1))-.12*t/d)*(1+.02*rng.standard_normal(1)[0]); p=np.cumsum(f)/R; x=2*(p%1)-1; x=x*(1+.35*np.sin(2*np.pi*62*t))
    y=1.*bp(x,700,1150)+.8*bp(x,1500,2300)+.25*bp(x,2800,3600)+.15*bp(x,300,600); y=np.tanh(y*4); return y*np.minimum(1,t/.012)*np.clip((d-t)/.06,0,1)
def noise(d,a,b,k): t=np.arange(int(d*R))/R; return bp(rng.standard_normal(len(t)),a,b)*np.exp(-t*k)
def tone(d,f1,f2,k): t=np.arange(int(d*R))/R; return np.sin(2*np.pi*np.cumsum(f1*(f2/f1)**(t/d))/R)*np.exp(-t*k)
add(voice('brag.wav'),.25,1.0); add(voice('goose.wav'),3.42,1.25)
add(honk(.17,390),3.14,.5); add(honk(.26,430),3.33,.42); add(honk(.15,330),5.62,.34)
for k in range(5): add(noise(.05,900,3000,70),2.0+k*.21*.55,.35)
add(tone(.28,280,900,5),3.18,.18)
u=0;k=0
while u<.72:
    add(tone(.09,(330,250,390,290)[k%4]*(1+u*.5),200,42),4.02+u,.42); add(noise(.02,900,4000,160),4.02+u,.25); u+=.082-.045*u; k+=1
for k in range(7): add(noise(.05,150,900,60),4.74+k*.07,1.0*(1-k*.12))
w=noise(.5,400,2600,6); add(w,4.72,.8)
for t,g in((5.47,1.),(5.54,.45),(5.60,.25)): add(tone(.12,520,470,38),t,.5*g); add(noise(.05,800,4000,80),t,.6*g)
b=bp(rng.standard_normal(len(o)),200,700)*.006; o+=b; o/=np.abs(o).max()/.89; sf.write('mix.wav',o,R)
