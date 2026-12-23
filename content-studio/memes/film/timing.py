"""When each word of a recorded line is said. Used by every voice of the films."""
import re
import numpy as np

SR = 24000


def level(y, sr=SR):
    """Cuts the silence at both ends and makes every line equally loud."""
    z = np.where(np.abs(y) > .008)[0]
    if not len(z): raise RuntimeError("the voice made no sound")
    y = y[max(0, z[0]-sr//100):z[-1]+sr//25]
    return np.clip(y*(.10/max(1e-4, np.sqrt((y[np.abs(y) > .01]**2).mean()))), -.95, .95)


def quiet(y, step=240):
    """Loudness every 10 ms."""
    n = len(y)//step
    return np.sqrt((y[:n*step].reshape(n, step)**2).mean(1))


def times(text, y, size):
    """When each word starts and ends: every pause at a comma or full stop is found in the sound, words between pauses share the time by their sounds."""
    words = text.split()
    r, end = quiet(y), len(y)/SR
    low = r < max(.004, r.max()*.045)
    gaps, a = [], None
    for n, q in enumerate(list(low)+[False]):
        if q and a is None: a = n
        elif not q and a is not None:
            if n-a >= 5 and a > 3 and n < len(low)-3: gaps.append((a/100, n/100))
            a = None
    stops = [n for n, w in enumerate(words[:-1]) if re.search(r"[,.;:!?]$", w)]
    total, cut, at = sum(size), [], 0.0
    talk = end-sum(b-a for a, b in gaps if b-a > .09)
    for s in stops:                                        # the pause nearest to where this word should end
        guess = sum(size[:s+1])/total*talk+sum(b-a for a, b in gaps if b-a > .09 and b <= at)
        near = [g for g in gaps if g[0] > at+.12]
        if near:
            g = min(near, key=lambda g: abs(g[0]-guess-sum(b-a for a, b in gaps if b-a > .09 and at < b <= g[0]))-(g[1]-g[0])*1.5)
            if abs(g[0]-guess) < 1.6:
                cut.append((s, *g)); at = g[1]
    out, first, t = [], 0, 0.0
    for s, a, b in cut+[(len(words)-1, end, end)]:
        part = size[first:s+1]
        for w, z in zip(words[first:s+1], part):
            d = (a-t)*z/sum(part)
            out.append([w, d])
        q = t
        for x in out[first:]:
            x[1:] = [round(q, 3), round(q+x[1], 3)]; q = x[2]
        first, t = s+1, b
    return out
