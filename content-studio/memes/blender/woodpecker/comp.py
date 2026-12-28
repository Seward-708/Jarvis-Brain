import sys,os; from multiprocessing import Pool; from PIL import Image; from text import *
def one(a):
    n,src=a; p=[q for q in PLAN if round(q['at']*FPS)<=n][-1]; f=f"fr/{p['name']}_{n-round(p['at']*FPS):04d}.png"; o=f'out/{n:05d}.jpg'
    if not os.path.exists(f): return f
    dress(Image.open(f),n).save(o,quality=95,subsampling=0)
if __name__=='__main__':
    os.makedirs('out',exist_ok=True); w=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else range(TOTAL)
    with Pool(int(sys.argv[1])) as P: miss=[x for x in P.map(one,[(n,0) for n in w],8) if x]
    print('missing',len(miss),miss[:3])
