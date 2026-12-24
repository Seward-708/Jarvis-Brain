"""Turns the cut picture of the soldier and his goose into lines, so that he stays sharp at every size and can change clothes.
vector.py PARTS.npz OUT.json      PARTS.npz comes from parts.py
Only the goose (gbeak, gneck, gbody, gfeet) is still used from here. The man is drawn in film/cartoon.js, with real joints."""
import json, sys
import cv2, numpy as np
P = np.load(sys.argv[1]); Z = 4; N = 1022
Y, X = np.mgrid[0:N, 0:N]
NAMES = {"skin": (235, 189, 163), "nose": (212, 122, 112), "hair": (200, 143, 58), "iron": (138, 146, 160), "white": (252, 252, 252), "red": (190, 60, 56), "leather": (124, 76, 56), "gold": (214, 164, 62), "orange": (240, 138, 44), "feather": (126, 124, 122),
         "wood": (125, 85, 66), "teal": (68, 150, 145), "tongue": (214, 112, 112), "collar": (150, 58, 58), "ink": (8, 8, 8)}


def trace(mask, eps=.28, least=10):
    """The edges of an area as closed lines, smooth, with one digit after the point."""
    m = cv2.GaussianBlur(cv2.resize(mask.astype(np.float32), None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC), (0, 0), 2.2); out = []
    for c in cv2.findContours((m > .5).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) < least*Z*Z: continue
        c = c[:, 0].astype(float); k = min(9, len(c)//4*2+1); w = np.hanning(k+2)[1:-1]; w /= w.sum(); r = k//2
        q = np.stack([np.convolve(np.r_[c[-r:, i], c[:, i], c[:r, i]], w, "valid") for i in (0, 1)], 1) if r else c
        a = cv2.approxPolyDP((q[:, None]).astype(np.float32), eps*Z, True)[:, 0]/Z
        if len(a) > 2: out.append("M"+"L".join(f"{x:.1f} {y:.1f}" for x, y in a)+"Z")
    return "".join(out)


def split(layer, names, cut=None, least=10):
    """One area for each colour, on top of the black shape that all outlines come from."""
    al = layer[..., 3] > .5; al = al if cut is None else al & cut; im = cv2.bilateralFilter(np.clip(layer[..., :3], 0, 255).astype(np.uint8), 5, 30, 3)[..., ::-1].astype(float)
    d = np.stack([((im-np.array(NAMES[n]))**2).sum(2) for n in [*names, "ink"]]); who = d.argmin(0)
    return [["ink", trace(al, least=20)]]+[[n, trace((who == k) & al, least=least)] for k, n in enumerate(names)]


def skin(layer, mask):
    layer[mask, :3] = (163, 189, 235); return layer


out = {}
H = P["H"].copy()
H[(X > 462) & (Y > 440), 3] = 0; out["scream"] = split(H, ["skin", "nose", "hair", "iron", "white", "tongue"], ~((Y > 470) & (X > 440) & (P["H"][..., 0] > 100) & (np.abs(P["H"][..., 0]-P["H"][..., 2]) < 30)))
b = H.copy(); z = np.zeros((N, N), np.uint8)
for p in ([(322, 262), (300, 262), (292, 248), (292, 232), (318, 214), (350, 196), (372, 190), (388, 204), (400, 216), (376, 222), (354, 217), (332, 226), (322, 244)], [(372, 196), (392, 203), (436, 216), (440, 232), (428, 230), (404, 210)]): cv2.fillPoly(z, [np.array(p, np.int32)], 1)
eyes = (((X-354)/39.)**2+((Y-261)/43.)**2 < 1) | (((X-404)/32.)**2+((Y-248)/40.)**2 < 1) & (Y < 262) & (X < 432); skin(b, (z > 0) | eyes)
b[(Y > 316) & (X > 284) | (Y > 368) & (X > 272), 3] = 0; b[(X > 426) & (Y > 198) & (Y < 240), 3] = 0
out["head"] = split(b, ["skin", "nose", "hair", "iron"])
T = P["T"].copy(); arm = (X < 207) & (Y < 625)
out["torso"] = split(T, ["skin", "iron", "red", "leather", "gold"], ~arm & ~((Y < 452) & (X < 480)) & (X < 556), 3)
out["fist"] = split(T, ["skin"], (X < 197) & (Y < 531))
out["shoe"] = split(P["SHOE"], ["leather"], (Y > 868) | (X < 330) | (X > 372))
out["hand"] = split(P["A"], ["skin"]); out["spear"] = split(P["S"], ["wood", "iron"])
G = P["G"].copy(); beak = (X < 625) & (Y > 556) & (Y < 600); neck = (Y < 716-(X-672)*.42) & (X < 760) & ~beak; feet = (Y > 899) & (X < 880)
out["gbeak"] = split(G, ["orange"], beak); out["gneck"] = split(G, ["white", "orange"], neck & (Y < 712)); out["gbody"] = split(G, ["white", "feather", "gold", "collar"], ~neck & ~beak & ~feet); out["gfeet"] = split(G, ["orange"], feet | (Y > 885) & (X > 770) & (X < 860))
json.dump(out, open(sys.argv[2], "w"), separators=(",", ":")); print({k: sum(len(p) for _, p in v) for k, v in out.items()})
