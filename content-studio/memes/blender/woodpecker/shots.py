import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib.py')).read()); from plan import *
NAME,OUT,Wd,Hh,SP=sys.argv[1],os.path.abspath(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); K=[p['name'] for p in PLAN].index(NAME); N=PLAN[K]['frames']; D=N/FPS; EX=-.15
HOLES=[(-1.15,.15,.21),(-1.25,1.20,.15),(-.95,-.72,.14),(-1.75,.75,.20),(-1.95,-.30,.16),(-1.55,1.85,.19),(-.55,1.62,.12),(-1.85,-1.15,.17),(-1.0,2.45,.15),(-2.35,1.35,.17),(-1.35,-1.5,.12),(-2.5,.25,.15)]
def day(e=4.6,r=-22): return sun((54,0,r),e,(1,.92,.78),2.0),sun((62,0,155),3.0,(1,.72,.42),3)
def far_shuttle(at=(1.2,30,-1.2),k=2.0): s=stack(k,at); return s
CL=[(-13,85,15,1.3),(2,85,21,1.6),(-6,85,28,1.1)]
def peck(hits,amp=.6,end=0,first=None):
    """how far back the head is: 0 = the beak is in the foam"""
    k=[(0,amp if first is None else first)]
    for i,h in enumerate(hits):
        p=hits[i-1] if i else -9; m=(p+h)/2 if h-p<.5 else h-.15; k+=[(max(m,.01),amp),(h,0)]
        if i+1<len(hits) and hits[i+1]-h>.5: k+=[(h+.25,amp)]
    return sorted(k)
if NAME=='s1':
    b=Bird(); w=Wall([(-.50,.70,.17)]+HOLES); far_shuttle(); land(); clouds(CL); sky(); day(); T0=.42; hits=[.42,.62,.82,2.72]
    bits=Bits([(h,n,p,(.50,-.52,.70),-1) for h,n,p in((.42,16,.7),(.62,14,.8),(.82,18,.9),(2.72,60,1.7))]); g=cam(34)
    BACK=[(0,.95),(.42,0),(.50,.55),(.62,0),(.70,.6),(.82,0),(1.02,0),(1.27,.85),(2.30,.85),(2.58,1.35),(2.72,0)]; YAW=[(.98,-34),(1.36,-64),(2.22,-64),(2.46,-34)]; ROLL=[(1.1,6),(1.42,13),(2.2,13),(2.45,6)]
    BL=[(.42,0),(.52,.05),(.62,.6),(.68,.1),(.82,.7),(1.0,0),(1.72,0),(1.80,1),(1.86,1),(1.96,0),(2.62,0),(2.72,.9),(2.92,.1)]; GR=[(.41,0),(.42,.55),(.61,.55),(.62,.8),(.81,.8),(.82,1),(2.71,1),(2.72,1.3)]
    def pose(t):
        t+=T0; b.pose(t,back=key(t,BACK),yaw=key(t,YAW),roll=key(t,ROLL),blink=key(t,BL)); w.set([key(t,GR) if t<.42 or not any(abs(t-h)<.03 for h in hits) else {.42:.55,.62:.8,.82:1,2.72:1.3}[min(hits,key=lambda h:abs(h-t))]]+[1]*12); bits.pose(t)
        sh=sum(math.exp(-(t-h)*9)*p*.022*math.sin((t-h)*70) for h,p in((.42,.7),(.62,.8),(.82,.9),(2.72,1.7)) if t>=h); z=min(1,max(0,(t-T0)/2.6)); g((-.75+.12*z+sh*.5,-4.9+.42*z,.34+sh),(.12,0,.86-.02*z+sh),4.35-.42*z)
    from bpy_extras.object_utils import world_to_camera_view as wv
    sc.render.resolution_x,sc.render.resolution_y=900,1600; bad=set()          # no crumb of the last hit may cross the angry eye
    for n in range(56,62):
        pose(n/FPS); bpy.context.view_layer.update()
        for q in bits.b:
            if q[1]==2.72:
                v=wv(sc,sc.camera,q[0].location)
                if ((v.x-.50)/.125)**2+((v.y-.515)/.075)**2<1: bad.add(q[0].name)
    for q in bits.b:
        if q[0].name in bad: q[0].scale=(0,0,0)
    print('CLEARED',len(bad),flush=True)
if NAME=='s2':                                             # tiny birds, huge machine
    S_=stack(); tower(); platform(); land(-.95,60,14,50,30); clouds([(-9,60,16,1.2),(8,70,22,1.6),(-3,80,30,1.2)]); sky(); sun((54,0,-35),3.9,(1,.92,.78),1.5); sun((62,0,155),2,(1,.72,.42),3); g=cam(34,None); BR=[]
    dk=mm('bird','6b4a33',.8); lt=mm('birdl','f0dcbc',.8)
    for i in range(3):
        e=empty(); ball((0,0,0),(.095,.045,.045),dk,e,16); ball((.02,0,-.014),(.07,.036,.036),lt,e,16); ball((.10,0,.028),(.036,.032,.032),mm('gr','9fb0c2',.8),e,14); lathe([[.012,0],[.001,.07]],(0,0,0),mm('bk','222630',.4),12,e).matrix_local=Matrix.Translation((.13,0,.025))@Matrix.Rotation(rad(90),4,'Y'); W_=[]
        mesh('tl',[[-.08,-.02,0],[-.08,.02,0],[-.19,.035,0],[-.19,-.035,0]],[[0,1,2,3]],mm('bk','222630',.4),parent=e)
        for s_ in(-1,1): p=empty((0,s_*.03,.02),parent=e); mesh('wg',[[.055,0,0],[-.055,0,0],[-.075,s_*.12,.0],[-.02,s_*.22,.0],[.035,s_*.17,0],[.06,s_*.08,0]],[[0,1,2],[0,2,3],[0,3,4],[0,4,5]],dk,smooth=False,parent=p); W_.append((p,s_))
        BR.append((e,W_))
    def pose(t):
        u=t/D; z=key(t,[(0,0),(D,1)]); g((-3.6+1.9*z,-12.6+6.7*z,-.1+4.0*z),(.45-.45*z,0,2.9+1.0*z))
        for i,(e,W_) in enumerate(BR):
            q=min(1,max(0,(t-1.9-.28*i)/2.9)); e.location=(-3.3+3.05*q+.25*i,-1.75-.35*i+.3*q,3.2+1.35*q+.22*math.sin(q*9+i)-.25*i); e.rotation_euler=(0,-.25-.2*math.cos(q*9+i),.12*i); 
            for p,s_ in W_: p.rotation_euler=(s_*.95*math.sin(t*26+i*1.7),0,0)
if NAME=='s3':                                             # it likes the foam; then a twig: a nest
    c2=say(2,'perfect')-.12; b=Bird(gaze=(.9,.15),lid=.72,brow=4); b2=Bird(at=(-.12,.98,-.62),gaze=(1.1,.2),lid=.66,brow=2); w=Wall([(.50,.70,.17),(1.55,.05,.15),(1.3,1.55,.2),(2.1,.85,.16)]+[(x+3.2,z,r) for x,z,r in HOLES[:4]]); land(-3.2,60,-60,-26,22); [setattr(o,'location',(o.location.x,-o.location.y,o.location.z)) for o in bpy.data.objects if o.data and o.data.name.startswith('Plane') and abs(o.location.y)>1]; clouds([(8,-85,19,1.5),(-9,-85,24,1.3)]); sky(); sun((54,0,202),4.6,(1,.92,.78),2.0); sun((62,0,25),3.0,(1,.72,.42),3); stack(2.0,(2.2,-30,-1.2)).rotation_euler=(0,0,math.pi); tp=say(2,'soft'); bits=Bits([(tp,26,.8,(.50,.52,.70),1),(tp+.35,12,.6,(.50,.52,.70),1)]); g=cam(34)
    tw=mm('twig','8a5a32',.8); st=mm('straw','d9b45a',.8); TW=[]
    for bb in(b,b2):
        for i in range(9): y=R.normal()*.022; a=R.normal()*.07; TW.append((tube([[.86+R.normal()*.03,-.22-R.random()*.12,.02+y+a],[.88+R.normal()*.03,0,-.012+y*.5],[.86+R.normal()*.03,.22+R.random()*.12,.02+y-a]],[.007,.015,.006],tw if i%3 else st,bb.head,8),bb))
    UP=[(.15,0),(.9,1),(1.9,1),(2.5,0)]
    def pose(t):
        if t<c2:
            u=key(t,UP); hit=key(t,[(tp-.55,.75),(tp-.2,1.0),(tp,0),(tp+.14,.45),(tp+.35,0),(tp+.7,.55)]); b.pose(t,back=hit,yaw=38-6*u,pitch=-2-30*u,roll=-6,blink=-.55*u-.2 if t<tp-.1 else key(t,[(tp-.05,0),(tp,.7),(tp+.1,0),(tp+.35,.6),(tp+.5,-.3)])); b2.show(False); g((-.55+.2*t/c2,4.9-.6*t/c2,.40),(.10,0,.92),4.35-.6*t/c2)
        else:
            q=t-c2; b2.show(True); nod=math.sin(q*9)*7; b.pose(t,back=.9,yaw=62,pitch=-2+nod,roll=-12,blink=key(q,[(.55,-.1),(.63,1),(.72,1),(.8,-.1)])); b2.pose(t,back=.9,yaw=58,pitch=-4-nod,roll=10,blink=key(q,[(.95,-.1),(1.03,1),(1.12,1),(1.2,-.1)])); g((-.75,5.3-.25*q,.10),(.08,.2,.42),4.6-.25*q)
        for o,bb in TW: o.hide_render=t<c2
        k=0 if t<tp else .55 if t<tp+.35 else .75 if t<c2 else 1; w.set([k,1 if t>=c2 else 0]+[1 if t>=c2 else 0]*2+[0]*4); bits.pose(t)
if NAME=='s4':                                             # hole after hole
    b=[Bird(at=(-.02,-.62,.12)),Bird(at=(-.02,.70,-.80)),Bird(at=(-.02,.62,1.55))]; HP=[(-.62,.72+.12-.02),(.70,-.10),(.62,2.25)]; pts=[]; rr=np.random.default_rng(8)
    while len(pts)<70:
        p=(rr.uniform(-2.0,2.0),rr.uniform(-2.6,3.7),rr.uniform(.07,.17))
        if all(math.hypot(p[0]-q[0],p[1]-q[1])>(p[2]+q[2])*1.35 for q in pts+[(*h,.17) for h in HP]) and not any(abs(p[0]-h[0])<.42 and -1.3<p[1]-h[1]<.25 for h in HP): pts.append(p)
        elif rr.random()<.0005: break
        if len(pts)>=58: break
    w=Wall([(*h,.17) for h in HP]+pts,n=1100,span=.85,lo=-4.2,hi=5.4); sky(); sun((52,0,-60),4.6,(1,.92,.78),2.0); sun((70,0,-120),1.2,(1,.8,.6),6); g=cam(34,1.4); PH=[np.arange(.10+.05*i,D-.2,.27+.02*i) for i in range(3)]; TH=np.sort(.2+(D-1.0)*(np.arange(len(pts))/len(pts))**.75); rr.shuffle(TH); ev=sorted([(t_,p) for t_,p in zip(TH,pts)]); 
    bits=Bits([(h,5,.55,(.50,HP[i][0],HP[i][1]),(1 if k%2 else -1)) for i in range(3) for k,h in enumerate(PH[i])]+[(t_,3,.5,(.50,p[0],p[1]),1 if i%2 else -1) for i,(t_,p) in enumerate(ev)],.5)
    def pose(t):
        for i,q in enumerate(b): bk=key(t,peck(list(PH[i]),.8,first=.8)); q.pose(t,back=float(bk),yaw=(8,-10,6)[i],pitch=-2,roll=(5,-6,4)[i],blink=float(max(0,.7-bk*2)))
        w.set([min(1,.3+t/2) for _ in HP]+[min(1,max(0,(t-a)/.09)) for a in TH]); bits.pose(t); u=key(t,[(0,0),(D,1)]); sh=.010*math.sin(t*60)*(t<D-.5); g((-4.9-4.0*u,-.9+.55*u,.75+sh),(.6,-.05,.62+sh),4.7+4.0*u)
if NAME=='s5':                                             # the patch falls off
    tw_=say(4,"it")-.02; b=Bird(at=(-.12,.0,-.55),gaze=(.9,-.2)); w=Wall([(-1.02,.92,.24)]+[(x,z,r) for x,z,r in HOLES if math.hypot(x+1.02,z-.92)>.5 and not(-1.6<x<-.6 and z<.7)]); land(); far_shuttle(); clouds(CL); sky(); day(); g=cam(34)
    hx,hz=-1.02,.92; an=hx/4.2; ct=A([4.8-4.27*math.cos(an),4.27*math.sin(an),hz]); nrm=A([-math.cos(an),math.sin(an),0]); 
    P_=empty(tuple(ct)); a=np.linspace(0,2*np.pi,60,endpoint=False); rs=np.linspace(0,1,14); base_=.34*(1+.07*np.sin(3*a+1)+.05*np.sin(5*a)); RR=rs[:,None]*base_[None]; h_=.085*(1-rs[:,None]**6)*(1+.05*np.sin(5*a[None]+3*rs[:,None])); V_=np.stack([-h_-0*RR,RR*np.cos(a)[None],RR*np.sin(a)[None]],-1).reshape(-1,3); q=np.arange(14*60).reshape(14,60); mesh('patch',V_,np.stack([q[:-1],np.roll(q,-1,1)[:-1],np.roll(q,-1,1)[1:],q[1:]],-1).reshape(-1,4),mm('patch','fff0b8',.55),parent=P_); lathe([[.33,-.02],[.33,.03],[.001,.03]],(0,0,0),mm('patch','fff0b8',.55),60,P_).rotation_euler=(0,rad(-90),0)
    yaw_=math.atan2(-nrm[1],-nrm[0]); P_.rotation_euler=(0,0,yaw_); TR=empty(tuple(ct),(0,0,math.degrees(yaw_))); mt=mm('trowel','c9ced6',.22,Metallic=1.); wd=mm('handle','d2452f',.45,Coat_Weight=.6)
    box((-.115,0,.0),(.022,.62,.30),mt,TR,.01); tube([[-.13,.05,.0],[-.34,.02,.02],[-.36,-.22,.0]],[.024,.026,.024],mt,TR); tube([[-.36,-.18,.0],[-.37,-.44,-.02],[-.37,-.80,-.06]],[.052,.062,.050],wd,TR)
    fell=tw_+.10; bits=Bits([(fell+.02,10,.4,(ct[0]-.1,ct[1],hz-.2),-1)],9)
    def pose(t):
        b.pose(t,back=.9,yaw=key(t,[(0,-46),(1.2,-42),(fell+.1,-44),(fell+.35,-40),(fell+.65,-80)]),pitch=key(t,[(0,-26),(fell+.08,-26),(fell+.40,14),(fell+.70,-4)]),roll=key(t,[(0,8),(fell+.5,8),(fell+.75,16)]),blink=key(t,[(.7,0),(.78,1),(.84,1),(.92,0),(fell+.86,0),(fell+.94,1),(fell+1.0,1),(fell+1.1,0)]))
        ins=key(t,[(0,1),(.45,0),(1.45,0),(1.95,2.6)]); wob=.10*math.sin(t*11)*(ins<.05); o=Vector(tuple(nrm))*(1.15*ins); TR.location=Vector(tuple(ct))+o+Vector((0,wob*.6-.75*ins,wob+.25*ins)); TR.rotation_euler=(rad(6*math.sin(t*11)*(ins<.05)),0,yaw_)
        on=t<.45; q=max(0,t-fell); P_.location=(Vector(tuple(ct))+(o+Vector((0,-.75*ins,.25*ins)) if on else Vector((0,0,0))))+Vector(tuple(nrm))*(.35*q)+Vector((0,-.25*q,-min(.10,max(0,(t-fell+.45))*.22)-3.6*q*q)); P_.rotation_euler=(rad(150*q),rad(-60*q-(6*max(0,min(1,(t-fell+.4)/.4)))),yaw_)
        w.set([1]+[1]*(len(w.holes)-1)); bits.pose(t); g((-.80+.05*t,-5.2+.10*t,.34),(.20,-.1,.70),4.55)
if NAME=='s6':                                             # the shuttle goes home; the bird watches from a post
    tb=say(5,'because'); b=Bird(at=(-.10,0,-.10),gaze=(.75,-.25),lid=.52,brow=16); po=mm('post','94683f',.85); nt=po.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(9,9,.9); no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.2; no.inputs['Detail'].default_value=8; bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.8; bu.inputs['Distance'].default_value=.05; rr_=nt.nodes.new('ShaderNodeValToRGB'); rr_.color_ramp.elements[0].position=.35; rr_.color_ramp.elements[0].color=(*lin('5e3f26'),1); rr_.color_ramp.elements[1].position=.65; rr_.color_ramp.elements[1].color=(*lin('b98a58'),1); nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],no.inputs['Vector']); nt.links.new(no.outputs[0],bu.inputs['Height']); nt.links.new(no.outputs[0],rr_.inputs[0]); nt.links.new(rr_.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']); nt.links.new(bu.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal']); lathe([[.34,-6],[.34,.30],[.30,.36],[.001,.38]],(.74,0,0),po,40); beams([((.95,0,.08),(9,1.0,.12),.14),((.95,0,-.62),(9,1.0,-.57),.14)],po)
    S_=empty((-4.0,24,-1.55),s=1.25); q=stack(); q.parent=S_; platform(S_); cr=mm('crawler','6f7884',.7); box((.2,.1,-1.02),(3.7,3.1,.40),cr,S_,.03); TK=[]
    for x in(-1.25,1.65):
        for y in(-1.25,1.45): box((x,y,-1.42),(1.05,.62,.40),mm('trk','2c3038',.8),S_,.12); [TK.append(box((x-.5+.125*i,y-.32,-1.42),(.05,.03,.40),mm('trk2','4b515c',.6),S_)) for i in range(9)]
    H=empty((13.2,44,-3.8)); wb=mm('vab','eceef0',.7); box((0,0,7.0),(15,12,14),wb,H,.05); [box((x,-6.03,5.9),(1.9,.1,11.8),mm('door','5b6470',.7),H) for x in(-3.4,3.0)]; box((0,-6.03,13.0),(15,.12,.5),mm('strip','3d4550',.7),H); [box((x,-6.03,7),(.35,.12,14),mm('strip','3d4550',.7),H) for x in(-7.3,-.2,7.3)]
    land(-3.8,40,40,60,34); box((3,24,-3.72),(80,7.5,.1),mm('road','d8c7a0',.95)); clouds([(-13,85,20,1.3),(3,85,25,1.6)]); sky(); day(4.2); g=cam(34,2.2)
    def pose(t):
        u=t/D; S_.location=(-2.7+2.7*u,24,-1.85+.012*math.sin(t*21)); S_.rotation_euler=(0,rad(.35*math.sin(t*3.2)),0)
        for i,o in enumerate(TK): x0=(-1.25 if (i//18)==0 else 1.65); o.location.x=x0-.5+((.125*(i%9)-t*.35)%1.05)
        b.pose(t,back=.9,yaw=key(t,[(0,6),(.6,6),(1.7,-2),(tb,-2),(tb+.35,-74)]) if t<9 else 0,pitch=key(t,[(0,-6),(tb,-6),(tb+.35,-2)]),roll=key(t,[(tb,0),(tb+.4,14)]),blink=key(t,[(.8,0),(.88,1),(.94,1),(1.02,0),(tb,0),(tb+.12,1),(tb+.28,0),(tb+.80,0),(tb+.88,1),(tb+.95,1),(tb+1.05,0)]))
        z=key(t,[(tb-.1,0),(tb+.5,1)]); g((-.55,-5.6+1.2*z,.55+.05*z),(-.10+.14*z,0,.52+.24*z),20-15.9*z if False else key(t,[(tb-.1,16),(tb+.35,4.15)]))
if NAME=='s7':                                             # the balloon with the scary eyes
    te=say(6,'balloons')-.12; b=Bird(gaze=(1.0,-.35),lid=.62,brow=6); w=Wall([(x,z,r*.0+.001) for x,z,r in HOLES[:1]]); far_shuttle((2.9,34,-1.2),2.0); land(); clouds(CL); sky(); day(); g=cam(34)
    B_=empty((-1.05,.55,2.6)); yel=mm('ball','ffd21f',.16,Coat_Weight=1.); 
    a=np.linspace(-1,1,80); lathe([[max(.0005,.78*(math.sqrt(max(0,1-q*q)) if q>0 else (1-abs(q)**2.1)**.75)),q*(.80 if q>0 else .92)] for q in a],(0,0,0),yel,96,B_); lathe([[.001,0],[.05,-.02],[.075,-.11],[.001,-.10]],(0,0,-.90),yel,30,B_)
    def disc(dir_,r0,r1,m,lift): 
        d=nz(A(dir_,float)); x=nz(np.cross(d,[0,0,1.])); y=np.cross(d,x); rs=np.linspace(r0,r1,10); an=np.linspace(0,2*np.pi,64,endpoint=False); v=[]
        for r_ in rs:
            for q in an: p=nz(d+(x*math.cos(q)+y*math.sin(q))*r_); s_=np.sqrt(1/((p[0]/.785)**2+(p[1]/.785)**2+(p[2]/.80)**2)); v.append(p*(s_+lift))
        q=np.arange(640).reshape(10,64); mesh('eye',v,np.stack([q[:-1],np.roll(q,-1,1)[:-1],np.roll(q,-1,1)[1:],q[1:]],-1).reshape(-1,4),m,parent=B_)
    for s_ in(-1,1):
        dr=(s_*.44,-1,.10)
        for r0,r1,m,l in((0,.40,mm('wht','ffffff',.3),.006),(0,.30,mm('red','e0201c',.3),.012),(0,.165,mm('blk','0c0c10',.12,Coat_Weight=1.),.018)): disc(dr,r0+.001,r1,m,l)
    rp=tube([[0,0,-.90],[.03,0,-1.8],[-.02,0,-2.9],[0,0,-4.4]],[.012,.012,.012,.012],mm('rope','f2efe6',.9),B_,8)
    def pose(t):
        q=t-te; k=key(t,[(te-.35,0),(te+.05,1.12),(te+.2,.95),(te+.34,1.0)]); B_.scale=(max(.001,k),)*3; B_.location=(-1.02+.05*math.sin(t*2.1),.95,key(t,[(te-.35,.6),(te+.12,2.02),(te+.35,1.9)])+.04*math.sin(t*2.7)); B_.rotation_euler=(rad(4*math.sin(t*1.9)),rad(6*math.sin(t*2.3)),rad(key(t,[(0,0),(te+.4,0),(te+1.1,26)])+5*math.sin(t*1.7)))
        for o in B_.children: o.hide_render=k<.01
        h=[.35,.6,.85,1.5,1.75] ; bk=key(t,peck([x for x in h if x<te-.3],.6,first=.7)+[(te-.25,.8),(te+.12,1.0),(te+.25,2.1),(te+.45,1.7)]); b.pose(t,back=bk,yaw=key(t,[(te-.1,-34),(te+.16,-120)]),pitch=key(t,[(te,-2),(te+.2,-30)]),roll=key(t,[(te,6),(te+.2,0)]),blink=key(t,[(te-.1,0),(te+.02,.9),(te+.16,-.85)]),lean=9)
        z=key(t,[(te-.45,0),(te+.08,1)]); sh=.03*math.exp(-max(0,q)*7)*math.sin(q*60)*(q>0); g((-.75-.25*z,-4.9-1.5*z,.34+.2*z+sh),(.12-.40*z,0,.86+.48*z+sh),4.3+1.55*z)
if NAME=='s8':                                             # nose to nose with a plastic owl
    b=Bird(at=(-.55,0,0),gaze=(1.2,-.1),lid=.50,brow=18); land(-1.4,60,12,40,20); clouds(CL); sky(); day(); far_shuttle((-7.5,34,-1.2),2.0); g=cam(34)
    O_=empty((1.0,.30,-.10),(0,0,205)); po=mm('post','94683f',.85); lathe([[.17,-3],[.17,-.16],[.14,-.12],[.001,-.11]],(.20,0,0),po,30); pl=mat('owl',rough=.22,attr='Col',Coat_Weight=.8); bd=lambda p: smin(smin(ell(p,(0,0,-.12),(.42,.44,.62)),ell(p,(.02,0,.52),(.40,.46,.36)),.14),smin(ell(p,(-.02,-.30,.86),(.10,.10,.20)),ell(p,(-.02,.30,.86),(.10,.10,.20)),.02),.07); v,f=iso(bd,(-.8,-.8,-1),(.8,.8,1.3),.018); x,y,z=v.T
    c=np.broadcast_to(lin("8a5a34"),v.shape).copy(); ch=ss(.12,.20,x)*(z<.20)*(np.abs(y)<.34); sc_=(np.sin(z*34)*.5+.5>np.abs(np.sin(y*17+np.floor(z*5.41)*1.57))*.9); c=mixc(c,np.broadcast_to(lin("f0d7a4"),v.shape),ch*1.); c=mixc(c,np.broadcast_to(lin("6d4224"),v.shape),ch*sc_*.75); disc_=np.exp(-((np.hypot(np.abs(y)-.19,(z-.55))/.215)**8))*(x>.0); c=mixc(c,np.broadcast_to(lin("e9c58e"),v.shape),disc_); mesh('owl',v,f,pl,c,parent=O_)
    for s_ in(-1,1): ball((.285,s_*.185,.56),(.10,.150,.150),mm('oy','ffc400',.08,Coat_Weight=1.),O_); ball((.345,s_*.180,.56),(.065,.085,.085),mm('blk','0c0c10',.05,Coat_Weight=1.),O_); ball((.405,s_*.180+.03,.60),.020,glow('gl2','ffffff',2),O_,16); tube([[-.05,s_*.42,.10],[-.10,s_*.47,-.25],[-.20,s_*.36,-.66]],[.10,.15,.04],mm('owlw','6d4224',.25,Coat_Weight=.8),O_,20)
    lathe([[.07,0],[.05,.08],[.001,.2]],(0,0,0),mm('obk','2b2622',.3,Coat_Weight=.6),24,O_).matrix_local=Matrix.Translation((.36,0,.47))@Matrix.Rotation(rad(150),4,'Y'); lathe([[.5,0],[.5,.10],[.001,.10]],(0,0,-.80),mm('base','3d4550',.5),50,O_)
    ra=mm('steel','8b929c',.6); beams([((-6,.42,-1.02),(6,.42,-1.02),.36)],ra)
    def pose(t):
        O_.rotation_euler=(0,rad(1.5*math.sin(t*9)*math.exp(-t*2.2)),rad(203)); b.pose(t,back=key(t,[(0,1.0),(.25,1.0),(.9,.25),(D,.12)]),yaw=-26,pitch=key(t,[(0,-6),(.9,2)]),roll=key(t,[(0,4),(.9,16),(1.45,16),(1.8,-6)]),blink=key(t,[(.9,0),(1.02,1),(1.12,1),(1.24,0),(1.5,0),(1.58,1),(1.64,1),(1.74,0)]),lean=5); g((-.03+.05*t,-6.1+.40*t,.50),(.11,0,.36),5.85-.40*t)
if NAME=='s9':                                             # through the binoculars: day, then night
    tn=say(8,'night')-.10; b=Bird(gaze=(.75,-.3)); w=Wall([(-.50,.70,.17)]+HOLES); S_=stack(2.0,(1.0,30,-1.2)); land(); clouds(CL); rp,bg=sky(); s1,s2=day(); mo=sun((50,0,-30),0,(.55,.70,1),1.5); g=cam(34,1.2); e=rp.color_ramp.elements; DAY=[tuple(q.color) for q in e]; NI=[(*lin("33508f"),1),(*lin("20396f"),1),(*lin("0a1430"),1)]; bits=Bits([(h,8,.7,(.50,-.52,.70),-1) for h in(.35,.62)]); mn=ball((-10.5,84,27),2.6,glow('moon','fff3cf',1.6)); stars=[ball((R.uniform(-22,14),88,R.uniform(9,40)),R.uniform(.05,.13),glow('star','ffffff',2.5),seg=8) for _ in range(90)]
    def pose(t):
        n=key(t,[(tn-.16,0),(tn+.10,1)]); s1.data.energy=4.6*(1-n); s2.data.energy=3*(1-n)+.25*n; mo.data.energy=1.9*n; bg.inputs[1].default_value=1.15-.45*n
        for q,a_,b_ in zip(e,DAY,NI): q.color=[x+(y-x)*n for x,y in zip(a_,b_)]
        for o in stars+[mn]: o.hide_render=n<.5
        for o in b.gl: o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.2
        b.pose(t,back=key(t,[(0,.6),(.35,0),(.48,.6),(.62,0),(.85,.6),(1.15,.85)]),yaw=key(t,[(.95,-34),(1.25,-80)]),roll=key(t,[(.9,6),(1.3,14)]),blink=key(t,[(1.5,0),(1.58,1),(1.64,1),(1.74,0),(tn+.35,0),(tn+.42,1),(tn+.48,1),(tn+.56,0)])); w.set([.5 if t<.35 else .8 if t<.62 else 1]+[1]*12); bits.pose(t); g((-.75+.03*math.sin(t*2.1),-5.6+.03*math.sin(t*1.7),.40+.03*math.sin(t*2.9)),(.02+.05*math.sin(t*1.9),0,.62+.05*math.sin(t*2.5)),5.0,40)
if NAME=='s10':                                            # it flies
    S_=stack(); T_=tower(); platform(); land(-.95,60,14,50,30); clouds([(-9,60,16,1.2),(8,70,24,1.6)]); sky(); sun((54,0,-35),3.9,(1,.92,.78),1.5); sun((62,0,155),2,(1,.72,.42),3); g=cam(34,None); FL=[]
    for x,y,k in((-.635,0,1),(.635,0,1),(0,-.96,.42),(-.13,-.74,.42),(.13,-.74,.42)):
        for r,l,h,e in((.17,3.0,'ffb02e',5),(.11,2.3,'fff3c0',9)): o=lathe([[.001,0],[r*.75,-.02],[r,-l*.18],[r*.8,-l*.45],[r*.35,-l*.8],[.001,-l]],(0,0,0),glow(h,h,e),30,S_); o.location=(x,y,(-.1 if k==1 else .30)); FL.append((o,k))
    sm=mat('smoke',(.62,.62,.64),1); sm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.62,.28,1); sm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.06; PF=[]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1,location=(0,0,-99)); b0=bpy.context.object; v=np.empty(len(b0.data.vertices)*3,'f4'); b0.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); v*=(1+.10*noise(v,.7,4))[:,None]; b0.data.vertices.foreach_set('co',v.ravel()); b0.data.materials.append(sm); bpy.ops.object.shade_smooth()
    t0_=.35
    for i in range(420):
        o=bpy.data.objects.new('p',b0.data); bpy.context.collection.objects.link(o); th=t0_-.3+R.random()*3.6 if i>70 else t0_-.3+R.random()*.5; PF.append((o,th,R.choice([-1,1]),R.random(4),R.normal(size=3)))
    lt=bpy.data.lights.new('f','POINT'); lt.color=(1,.6,.25); lt.shadow_soft_size=.5; lo=bpy.data.objects.new('f',lt); bpy.context.collection.objects.link(lo); lo.parent=S_; lo.location=(0,-.5,-1.2)
    HT=lambda t: max(0,t-t0_)**2*.62
    def pose(t):
        h=HT(t); S_.location=(0,0,h); on=t>t0_-.25; fl=1+.10*math.sin(t*83)+.06*math.sin(t*131)
        for o,k in FL: o.hide_render=not on; o.scale=(k*fl if k<1 else fl,k*fl if k<1 else fl,(.55 if k<1 else 1)*fl*min(1,max(.05,(t-t0_+.3)*2)))
        lt.energy=260*on*fl
        for o,th,sd,r,nr in PF:
            d=t-th; o.hide_render=bool(d<=0)
            if d<=0: continue
            zz=HT(th); low_=max(0,1-zz/1.5); sp=low_*(2.6+3.2*r[0]); q=(1-math.exp(-d*1.7)); o.location=(sd*(.55+sp*q*1.3)*(.3+.7*low_)+nr[0]*.18*(1+d),.2+nr[1]*(.3+1.1*q*low_)-sp*q*.35*(r[3]>.5),max(-.75,zz-2.0*(1-low_)-.4)+low_*(.25+1.0*r[2]*q)+nr[2]*.12); z=(.16+.34*r[1]+(.55+.5*low_)*q*(.5+.6*r[2])); o.scale=(z,)*3; o.rotation_euler=tuple(nr*2+d*.25*nr[::-1])
        sh=.035*on*min(1,(t-t0_+.3))*max(.25,1-h*.12); z=min(h,9); g((-3.0+sh*math.sin(t*71),-13.6,1.0+.25*z+sh*math.sin(t*57)),(.35,0,3.0+.72*z+sh*math.sin(t*63)))
if NAME=='s11':                                            # space, then the bird: and the film begins again
    c2=say(10,'just')-.10; g=cam(34); rp,bg=sky("02040c","02040c","02040c",.6); O2=empty(); orb=orbiter(O2)
    ea=mat('earth',rough=.55); nt=ea.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); n1=nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=2.6; n1.inputs['Detail'].default_value=10; r1=nt.nodes.new('ShaderNodeValToRGB'); q=r1.color_ramp.elements; q[0].position=.50; q[0].color=(*lin("0f56b8"),1); q[1].position=.60; q[1].color=(*lin("6f9a48"),1); x=q.new(.53); x.color=(*lin("2f9bd0"),1); x=q.new(.545); x.color=(*lin("c9b57a"),1); n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=5.5; n2.inputs['Detail'].default_value=14; n2.inputs['Distortion'].default_value=.25; r2=nt.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position=.50; r2.color_ramp.elements[1].position=.66; mx=nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[2].default_value=(1,1,1,1)
    for n_ in(n1,n2): nt.links.new(tc.outputs['Object'],n_.inputs['Vector'])
    nt.links.new(n1.outputs[0],r1.inputs[0]); nt.links.new(n2.outputs[0],r2.inputs[0]); nt.links.new(r1.outputs[0],mx.inputs[1]); nt.links.new(r2.outputs[0],mx.inputs[0]); nt.links.new(mx.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']); E_=ball((2,46,-44),40,ea,seg=256)
    at=mat('air',(0,0,0),1); nt=at.node_tree; lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.25; em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(*lin("6fb8ff"),1); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); ms=nt.nodes.new('ShaderNodeMixShader'); mp=nt.nodes.new('ShaderNodeValToRGB'); q=mp.color_ramp.elements; q[0].position=.55; q[1].position=.93; q[1].color=(.8,.8,.8,1); x=q.new(1.); x.color=(0,0,0,1); nt.links.new(lw.outputs['Facing'],mp.inputs[0]); nt.links.new(mp.outputs[0],ms.inputs[0]); nt.links.new(tr.outputs[0],ms.inputs[1]); nt.links.new(em.outputs[0],ms.inputs[2]); nt.links.new(ms.outputs[0],[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0].inputs[0]); A_=ball((2,46,-44),40.9,at,seg=128)
    ST=[ball((R.uniform(-60,60),130,R.uniform(-5,95)),R.uniform(.08,.24),glow('star','ffffff',3),seg=8) for _ in range(200)]; ss1=sun((50,0,-50),4.6,(1,.96,.9),.6); ss2=sun((70,0,120),.8,(.5,.7,1),4); SPACE=[o for o in bpy.data.objects if o.type!='CAMERA']
    b=Bird(); w=Wall([(-.50,.70,.17)]+HOLES); far_shuttle(); land(); clouds(CL); day(); GROUND=[o for o in bpy.data.objects if o.type!='CAMERA' and o not in SPACE]; e=rp.color_ramp.elements; DAY=[(*lin(h),1) for h in("ffe9c4","6fc0ff","0b63d6")]
    def pose(t):
        sp=t<c2
        for o in SPACE: o.hide_render=not sp
        for o in GROUND: o.hide_render=sp
        for q,d in zip(e,DAY): q.color=(*lin("02040c"),1) if sp else d
        bg.inputs[1].default_value=.6 if sp else 1.15; sc.camera.data.dof.use_dof=not sp
        if sp: O2.location=(-.2+.35*t,0,.15); O2.rotation_euler=(rad(-18),rad(62+4*t),rad(16+3*t)); orb.location=(0,0,-1.8); E_.rotation_euler=(.35,.2,.25+.02*t); g((-.6,-7.6+.35*t,.9),(0,0,.35))
        else: q=t-c2; w.set([0]+[1]*12); tt=q-(D-c2)+.02; b.pose(tt+.42,back=key(q,[(0,.55),(.35,.7),(D-c2-.12,1.25),(D-c2,.05)]),yaw=key(q,[(0,-62),(.22,-62),(.42,-34)]),roll=key(q,[(0,12),(.45,6)]),blink=key(q,[(0,0),(D-c2,0)])); g((-.75,-4.9,.34),(.12,0,.86),4.35)
setup(Wd,Hh,SP,EX); os.makedirs(OUT,exist_ok=True); arg=sys.argv[6] if len(sys.argv)>6 else ''
FR=[min(N-1,round(float(x)*FPS)) for x in arg.split(',')] if arg else range(N); print('BUILT',NAME,round(time.time()-T0 if NAME!='s1' else 0),flush=True)
for n in FR:
    f=f'{OUT}/{NAME}_{n:04d}.png'
    if os.path.exists(f): continue
    pose(n/FPS); bpy.context.view_layer.update(); sc.render.filepath=OUT+f'/tmp_{NAME}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); os.replace(OUT+f'/tmp_{NAME}.png',f); print('FRAME',NAME,n,round(time.time()-t0,1),flush=True)
