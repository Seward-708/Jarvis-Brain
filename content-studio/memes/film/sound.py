"""Music, sounds and voice of a film. Everything is made by this code, so nothing is licensed and nothing can be claimed. Only the goose is a recording, free for everyone (CC0): cartoon/goose1.wav to goose3.wav, where from stands in cartoon/GOOSE.md; the owner's own honk.wav comes before them.
Run by film.py: sound.py PLAN.json OUT.wav   Plan: {"dur", "seed", "lines": [{"wav","at"}], "cues": [[time, kind, seconds]], "moods": [[time, "calm|tense|bright"]]}"""
import json, sys
import numpy as np, soundfile as sf

SR = 48000
P = json.load(open(sys.argv[1])); T = P["dur"]; n = int(T*SR); rng = np.random.default_rng(P.get("seed", 3))
KEY = P.get("key", 0)                                      # every channel has its own key
hz = lambda m: 440*2**((m+KEY-69)/12)


def low(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); return np.fft.irfft(X/np.sqrt(1+(f/fc)**6), len(x))


def band(x, a, b): return low(x, b)-low(x, a)


def track(): return np.zeros((2, n), np.float32)


def add(to, t, x, g=1.0, pan=0.0):
    i = max(0, int(t*SR)); x = x[:max(0, n-i)]
    to[0, i:i+len(x)] += x*g*(1-max(0, pan)); to[1, i:i+len(x)] += x*g*(1+min(0, pan))


# --- music: slow chords and soft plucks; the mood follows the chapter ---
CH = {"calm": [(38, [62, 65, 69, 76]), (34, [62, 65, 69, 74]), (41, [60, 65, 69, 72]), (36, [60, 64, 67, 74])],
      "tense": [(38, [62, 65, 69, 74]), (34, [61, 65, 70, 74]), (31, [58, 62, 67, 70]), (33, [61, 64, 67, 73])],
      "bright": [(41, [60, 65, 69, 76]), (36, [60, 64, 67, 74]), (38, [62, 65, 69, 74]), (34, [62, 65, 70, 77])]}
music, moods, k = track(), P.get("moods") or [[0, "calm"]], 0
for t0 in np.arange(0, T, 8.0) if not P.get("cartoon") else []:
    mood = [m for a, m in moods if a <= t0+4][-1] if any(a <= t0+4 for a, _ in moods) else moods[0][1]
    b, ns = CH[mood][k % 4]; k += 1
    d = 9.5; x = np.arange(int(d*SR))/SR; env = np.minimum(1, x/2.2)*np.minimum(1, (d-x)/1.6)
    for j, q in enumerate([b, b+12]+ns):
        a = sum(np.sin(2*np.pi*hz(q)*(1+dt)*x+rng.uniform(0, 6))/(1 if m == 0 else 2) for m, dt in enumerate((0, .0016, -.0013)))
        add(music, t0-.7, a*env*(.030 if j < 2 else .014), 1, (-.35, .35)[j % 2]*(j > 1))
    if mood != "tense" or k % 2:
        for s in range(16):
            if rng.random() < .5:
                x = np.arange(int(1.6*SR))/SR; add(music, t0+s*.5, np.sin(2*np.pi*hz(ns[rng.integers(4)]+12)*x)*np.exp(-x*4.2)*np.minimum(1, x/.006), .017, (-.5, .5)[s % 2])
if P.get("cartoon"):                                      # a small funny band: bass, plucked strings, a wooden block and now and then a sleepy clarinet
    B = 60/104; tune = {"calm": ([(43, [59, 62, 67]), (36, [60, 64, 67]), (38, [60, 62, 66]), (43, [59, 62, 67])], [67, 71, 74, 72, 71, 69, 67, 62]), "bright": ([(43, [59, 62, 67]), (40, [59, 64, 67]), (36, [60, 64, 67]), (38, [57, 62, 66])], [74, 71, 72, 74, 76, 74, 71, 67]),
                        "tense": ([(43, [58, 62, 67]), (39, [58, 63, 67]), (36, [60, 63, 67]), (38, [57, 62, 66])], [67, 70, 69, 67, 66, 67, 62, 62])}
    def pluck(t, m, g, d=.5, pan=0.0): x = np.arange(int(d*SR))/SR; f = hz(m); add(music, t, sum(np.sin(2*np.pi*f*h*x)*np.exp(-x*(7+4*h))/h**1.2 for h in range(1, 6))*np.minimum(1, x/.003), g, pan)
    for bar, t0 in enumerate(np.arange(.2, T-1, 4*B)):
        ch, mel = tune[[m for a, m in moods if a <= t0+.5][-1] if any(a <= t0+.5 for a, _ in moods) else moods[0][1]]; root, ns = ch[bar % 4]
        pluck(t0, root, .13, .7); pluck(t0+2*B, root-5 if root > 40 else root+7, .11, .7)
        for h in (1, 3): [pluck(t0+h*B, q, .035, .35, (-.3, 0, .3)[j]) for j, q in enumerate(ns)]
        for h in (1.5, 3.5): x = np.arange(int(.05*SR))/SR; add(music, t0+h*B, np.sin(2*np.pi*1150*x)*np.exp(-x*110), .03, .4)
        if bar % 8 in (2, 3, 6):
            for j in range(4):
                if rng.random() < .8: d = B*.8; x = np.arange(int(d*SR))/SR; f = hz(mel[(bar*4+j) % 8]); add(music, t0+j*B, sum(np.sin(2*np.pi*f*h*x+.25*np.sin(2*np.pi*5*x))/h for h in (1, 3, 5))*np.minimum(1, x/.03)*np.minimum(1, (d-x)/.08), .022, -.25)
# --- sounds on what one sees ---
fx = track()
def noise(d): return rng.standard_normal(int(d*SR))
def whoosh(t, d=.5, g=.07, a=300, b=2400): x = np.linspace(0, 1, int(d*SR)); add(fx, t, band(noise(d), a, b)*np.sin(np.pi*x**.8)**2, g, rng.uniform(-.3, .3))
def ping(t, f, g=.035, dec=5.0, d=1.4): x = np.arange(int(d*SR))/SR; add(fx, t, (np.sin(2*np.pi*f*x)+.3*np.sin(2*np.pi*f*2.76*x)*np.exp(-x*6))*np.exp(-x*dec)*np.minimum(1, x/.002), g, rng.uniform(-.3, .3))
def chip(t, g=.24, f=2300): x = np.arange(int(.06*SR))/SR; add(fx, t, (band(noise(.06), f*.6, f*2.6)*np.exp(-x*190)*.6+np.sin(2*np.pi*f*x)*np.exp(-x*150))*np.minimum(1, x/.0006), g, rng.uniform(-.15, .15))      # something hard on ice
def thud(t, g=.24, f=70): x = np.arange(int(.5*SR))/SR; add(fx, t, np.sin(2*np.pi*(f*x+4*(1-np.exp(-x*18))/6))*np.exp(-x*9)*np.minimum(1, x/.003), g); add(fx, t, low(noise(.06), 1800)*np.linspace(1, 0, int(.06*SR)), g*.35)
def tick(t, g=.08): x = noise(.018)*np.exp(-np.arange(int(.018*SR))/SR*260); add(fx, t, band(x, 1800, 6500), g)
def rise(t, d, g=.02): d = min(d, 4); x = np.arange(int(d*SR))/SR; add(fx, t, np.sin(2*np.pi*(260*x+90*x*x/d))*np.sin(np.pi*x/d)**2, g)
def slide(t, d, g=.09): d = min(max(d, .3), 4); x = np.linspace(0, 1, int(d*SR)); add(fx, t, band(noise(d), 120, 700)*np.sin(np.pi*x), g)
def rub(t, d, g=.03): x = np.arange(int(d*SR))/SR; add(fx, t, band(noise(d), 500, 2600)*(.5+.5*np.sin(2*np.pi*.77*x))*np.minimum(1, np.minimum(x/.4, (d-x)/.4)), g)
def clack(t, g=.3):                                     # two heavy pieces of steel
    x = np.arange(int(1.6*SR))/SR
    add(fx, t, sum(np.sin(2*np.pi*f*x+j)*np.exp(-x*d)/(1+j*.5) for j, (f, d) in enumerate([(311, 7), (857, 9), (1689, 13), (2794, 19), (4170, 28)]))*np.minimum(1, x/.0008), g*.3)
    thud(t, g*1.5, 48); tick(t, g*.9); tick(t+.034, g*.45)
def almost(t, d, to=0.0, g=.055):                       # our sound: two notes that are nearly the same, so they shake. to=1: they become one
    x = np.arange(int(d*SR))/SR; k = np.clip((x-.05)/.35, 0, 1)*to; env = np.minimum(1, x/.012)*np.minimum(1, (d-x)/(d*.45))*np.exp(-x*.35)
    for f, a in ((146.83, 1), (293.66, .8), (440.0, .45)):
        off = f*.0145*(1-k); add(fx, t, (np.sin(2*np.pi*f*x)+np.sin(2*np.pi*np.cumsum(f+off)/SR))*env*a, g)
    if to:
        for j, f in enumerate((369.99, 587.33, 739.99)): y = np.maximum(0, x-.25-.09*j); add(fx, t, np.sin(2*np.pi*f*y)*np.minimum(1, y/.02)*np.exp(-y*.9)*np.minimum(1, (d-x)/1), g*.55, (-.4, .4, 0)[j])
def closer(t, d, g=.16): x = np.linspace(0, 1, int(d*SR)); add(fx, t, band(noise(d), 90, 900)*x**3, g); add(fx, t, np.sin(2*np.pi*np.cumsum(55+75*x**2)/SR)*x**2.5, g*.7)
def bong(t, f, g=.2): x = np.arange(int(.14*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(f*(.62+.38*np.exp(-x*30)))/SR)*np.exp(-x*32)*np.minimum(1, x/.001), g)
honks = []
def honk(t, d, g=.3):                                   # a goose: a buzzing reed through a long narrow neck
    if P.get("honk"):                                    # real geese, one after the other, as loud as the made one; the loud part comes when the beak opens, a quiet start before it
        f = P["honk"] if isinstance(P["honk"], list) else [P["honk"]]; honks.append(t); x, sr = sf.read(f[(len(honks)-1) % len(f)], dtype="float32", always_2d=True); x = x.mean(1); x = np.interp(np.arange(int(len(x)*SR/sr))*sr/SR, np.arange(len(x)), x)[:int(.8*SR)]; e = min(len(x)//4, int(.012*SR))
        y = np.convolve(np.abs(x), np.ones(441)/441, "same"); k = int(np.argmax(y > .4*y.max())); x = x*min(1/max(1e-6, np.abs(x).max()), .45/max(1e-6, np.sqrt(np.mean(x[k:]**2)))); t = t+.03-k/SR; x = x[max(0, int(-t*SR)):]
        x[:e] *= np.linspace(0, 1, e); x[-e:] *= np.linspace(1, 0, e); return add(fx, max(0, t), x, g*(.7 if d < .5 else 1))
    for a, l, f0 in ((0, d*.45, 400), (d*.52, d*.48, 340)):
        x = np.arange(int(l*SR))/SR; f = f0*(1+.22*np.sin(np.pi*x/l)-.14*x/l); w = (2*(np.cumsum(f)/SR % 1)-1)*(1+.35*np.sin(2*np.pi*62*x)); y = np.tanh(4*(band(w, 650, 1200)+.8*band(w, 1500, 2300)+.25*band(w, 2800, 3600)+.15*band(w, 300, 600)))
        add(fx, t+a, y*np.minimum(1, x/.012)*np.clip((l-x)/.05, 0, 1), g)
last = {}
for t, kind, d in P["cues"]:
    if t-last.get(kind, -9) < .12 and kind != "cut": continue        # never two of the same at once
    last[kind] = t
    if kind == "push": whoosh(t-.22)
    elif kind == "label": tick(t); ping(t, 1175, .012)
    elif kind == "good": ping(t, 1175); ping(t+.09, 1568, .025)
    elif kind == "bad": ping(t, 466, .035, 4); thud(t, .16)
    elif kind == "ray": rise(t, d)
    elif kind == "move": slide(t, d); d < 2 and thud(t+d*.92, .16)
    elif kind == "rub": rub(t, d)
    elif kind == "wipe": whoosh(t, d, .13, 200, 1800)
    elif kind == "count": [tick(t+d*(j+.5)/24, .06) for j in range(24)]
    elif kind == "break": [(tick(t+.16*j, .16), tick(t+.16*j+.05, .09)) for j in range(6)]
    elif kind == "hit": thud(t, .3)
    elif kind == "closer": closer(t, d)
    elif kind == "wind": [tick(t+d*(1-(1-j/22)**1.5), .05+.004*j) for j in range(22)]; rise(t, d, .03)
    elif kind == "boing": x = np.arange(int(1.5*SR))/SR; f = 95+150*np.exp(-x*3)*(1+.35*np.sin(2*np.pi*13*x)*np.exp(-x*2)); tick(t, .3); add(fx, t, (np.sin(2*np.pi*np.cumsum(f)/SR)+.5*np.sin(4*np.pi*np.cumsum(f)/SR))*np.exp(-x*3.2)*np.minimum(1, x/.002), .22); ping(t+.05, 1760, .04)
    elif kind == "creak": [add(fx, t+d*q, band(noise(.09), 260, 900)*np.hanning(int(.09*SR)), .16, .2) for q in (0, .1, .17, .33, .41, .6, .68, .8)]; slide(t, d, .07)
    elif kind == "stone": thud(t, .62, 42); add(fx, t, low(noise(.9), 700)*np.exp(-np.arange(int(.9*SR))/SR*6), .5); [tick(t+.05+.07*j, .1/(j+1)) for j in range(5)]
    elif kind == "deep": closer(t, d, .1); x = np.arange(int((d+2)*SR))/SR; add(fx, t, np.sin(2*np.pi*41*x)*np.minimum(1, x/.8)*np.minimum(1, (d+2-x)/1), .1); [ping(t+d*(1-(1-(j+1)/11)**(2/3)), 520-26*j, .022, 9, .5) for j in range(11)]
    elif kind == "bell": x = np.arange(int(3.4*SR))/SR; add(fx, t, sum(a*np.sin(2*np.pi*f*x)*np.exp(-x*q) for f, a, q in ((196, 1, 1.1), (392, .6, 1.4), (470, .5, 1.9), (588, .35, 2.4), (1046, .2, 4)))*np.minimum(1, x/.002), .13); thud(t, .3, 45)
    elif kind == "coins": [ping(t+d*j/30, 2100+38*j, .016, 22, .25) for j in range(30)]
    elif kind == "crash": [ping(t+.75*(j/26)**.6, 1500+900*rng.random(), .04*(1-j/34), 9+8*rng.random(), .6) for j in range(26)]; thud(t+.5, .4, 52); closer(t-.1, .55, .05)
    elif kind == "honk": honk(t, min(d, .6))
    elif kind == "peck": chip(t)
    elif kind == "crack": chip(t, .4, 1500); x = np.arange(int(.5*SR))/SR; add(fx, t, sum(a*np.sin(2*np.pi*f*x)*np.exp(-x*q) for f, a, q in ((176, 1, 13), (431, .5, 10), (1190, .22, 12)))*np.minimum(1, x/.001), .2); [chip(t+.03+.24*(j/9)**1.6, .1/(1+.4*j), 3200+500*(j % 4)) for j in range(9)]      # the pipe answers, and chips fall
    elif kind == "frost": [chip(t+d*q, .012+.05*rng.random()**3, 3000+3500*rng.random()) for q in np.sort(rng.random(max(3, int(26*d))))]
    elif kind == "claws": [(chip(t+.435*j, .05, 2600), chip(t+.435*j+.03, .03, 3300)) for j in range(max(1, int(d/.435)))]
    elif kind == "wings": [whoosh(t+d-.3-.3226*j, .3, .17/(1+.35*j), 110, 900) for j in range(int(d/.3226)+1) if t+d-.3-.3226*j > t-.2]; thud(t+d, .08, 110); chip(t+d, .07, 2400)      # it beats 3.1 times a second, as in raven.js
    elif kind == "ruffle": x = np.linspace(0, 1, int(d*SR)); add(fx, t, band(noise(d), 350, 2600)*np.sin(np.pi*x)*(.35+.65*np.sin(np.pi*7.5*d*x)**2), .07)
    elif kind == "paper": x = np.arange(int(.12*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(210+2600*x)/SR)*np.exp(-x*34)*np.minimum(1, x/.002), .2); add(fx, t, band(noise(.09), 900, 5200)*np.exp(-np.arange(int(.09*SR))/SR*42), .16)      # somebody pops out of a page
    elif kind == "zip": x = np.linspace(0, 1, int(.17*SR)); add(fx, t, band(noise(.17), 900, 6500)*x**1.4*np.minimum(1, (1-x)/.12), .15); add(fx, t, np.sin(2*np.pi*np.cumsum(500+2600*x*x)/SR)*x*np.minimum(1, (1-x)/.1), .05)
    elif kind == "slide": x = np.linspace(0, 1, int(.26*SR)); add(fx, t, band(noise(.26), 500, 2600)*np.sin(np.pi*x), .05)
    elif kind == "whistle": x = np.arange(int(d*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(1500*(.36**(x/d)))/SR)*np.minimum(1, np.minimum(x/.04, (d-x)/.03)), .05)
    elif kind == "swish": whoosh(t, min(d, .7), .16, 500, 3600)
    elif kind == "clonk": x = np.arange(int(1.1*SR))/SR; add(fx, t, sum(a*np.sin(2*np.pi*f*x)*np.exp(-x*q) for f, a, q in ((372, 1, 7), (811, .7, 8), (1290, .5, 10), (2140, .3, 14)))*np.minimum(1, x/.001), .2); [bong(t+q, 700, .05/(j+1)) for j, q in enumerate((.17, .28, .35, .4))]; thud(t, .16, 90)
    elif kind == "plop": x = np.arange(int(.2*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(260+1500*np.clip(x-.03, 0, 1))/SR)*np.exp(-x*20)*np.minimum(1, x/.003), .34); add(fx, t, band(noise(.22), 500, 3000)*np.exp(-np.arange(int(.22*SR))/SR*22), .08)
    elif kind == "tap": bong(t, 640, .16)
    elif kind == "unfold": x = np.linspace(0, 1, int(.42*SR)); add(fx, t, band(noise(.42), 250, 3400)*x**.7*(1-x)**.6, .13); [tick(t+.05*j, .05) for j in range(6)]; thud(t+.3, .12, 120)
    elif kind == "fold": x = np.linspace(0, 1, int(.2*SR)); add(fx, t, band(noise(.2), 300, 3800)*x**2, .16); thud(t+.19, .2, 110); tick(t+.19, .16)
    elif kind == "feet": [thud(t+.24*j, .05, 95) or tick(t+.24*j, .035) for j in range(max(1, int(d/.24)))]
    elif kind == "bongo": [bong(t+.072*j, (330, 250, 390, 290)[j % 4]*(1+.03*j)) for j in range(max(4, int(d/.072)))]
    elif kind == "spring": x = np.arange(int(.4*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(240*(4**(x/.4)))/SR)*np.exp(-x*6)*np.minimum(1, x/.004), .12)
    elif kind == "clatter": [bong(t+q, 520-60*j, .22/(j+1)) or tick(t+q, .16/(j+1)) for j, q in enumerate((0, .09, .16, .21))]
    elif kind == "pop": x = np.arange(int(.09*SR))/SR; add(fx, t, np.sin(2*np.pi*np.cumsum(420+7000*x)/SR)*np.exp(-x*45), .1)
    elif kind == "stones": [thud(t+d*j/max(3, int(d/.28)), .13, 85+9*(j % 3)) or tick(t+d*j/max(3, int(d/.28)), .07) for j in range(max(3, int(d/.28)))]
    elif kind == "clack2": [bong(t+q, 900, .12) for q in (0, .11)]
    elif kind == "clack": clack(t)
    elif kind == "slip": clack(t, .22); almost(t, 1.6, 0, .03)
    elif kind == "mend": clack(t, .24); almost(t, 1.6, 1, .03)      # it clicks back, and the two notes are one
    elif kind == "almost": almost(t, d)
    elif kind == "fit": clack(t, .2); almost(t, d, 1)
ir = rng.standard_normal((2, int(1.6*SR)))*np.exp(-np.arange(int(1.6*SR))/SR*3.8)
for c in range(2):
    m = n+ir.shape[1]; wet = np.fft.irfft(np.fft.rfft(fx[c], m)*np.fft.rfft(low(ir[c], 3500), m), m)[:n]; fx[c] += .012*wet
    music[c] = low(music[c], 5200 if P.get("cartoon") else 3800)
vo = np.zeros(n)
for x in P["lines"]:
    v, sr = sf.read(x["wav"]); q = np.interp(np.arange(int(len(v)*SR/sr))/SR, np.arange(len(v))/sr, v)
    for a, b, more in reversed(x.get("cuts") or []):      # a longer silence before one word: cut at the quietest moment between the two
        i = max(0, int(a*SR)); j = max(i+480, int(b*SR)); k = i+int(np.argmin(np.convolve(q[i:j]**2, np.ones(240)/240, "same")[120:-120]))+120 if len(q[i:j]) > 480 else i; f = min(240, k, len(q)-k); r = np.linspace(1, 0, f); q[k-f:k] *= r; q[k:k+f] *= r[::-1]; q = np.concatenate([q[:k], np.zeros(int(more*SR)), q[k:]])
    i = int(x["at"]*SR); q = q[:max(0, n-i)]; vo[i:i+len(q)] += q
tt = np.arange(n)/SR; e = np.sqrt(np.maximum(0, low(vo**2, 3))); duck = 1-.5*np.clip(e/.05, 0, 1); fade = np.minimum(1, np.minimum(tt/.6, (T-tt)/1.2))
for a, b in P.get("hush") or []: duck = duck*(1-.85*np.clip(np.minimum((tt-a)/.4, (b-tt)/1.2), 0, 1))      # the music leaves room for the opening
bed = (music*.5*duck+fx*.8*(1-.5*np.clip(e/.05, 0, 1)))*fade
db = lambda z: 20*np.log10(np.sqrt((z**2).mean())+1e-9)
talk = e > .02
at, cut = [], []                                          # where music and sounds come too close to the voice, they step back
for i in range(0, max(1, n-SR//2), SR//4):
    v, b = vo[i:i+SR//2], bed[:, i:i+SR//2]
    at.append((i+SR//4)/SR); cut.append(min(0, db(v)-db(b)-9) if talk[i:i+SR//2].mean() > .5 else 0)
cut = np.minimum(np.array(cut), np.minimum(np.r_[cut[1:], 0], np.r_[0, cut[:-1]]))
bed = bed*10**(np.interp(tt, at, cut)/20)
sf.write(sys.argv[2], (vo+bed).T.astype(np.float32), SR, subtype="FLOAT")
near = [db(vo[i:i+SR])-db(bed[:, i:i+SR]) for i in range(0, n-SR, SR//2) if talk[i:i+SR].mean() > .8]
print(json.dumps({"voice_over_bed": round(float(np.min(near)) if near else 99, 1)}))
