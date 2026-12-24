"""Makes film/cartoon/land.json from the free world map Natural Earth (public domain), as packed in the npm package world-atlas (land-50m.json).
map.py land-50m.json OUT.json"""
import json, sys
import cv2, numpy as np
q = json.load(open(sys.argv[1])); (kx, ky), (tx, ty) = q["transform"]["scale"], q["transform"]["translate"]
arcs = [np.cumsum(np.array(a), 0)*[kx, ky]+[tx, ty] for a in q["arcs"]]; out = []
def ring(r): return np.concatenate([(arcs[i] if i >= 0 else arcs[~i][::-1])[0 if n == 0 else 1:] for n, i in enumerate(r)])
for o in q["objects"]["land"]["geometries"]:
    for poly in o["arcs"] if o["type"] == "MultiPolygon" else [o["arcs"]]:
        for r in poly:
            p = cv2.approxPolyDP(ring(r).astype(np.float32)[:, None], .025, True)[:, 0]
            if len(p) > 2 and np.ptp(p, 0).max() > .08: out.append(np.round(p*100).astype(int).ravel().tolist())
json.dump(out, open(sys.argv[2], "w"), separators=(",", ":")); print(len(out), "lands")
