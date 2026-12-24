import cv2,numpy as np,sys,subprocess,json
import soundfile as sf
P=np.load('parts.npz'); S,B,HD,G=[P[k] for k in 'SBHG']; e1,e2=P['e1'],P['e2']; HAND=P['A']; MAIL=P['MAIL']; TORSO=P['T']; SHOE=P['SHOE']; W,H=1920,1080; N=1022; FPS=30; DUR=6.2
from PIL import Image,ImageDraw,ImageFont
import glob
FONT=glob.glob('/usr/share/fonts/**/*Bold.ttf',recursive=True); FONT=next((f for f in FONT if 'DejaVuSans-Bold.' in f or 'LiberationSans-Bold.' in f),FONT[0] if FONT else None)
Yg,Xg=np.mgrid[0:N,0:N].astype(np.float32)
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def env(f):
    y,sr=sf.read(f); k=sr//60; e=np.sqrt(np.convolve(y**2,np.ones(k*2)/(k*2),'same')); return lambda t:float(e[int(t*sr)]/e.max()) if 0<=t<len(y)/sr else 0.
BR,GO=.25,3.42; HONK=3.12; RUN=4.02; ZIP=RUN+.72; e_b,e_g=env('brag.wav'),env('goose.wav')
def key(t,ks):
    if t<=ks[0][0]: return ks[0][1]
    for (a,x),(b,y) in zip(ks,ks[1:]):
        if t<=b: return x+(y-x)*float(sm((t-a)/(b-a)))
    return ks[-1][1]
def warp(L,mx,my): return cv2.remap(L,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def rot(cx,cy,deg,wt=1.):                       # where each point comes from, after turning by deg about a joint
    a=np.radians(deg)*wt; c,s=np.cos(a),np.sin(a); x,y=Xg-cx,Yg-cy; return cx+c*x+s*y,cy-s*x+c*y
Z=.86
def over(c,L,M):
    M=np.array(M)*Z; M[:,2]+=[760*(1-Z),1000*(1-Z)]
    q=cv2.warpAffine(L,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); al=q[...,3:]; c*=1-al; c+=q[...,:3]*al
pre=lambda L:np.dstack([L[...,:3],L[...,3:]])
def aff(cx,cy,ox,oy,sx,sy,deg=0,shear=0):        # squash about the ground point, then place
    a=np.radians(deg); R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])@np.array([[1,shear],[0,1]])@np.diag([sx,sy]); return np.column_stack([R,np.array([ox,oy])-R@np.array([cx,cy])])
def head(t,open_,px,py,blink,scare):
    L=HD.copy(); im=L[...,:3].copy(order='C'); 
    for (cx,cy,r),e in (((354+px*13,261+py*13,12-5*scare),e1),((405+px*7,246+py*7,11-4*scare),e2)):
        d=np.zeros((N,N),np.float32); cv2.circle(d,(int(cx*8),int(cy*8)),int(r*8),1,-1,cv2.LINE_AA,3); d=np.clip(d,0,1)*e; im=im*(1-d[...,None])+6*d[...,None]
    if blink>.5:
        for e,y in((e1,266),(e2,250)): z=cv2.GaussianBlur(e.astype(np.float32),(3,3),0)[...,None]; im=im*(1-z)+np.array([163,189,235])*z; b=(e&(np.abs(Yg-y)<4)); im[b]=6
    L=np.dstack([im,L[...,3]]).astype(np.float32)
    w=sm((Xg-275)/70); k=1+(open_-1)*w; y=np.where(Yg>376,376+(Yg-376)/k,Yg); return warp(L,Xg,y)
SK,K=(163,189,235),(8,8,8)
def curve(p,n=14):                               # smooth line through the points
    p=np.array(p,float); q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(1,len(q)-2):
        for t in np.linspace(0,1,n,endpoint=False): a,b,c,d=q[i-1:i+3]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-1]])
fx=lambda p:(np.asarray(p)*16).round().astype(np.int32)
def fill(im,p,c): cv2.fillPoly(im,[fx(p)],c,cv2.LINE_AA,4)
def ink(im,p,w,c=K,close=False): cv2.polylines(im,[fx(p)],close,c,w,cv2.LINE_AA,4)
def smug(o,wide,px,lid,brow,smirk):
    '''his bragging face: same head, new brows, lids, mouth and chin. o 0..1 mouth, wide 0..1, lid 0..1 closed, brow 0 sure, 1 worried'''
    im=np.clip(HD[...,:3],0,255).astype(np.uint8).copy(); al=(HD[...,3]*255).astype(np.uint8).copy()
    cut=(Yg>316)&(Xg>284)|((Yg>368)&(Xg>272)); al[cut]=0
    dy=30*o; jaw=curve([(270,366),(281,398),(300,430+dy*.35),(340,452+dy*.8),(392,460+dy),(434,446+dy),(455,416+dy*.9),(459,386+dy*.5),(470,352),(477,330),(470,306)])
    face=np.vstack([jaw,[(462,314),(284,308),(268,340)]]); z=np.zeros((N,N),np.uint8); fill(z,face,255); q=cut&(z>0); im[q]=SK; al[q]=z[q]; ink(im,jaw,11); ink(al,jaw,11,255)
    # brows and lids
    if brow<.5:
        z=np.array([(322,262),(300,262),(292,248),(292,232),(318,214),(350,196),(372,190),(388,204),(400,216),(376,222),(354,217),(332,226),(322,244)]); fill(im,z,SK)
        z=np.array([(372,196),(392,203),(436,216),(440,232),(428,230),(404,210)]); fill(im,z,SK)
        al[(Xg>424)&(Yg>198)&(Yg<238)&(Xg+.0*Yg>424)&~(((Xg-405)/33.)**2+((Yg-246)/36.)**2<1)]=0
        ink(im,[(276,233),(312,210),(354,189),(372,184)],10); ink(im,[(372,186),(392,200),(424,205)],9)
        cv2.ellipse(im,(354*16,261*16),(32*16,36*16),0,0,360,K,10,cv2.LINE_AA,4)
        far=curve([(384,238),(387,224),(399,215),(413,218),(424,232),(427,246)]); ink(im,far,9); ink(al,far,9,255)
    for (cx,cy,r),e in (((354+px*13,260,12),e1),((405+px*7,246,11),e2)):
        d=np.zeros((N,N),np.uint8); cv2.circle(d,(int(cx*16),int(cy*16)),r*16,255,-1,cv2.LINE_AA,4); d=(d/255.*e)[...,None]; im=(im*(1-d)+8*d).astype(np.uint8)
    if lid>0:
        y=228+lid*62; z=e1&(Yg<y-(Xg-354)*-.10); im[z]=SK; xs=[x for x in range(326,383) if ((x-354)/27.)**2+((y-261)/31.)**2<1]
        if xs: ink(im,[(xs[0]-2,y-(xs[0]-354)*-.1),(xs[-1]+2,y-(xs[-1]-354)*-.1)],7)
        y=218+lid*44; z=e2&(Yg<y); im[z]=SK; q=np.where(e2[min(261,int(y))])[0]
        if len(q): ink(im,[(q[0]-2,y),(q[-1]+2,y)],6)
    if brow<.5: ink(im,curve([(306,212),(336,212),(372,226)]),15); ink(im,curve([(396,214),(414,207),(436,196)]),13); ink(al,curve([(396,214),(414,207),(436,196)]),13,255)
    # mouth: the teeth hang from the upper lip, the lower lip moves
    L,Rr=342+(1-wide)*22,462-(1-wide)*8; up=curve([(L,372-10*smirk),(L+22,366),(400,358),(Rr,362)]); low=curve([(Rr,362),(Rr-8,376+dy*1.35),(404,384+dy*1.95),(L+24,378+dy*1.3),(L,372-10*smirk)])
    if o>.06:
        m=np.vstack([up,low]); fill(im,m,(18,14,22)); t=np.zeros((N,N),np.uint8); fill(t,m,255); g=np.zeros_like(im); cv2.ellipse(g,(400,int(398+dy*2)),(38,int(8+dy*.75)),0,0,360,(112,112,214),-1,cv2.LINE_AA); q=(g.max(2)>90)&(t>200); im[q]=g[q]; ink(im,low,9)
    ink(im,up,9)
    if smirk>.4 and wide>.6: ink(im,curve([(L-9,350),(L-3,362),(L-7,378)]),7)
    for x0,x1 in ((391,419),(421,447)): z=np.array([(x0,359),(x1,358),(x1-1,391),(x0+1,392)]); fill(im,z,(252,252,252)); ink(im,z,7,K,True)
    return np.dstack([im.astype(np.float32),al.astype(np.float32)/255]).astype(np.float32)
SH=(476,500)
def comp(a,b): al=b[...,3:]; return np.dstack([a[...,:3]*(1-al)+b[...,:3]*al,a[...,3:]+al-a[...,3:]*al]).astype(np.float32)
def limb(pts):
    im=np.zeros((N,N,3),np.uint8); al=np.zeros((N,N),np.uint8); q=curve(pts,10); im[:]=8; ink(al,q,56,255); ink(im,q,35,SK); return np.dstack([im.astype(np.float32),al/255.]).astype(np.float32)
def TORSO_(t): b=TORSO.copy(); b[(Yg<472)&(Xg>392)&(Xg<446),3]=0; return b
def leg(hip,ph,far):
    '''one running leg: thigh, striped sock, shoe. Returns the picture and how low the shoe reaches'''
    th=np.radians(8+50*np.sin(ph)); kn=np.radians(14+88*max(0,np.cos(ph))**1.2); sh=th-kn; hip=np.array(hip,float); D=lambda a,l:np.array([np.sin(a),np.cos(a)])*l
    k=hip+D(th,66); a=k+D(sh,82); ft=-sh*.75-np.radians(14*max(0,np.sin(ph)))                    # knee, ankle, tilt of the shoe
    im=np.zeros((N,N,3),np.uint8)+8; al=np.zeros((N,N),np.uint8); im=np.ascontiguousarray(im.astype(np.uint8)); q=curve([hip,hip*.45+k*.55,k,k+D(sh,16)],8); ink(al,q,60,255); ink(im,q,38,SK)
    v=D(sh,1); n=np.array([v[1],-v[0]]); P_=lambda s,w:k+v*s+n*w; col=(145,150,68) if far else (52,48,196); W0=lambda s:29-7*s/82
    out=[P_(-2,-W0(0)-7),P_(82,-W0(82)-6),P_(82,W0(82)+6),P_(-2,W0(0)+7)]; fill(im,out,(8,8,8)); fill(al,out,255); ink(im,out,8,K,True); ink(al,out,8,255,True)
    for i in range(5):
        s0,s1=4+i*16,4+i*16+13; fill(im,np.vstack([curve([P_(s0,-W0(s0)),P_(s0+4,0),P_(s0,W0(s0))],6),curve([P_(s1,W0(s1)),P_(s1+4,0),P_(s1,-W0(s1))],6)]),(250,250,250) if i%2 else col)
    A_=np.array([347,872.]); c_,s_=np.cos(ft),np.sin(ft); R=np.array([[c_,-s_],[s_,c_]]); s=cv2.warpAffine(SHOE_[int(far)],np.column_stack([R,a-R@A_]),(N,N),flags=cv2.INTER_LINEAR)
    L=comp(np.dstack([im.astype(np.float32),al/255.]).astype(np.float32),s); ys=np.where(L[...,3].max(1)>.5)[0]; return L,float(ys.max())
def _far(L): L=L.copy(); r=(L[...,2]>140)&(L[...,1]<90)&(L[...,0]<90); L[r,:3]=(145,150,68); return L
SHOE_=[SHOE,_far(SHOE)]
def sleeve(el):
    s=np.array([448.,496]); d=np.array(el)-s; d/=np.linalg.norm(d); n=np.array([-d[1],d[0]]); e=s+d*62; p=curve([s-n*36,s-n*37+d*30,e-n*39,e-n*20+d*5,e+n*20+d*5,e+n*37,s+n*35+d*30,s+n*30],8)
    al=np.zeros((N,N),np.uint8); im=MAIL.astype(np.uint8).copy(); fill(al,p,255); ink(im,p,10); ink(al,p,10,255); return np.dstack([im.astype(np.float32),al/255.]).astype(np.float32)
def hand(at,deg,flip):                          # the drawn hand, its wrist put at the end of the arm
    a=np.radians(deg); R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])@np.diag([-1. if flip else 1.,1.]); w=np.array([580,420.]); return cv2.warpAffine(HAND,np.column_stack([R,np.array(at)-R@w]),(N,N),flags=cv2.INTER_LINEAR)
def lines(img,p,w=9,col=(22,20,20)): cv2.polylines(img,[np.array(p,np.int32)],False,col,w,cv2.LINE_AA)
def scene():
    Y=np.linspace(0,1,H)[:,None,None]; c=(np.array([214,205,186])*(1-Y)+np.array([226,226,214])*Y)*np.ones((H,W,3)); c=c.astype(np.uint8).copy()
    for pts,col in (([(0,640),(260,560),(620,650),(980,540),(1400,640),(1920,560),(1920,1080),(0,1080)],(150,178,160)),([(0,760),(420,690),(900,770),(1380,680),(1920,760),(1920,1080),(0,1080)],(118,152,132))):
        cv2.fillPoly(c,[np.array(pts,np.int32)],col,cv2.LINE_AA); lines(c,pts[:-2],6,(88,108,96))
    for x,y,s in((330,150,1.),(1560,210,1.3),(1010,110,.8)):
        for dx,dy,r in((-60,10,38),(0,-10,54),(62,12,40)): cv2.circle(c,(int(x+dx*s),int(y+dy*s)),int(r*s),(236,234,228),-1,cv2.LINE_AA)
    st,ln=(166,172,176),(92,94,98)                       # the wall he guards
    for x in range(-60,1980,340):
        cv2.rectangle(c,(x,770),(x+200,930),st,-1); cv2.rectangle(c,(x,770),(x+200,930),ln,6,cv2.LINE_AA); lines(c,[(x,850),(x+200,850)],4,ln); lines(c,[(x+90,770),(x+90,850)],4,ln); lines(c,[(x+140,850),(x+140,930)],4,ln)
    cv2.rectangle(c,(-10,925),(1930,1090),(146,154,160),-1); lines(c,[(0,925),(1920,925)],7,ln)
    for y in (985,1045): lines(c,[(0,y),(1920,y)],4,(118,124,130))
    for n,y in enumerate((925,985,1045)):
        for x in range(60+n*110%230,1920,290): lines(c,[(x,y),(x-14,y+60)],4,(118,124,130))
    return c.astype(np.float32)
BG=scene()
def text(c,s,x,y,size,col,deg=0,sc=1.):
    if sc<=.02: return
    f=ImageFont.truetype(FONT,int(size*sc)); im=Image.new('RGBA',(1300,420),(0,0,0,0)); ImageDraw.Draw(im).text((650,210),s,font=f,fill=col+(255,),stroke_width=int(size*sc*.11),stroke_fill=(20,20,22,255),anchor='mm')
    q=np.array(im.rotate(deg,resample=Image.BICUBIC)).astype(np.float32); x0,y0=int(x-650),int(y-210); xa,ya,xb,yb=max(0,x0),max(0,y0),min(W,x0+1300),min(H,y0+420); q=q[ya-y0:yb-y0,xa-x0:xb-x0]; al=q[...,3:]/255; r=c[ya:yb,xa:xb]; r[:]=r*(1-al)+q[...,2::-1]*al
GY=1000                                                 # the line on which everybody stands
def frame(t):
    c=BG.copy(); shake=np.exp(-(t-HONK)*7)*14*np.sin(t*90) if t>HONK else 0
    talk=e_b(t-BR); yell=e_g(t-GO); scared=float(sm((t-HONK-.06)/.1))
    # the spear: stands, then alone, wobbles and falls
    fall=t-ZIP-.12; ang=0 if fall<0 else 5*np.sin(fall*26)*np.exp(-fall*3) if fall<.35 else -90*min(1,((fall-.35)/.38)**2)+(0 if fall<.73 else 5*abs(np.sin((fall-.73)*22))*np.exp(-(fall-.73)*8))
    MX=390
    over(c,S,aff(188,968,MX+188-0,GY-6+(0 if ang>-60 else 22),1,1,-ang if False else ang))
    # the man
    jump=0 if t<HONK+.06 else 95*max(0,np.sin(np.pi*np.clip((t-HONK-.06)/.3,0,1))); run=t-ZIP
    if run<.42:
        bob=1+.012*np.sin(t*5.2)+.02*talk; sq=key(t,[(0,1),(HONK,1),(HONK+.07,.86),(HONK+.17,1.13),(HONK+.36,.9),(HONK+.46,1),(RUN-.2,1),(RUN-.02,.84),(RUN+.05,1.0)])*(bob if t<HONK else 1)
        g=key(t,[(0,0),(1.5,0),(1.6,-.07),(1.86,1.08),(2.0,1),(HONK,1),(HONK+.1,2)]); beat=9*talk*(t<HONK)      # 0 hand on heart, 1 sweeps out, 2 thrown up in fright
        mix=lambda A,B_,C:np.array(A)+(np.array(B_)-A)*min(g,1.1)+((np.array(C)-B_)*max(0,g-1.1)/.9 if g>1.1 else 0)
        el=mix((522.,566-beat),(536.,520),(532.,486)); wr=mix((468.,592-beat),(606.,494+beat),(580.,420)); hd=mix([-62],[48],[0])[0]+(12*np.sin(t*55)*scared if t<RUN else 0); flip=g<.45
        body=B
        if t>=HONK+.05: body=B.copy(); body[(Yg<472)&(Xg>392)&(Xg<446),3]=0
        if flip: body=comp(comp(comp(body,limb([SH,(505,530-beat*.5),el,wr])),sleeve((505,530-beat*.5))),hand(wr,hd+4,True))
        else: body=comp(comp(comp(body,limb([SH,el,wr])),hand(wr,hd,False)),sleeve(el))
        nod=key(t,[(0,-5),(BR+.3,-1),(BR+.6,-7),(BR+1.,-2),(BR+1.45,-8),(2.3,-9),(2.5,-1),(2.62,3),(HONK,3),(HONK+.12,-7)])+2*talk*np.sin(t*14)*(t<HONK)
        if t<HONK+.05:
            see=float(sm((t-2.42)/.1)); W_=json.load(open('brag.json'))['words']; w=next((w for w,s,e in W_ if s<=t-BR<e),''); wide={'I':1,'faced':.9,'the':.7,'enemy,':1,'without':.25,'fear.':.8}.get(w,1)
            lid=.44 if see<.5 else 0; lid=.8 if any(abs(t-b)<.05 for b in(1.38,)) else .75 if abs(t-2.4)<.04 else lid
            h=smug(min(1,talk*1.25)*(1-see),wide if see<.5 else .35,key(t,[(0,.5),(1.5,.4),(2.36,.4),(2.46,1.1),(9,1.1)]),lid,see,(1-see))
        else: h=head(t,key(t,[(HONK+.05,.6),(HONK+.14,1.0),(9,1.)])*(.94+.2*yell),1.,.1,0,scared)
        hx,hy=rot(335,470,nod); h=warp(h,hx,hy-(-6*scared)); al=h[...,3:]; M=comp(body,h)
        face=1. if t<RUN-.12 else -1.
        if t<RUN: over(c,M,aff(400,962,MX+400+shake,GY-jump,face*(2-sq),sq,0,0))
        else:
            u=t-RUN; ph=2*np.pi*(4.2*u+2.2*min(u,.72)**2) if run<0 else 2*np.pi*(4.2*.72+2.2*.72**2+4.6*run); L1=leg((432,716),ph+np.pi,True); L2=leg((404,728),ph,False); low=max(L1[1],L2[1])
            h2=comp(h,h[:1,:1]*0+0) if False else h; al=h2[...,3:]; arm=comp(comp(comp(TORSO_(t),limb([SH,el,wr])),hand(wr,hd,False)),sleeve(el))
            M=comp(comp(comp(L1[0],L2[0]),arm),h2); up=(16+7*np.sin(ph*2)) if run<0 else 12*abs(np.sin(ph)); go=0 if run<0 else 700*run+2700*run**2; lean=key(t,[(RUN,0),(RUN+.18,-.10),(ZIP-.16,-.10),(ZIP-.02,-.2),(ZIP+.1,.26),(9,.26)])
            over(c,M,aff(415,low,MX+400-go+(5*np.sin(ph*1.5) if run<0 else 0),GY-up,-1.*(1+min(.14,max(0,run)*2)),1-min(.06,max(0,run)),0,lean))
            for k in range(9):                          # little puffs from the spinning feet
                a=(u-.1-k*.07)/.32
                if 0<a<1: x0=430+k*37%130; ink_=(int((MX+x0+120*a-760)*Z+760),int((GY-12-46*a-1000)*Z+1000)); cv2.circle(c,ink_,int(8+15*a),(120,120,124),-1,cv2.LINE_AA); cv2.circle(c,ink_,int(4+14*a),(232,232,228),-1,cv2.LINE_AA)
        for k in range(6):                                  # sweat
            a=(t-HONK-.1)*2.2-k*.13
            if scared and 0<a<1 and t<RUN: cv2.ellipse(c,(int(MX+150+k*42+(k-2.5)*70*a),int(GY-jump*.8-735-110*a+230*a*a)),(8,13),0,0,360,(236,214,150),-1,cv2.LINE_AA)
    for k in range(7):                                      # dust where he was
        a=(run-.02-k*.035)/.75
        if 0<a<1: r=int((26+k*9)*(.4+a)); p=(int(MX+400-k*95-60*a),int(GY-10-k%3*22-60*a)); q=c[max(0,p[1]-r-9):p[1]+r+9,max(0,p[0]-r-9):p[0]+r+9]; 
        else: continue
        if q.size: z=q.copy(); o=(p[0]-max(0,p[0]-r-9),p[1]-max(0,p[1]-r-9)); cv2.circle(z,o,r,(120,120,124),-1,cv2.LINE_AA); cv2.circle(z,o,max(1,r-6),(232,232,228),-1,cv2.LINE_AA); q[:]=q*(a**2)+z*(1-a**2)
    # the goose
    if t>1.95:
        gx=key(t,[(1.95,820),(2.55,250),(HONK-.12,275),(HONK+.05,150),(HONK+.5,215),(ZIP+.35,215),(ZIP+.8,150),(9,150)]); step=t<2.55; hop=abs(np.sin((t-1.95)*15))*16 if step else 0
        honk=max(0,1-abs(t-HONK-.13)/.17); proud=max(0,1-abs(t-5.74)/.16); lean=key(t,[(1.95,0),(HONK-.12,-22),(HONK+.06,62),(HONK+.45,0),(5.57,-14),(5.70,30),(6.1,0)])
        w=sm((715-Yg)/190); mx=Xg+lean*w; my=Yg+abs(lean)*.12*w
        ow=sm((632-mx)/18)*sm((my-549)/12)*(my<595); a=np.radians(-26*max(honk,proud)); x,y=mx-624,my-560; mx=mx+ow*((624+np.cos(a)*x+np.sin(a)*y)-mx); my=my+ow*((560-np.sin(a)*x+np.cos(a)*y)-my)
        over(c,warp(G,mx,my),aff(800,962,MX+820+gx,GY-hop+4,1+.05*honk,1-.06*honk+.02*np.sin(t*6),4*np.sin((t-1.95)*15) if step else 0))
    wd=[('I',.0),('FACED',.2),('THE',.0),('ENEMY',0)]
    if BR<t<HONK:
        J=json.load(open('brag.json'))['words']; now=[w for w,s,_ in J if s+BR<=t]; txt=[' '.join(now[:4]).upper(),' '.join(now[4:]).upper()]
        s=next((s for w,s,_ in reversed(J) if s+BR<=t),0); pop=1+.12*max(0,1-(t-BR-s)/.1)
        text(c,txt[0].strip(',. '),1400,215,84,(255,250,240),0,pop if not txt[1] else 1); txt[1] and text(c,txt[1],1400,330,84,(255,214,92),0,pop)
    if HONK<=t<HONK+.75: p=min(1,(t-HONK)/.07); text(c,'HONK!',1370+shake,280,190,(255,120,80),9,p*(1+.05*np.sin(t*60)))
    if 5.59<=t: text(c,'honk.',800,470,96,(255,250,240),5,min(1,(t-5.59)/.07))
    return np.clip(c,0,255)
if __name__=='__main__':
    if sys.argv[1]=='sheet':
        ts=[float(x) for x in sys.argv[2:]]; r=[cv2.resize(frame(t).astype(np.uint8),(640,360),interpolation=cv2.INTER_AREA) for t in ts]
        while len(r)%3: r.append(r[0]*0)
        cv2.imwrite('sheet.png',np.vstack([np.hstack(r[i:i+3]) for i in range(0,len(r),3)]))
    else:
        k,n=int(sys.argv[2]),int(sys.argv[3])
        for f in range(k,int(DUR*FPS),n):
            t=f/FPS; fast=RUN-.03<t<ZIP+.6 or HONK<t<HONK+.4 or 1.95<t<2.6; m=5 if fast else 1; c=sum(frame(t+j/m*.5/FPS) for j in range(m))/m; cv2.imwrite(f'f/{f:04d}.png',c.astype(np.uint8))
