import json,os
H=os.path.dirname(os.path.abspath(__file__)); V=[json.load(open(f'{H}/voice/{k:02d}.json')) for k in range(11)]
# name, line, lead (silence before the voice), length
SH=[("s1",0,.12,2.60),("s2",1,.10,5.30),("s3",2,.10,6.25),("s4",3,.10,3.70),("s5",4,.10,3.70),("s6",5,.12,4.55),("s7",6,.10,4.75),("s8",7,.10,2.30),("s9",8,.10,3.00),("s10",9,.10,4.10),("s11",10,.10,2.90)]
FPS=24; PLAN=[]; t=0
for n,l,le,d in SH: f=round(d*FPS); PLAN.append(dict(name=n,line=l,lead=le,frames=f,at=t/FPS)); t+=f
TOTAL=t
def say(k,w,n=0):
    """when the word w is spoken, in seconds from the start of its shot"""
    q=[x for x in V[k]['words'] if x[0].lower().strip('.,').startswith(w)]; return q[n][1]+SH[k][2]
if __name__=='__main__': print(TOTAL,TOTAL/FPS,[(p['name'],p['frames']) for p in PLAN])
