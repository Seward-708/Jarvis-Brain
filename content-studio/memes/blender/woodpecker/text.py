import sys,re,math; from PIL import Image,ImageDraw,ImageFont,ImageFilter; from plan import *
W,Hh=1080,1920; FT="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; _f={}
def font(s): return _f.setdefault(int(s),ImageFont.truetype(FT,int(s)))
_c={}
def words(parts,size,ink=(16,19,28)):
    """one line of big words with outline and soft shadow. parts: [(text,color)]"""
    k=(tuple(parts),int(size))
    if k in _c: return _c[k]
    f=font(size); o=max(3,int(size/10)); w=int(sum(f.getlength(t) for t,_ in parts)); im=Image.new('RGBA',(w+o*6,int(size*1.5)+o*4),(0,0,0,0)); d=ImageDraw.Draw(im); x=o*3
    for t,_ in parts: d.text((x,o*2+size*.05),t,font=f,fill=(0,0,0,150),stroke_width=o,stroke_fill=(0,0,0,150)); x+=f.getlength(t)
    im=im.filter(ImageFilter.GaussianBlur(size*.07)); d=ImageDraw.Draw(im); x=o*3
    for t,c in parts: d.text((x,o*2),t,font=f,fill=c,stroke_width=o,stroke_fill=ink); x+=f.getlength(t)
    _c[k]=im
    if len(_c)>400: _c.pop(next(iter(_c)))
    return im
def put(im,g,cy,s=1,rot=0):
    if abs(s-1)>.004: g=g.resize((max(1,int(g.width*s)),max(1,int(g.height*s))),Image.LANCZOS)
    if rot: g=g.rotate(rot,Image.BICUBIC,True)
    im.alpha_composite(g,(max(0,(W-g.width)//2),int(cy-g.height/2))) if g.width<=W else im.alpha_composite(g.crop(((g.width-W)//2,0,(g.width-W)//2+W,g.height)),(0,int(cy-g.height/2)))
def fit(t,size): 
    while font(size).getlength(t)>W*.88: size-=2
    return size
Yl,Wh='#ffd21f','#ffffff'
def spring(t): return 1 if t>.45 else max(.01,1+math.exp(-t*11)*-math.cos(t*22))
SUB=[]
for p in PLAN:
    ws=[(re.sub('ninety-five,','95,',w[0]) if 0 else w[0],p['at']+p['lead']+w[1],p['at']+p['lead']+w[2]) for w in V[p['line']]['words']]; ws=[('1995,',ws[1][1],ws[2][2]) if i==1 else w for i,w in enumerate(ws) if not(p['line']==1 and i==2)] if p['line']==1 else ws; row=[]
    if p['line']==3: ws=[('200',w[1],ws[i+1][2]) if w[0]=='two' else w for i,w in enumerate(ws) if w[0]!='hundred']
    if p['line']==9: ws=[('13,' if w[0].startswith('thirteenth') else w[0],w[1],w[2]) for w in ws]
    for i,w in enumerate(ws):
        row.append(w); L=sum(len(a[0])+1 for a in row); nx=len(ws[i+1][0]) if i+1<len(ws) else 99
        last=i+1<len(ws) and re.search(r'[.,!?]$',ws[i+1][0]) and L+nx<=21
        if re.search(r'[.,!?]$',w[0]) or (len(row)>=3 or L+nx>17) and not last: SUB.append(row); row=[]
    if row: SUB.append(row)
SPAN=[(r[0][1]-.05,min((SUB[i+1][0][1]-.05) if i+1<len(SUB) else TOTAL/FPS,r[-1][2]+.55)) for i,r in enumerate(SUB)]
MASK=None
def dress(im,n):
    global MASK
    t=n/FPS; p=[q for q in PLAN if q['at']<=t+1e-6][-1]; q=t-p['at']; nm=p['name']; im=im.convert('RGB').resize((W,Hh),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2)).convert('RGBA')
    if nm=='s9':
        if MASK is None:
            m=Image.new('L',(W//2,Hh//2),255); d=ImageDraw.Draw(m); [d.ellipse((c-300,470-300,c+300,470+300),fill=0) for c in(150,390)]; MASK=(m.filter(ImageFilter.GaussianBlur(5)).resize((W,Hh)),Image.new('RGBA',(W,Hh),(6,7,10,255)))
        im.paste(MASK[1],(0,0),MASK[0])
    if nm=='s1': g=words([('200',Yl),(' HOLES',Wh)],fit('200 HOLES',190)); put(im,g,215,1 if n<46 else max(.01,1-((n-46)/8)**2)) if n<54 else None
    if nm=='s4':
        D=p['frames']/FPS; k=min(1,max(0,(q-.15)/(D-.95))); c=max(1,round(200*k**1.25)); done=q-(D-.8); s=1+.22*math.exp(-max(0,done)*9)*math.cos(done*24)*(done>0); put(im,words([(f'{c}',Yl)],330),330,s); put(im,words([('HOLES' if c>1 else 'HOLE',Wh)],130),560,s)
    if nm=='s5':
        a=q-say(4,"didn't"); 
        if a>0: put(im,words([('FAILED',"#ff4438")],190),240,spring(a),-6)
    if nm=='s10':
        a=q-say(9,'july'); 
        if a>0: put(im,words([('JULY 13, 1995',Wh)],120),215,spring(a))
    if nm=='s8': put(im,words([('FAKE OWL',Yl)],165),215,spring(q-say(7,'fake'))) if q>say(7,'fake') else None
    for r,(a,b) in zip(SUB,SPAN):
        if a<=t<b and not(nm=='s4' and r[-1][0].startswith('holes') and 0):
            parts=[]; 
            for i,w in enumerate(r): parts.append(((' ' if i else '')+w[0].upper().strip('.'),Yl if w[1]-.03<=t<(r[i+1][1]-.03 if i+1<len(r) else 1e9) else Wh))
            put(im,words(parts,fit(''.join(x for x,_ in parts),104)),1400,min(1,.86+.14*min(1,(t-a)/.09)+0)); break
    return im.convert('RGB')
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
