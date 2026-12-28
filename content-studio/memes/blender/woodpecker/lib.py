import os,sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'bird.py')).read())
import bmesh
from scipy.interpolate import CubicSpline
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
rad=math.radians
def key(t,k):
    if t<=k[0][0]: return k[0][1]
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<=b: u=(t-a)/max(b-a,1e-6); u=u*u*(3-2*u); return x+(y-x)*u if not isinstance(x,tuple) else tuple(p+(q-p)*u for p,q in zip(x,y))
    return k[-1][1]
class Bird:
    def __init__(s,at=(-.10,0,0),turn=0,scale=1,lid=.52,brow=20,gaze=(.75,-.25)):
        old=set(bpy.data.objects); s.base=empty(at,(0,0,turn),None,scale); s.root,s.head=flicker((0,0,0),(0,0,0),1,lid=lid,brow=brow,gaze=gaze); s.root.parent=s.base; new=[o for o in bpy.data.objects if o not in old]
        s.lids=[o for o in new if o.get('lid')]; s.gl=[o for o in new if o.type=='MESH' and o.data.materials and o.data.materials[0].name.startswith('gl')]; s.b={o.name:o.rotation_euler.to_quaternion() for o in s.lids}; s.all=new; s.seed=len(bpy.data.objects)%7
    def pose(s,t,back=0,yaw=-34,pitch=-2,roll=6,blink=0,lean=10,up=0):
        w=s.seed; pv=Matrix.Translation((.65,0,-.36)); s.root.matrix_basis=pv@Matrix.Rotation(rad(-lean*back),4,'Y')@pv.inverted()@Matrix.Translation((-.10*back,0,up+.008*math.sin(t*7+w)))
        s.head.location=(.12-.09*back,0,.76+.02*back); s.head.rotation_euler=[rad(v) for v in(roll+math.sin(t*2.3+w),pitch-3.5*back+1.2*math.sin(t*5+w),yaw+1.5*math.sin(t*3.1+w))]
        for o in s.lids:
            g=Vector(o['g']); q=s.b[o.name]; u=q@Vector((0,0,1)); tgt=(g*.93+u*.25) if blink>=0 else (u*.6-g*.8); full=u.rotation_difference(tgt.normalized())@q; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q.slerp(full,min(1,abs(blink))); o.scale=(1+.13*max(0,blink),)*3
        for o in s.gl: o.hide_render=bool(blink>.45)
    def show(s,on):
        for o in s.all: o.hide_render=not on
def foam_mat():
    m=mat('foam',rough=.95,attr='Col'); nt=m.node_tree; no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=26; no.inputs['Detail'].default_value=9; bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.55; bu.inputs['Distance'].default_value=.03; nt.links.new(no.outputs[0],bu.inputs['Height']); nt.links.new(bu.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal']); tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],no.inputs['Vector']); return m
class Wall:
    """the tank: orange foam whose holes can grow. a hole: (along, up, radius)"""
    def __init__(s,holes,RT=4.2,X0=.60,span=1.25,lo=-3,hi=4.2,n=900):
        s.RT,s.cx,s.holes=RT,X0+RT,holes; a=np.linspace(-span,span,n); z=np.linspace(lo,hi,n); s.AA,s.ZZ=np.meshgrid(a,z,indexing='ij'); s.arc=s.AA*RT; q=np.stack([s.arc,s.ZZ],-1).reshape(-1,2); sh=s.arc.shape
        s.nn=noise(q,1.6,4).reshape(sh); s.r0=RT+.03*noise(q,.35,3).reshape(sh); s.O=mixc(np.broadcast_to(lin("ff8a35"),sh+(3,)),np.broadcast_to(lin("e8641c"),sh+(3,)),ss(-.6,.8,noise(q,.5,4).reshape(sh)))
        g=np.arange(n*n).reshape(n,n); F=np.stack([g[:-1,:-1],g[1:,:-1],g[1:,1:],g[:-1,1:]],-1).reshape(-1,4); s.last=None; V,C=s.make([1]*len(holes)); s.o=mesh('tank',V,F,foam_mat(),C); s.last=tuple([1]*len(holes))
    def make(s,grow):
        dep=np.zeros_like(s.arc); rim=np.zeros_like(s.arc); da=s.arc[1,0]-s.arc[0,0]; dz=s.ZZ[0,1]-s.ZZ[0,0]
        for (hx,hz,hr),k in zip(s.holes,grow):
            if k<=.02: continue
            hr=hr*k; i=int((hx-s.arc[0,0])/da); j=int((hz-s.ZZ[0,0])/dz); w=int(hr*2.2/da)+2; u=int(hr*2.4/dz)+2; sl=np.s_[max(0,i-w):max(0,i+w),max(0,j-u):max(0,j+u)]
            if s.arc[sl].size==0: continue
            nn=s.nn[sl]; d=np.hypot(s.arc[sl]-hx,(s.ZZ[sl]-hz)*.92)/hr+.30*nn; dep[sl]=np.maximum(dep[sl],ss(1.05,.72,d)*(1+.25*nn)*hr*1.9); rim[sl]=np.maximum(rim[sl],np.exp(-((d-1.1)/.16)**2))
        r=s.r0-dep+.022*rim; V=np.stack([s.cx-r*np.cos(s.AA),r*np.sin(s.AA),s.ZZ],-1); O=mixc(s.O,np.broadcast_to(lin("ffe08c"),s.O.shape),np.clip(ss(.03,.12,dep)+.5*rim,0,1))*(1-.45*ss(.16,.38,dep))[...,None]; return V.reshape(-1,3),O.reshape(-1,3)
    def set(s,grow):
        grow=tuple(round(float(g),2) for g in grow)
        if grow==s.last: return
        s.last=grow; V,C=s.make(grow); me=s.o.data; me.vertices.foreach_set('co',V.astype('f4').ravel()); me.color_attributes['Col'].data.foreach_set('color',np.c_[C,np.ones(len(V))].astype('f4').ravel()); me.update(); s.o.update_tag()
CRUMB=None
def crumb(s):
    global CRUMB
    if CRUMB is None: CRUMB=mat('crumb',tuple(lin("ffc766")),.95)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=s,location=(0,0,-90)); o=bpy.context.object; v=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); v*=(1+.45*noise(v/s*.35+R.random(3)*9,1,3))[:,None]; o.data.vertices.foreach_set('co',v.ravel()); o.data.materials.append(CRUMB); return o
class Bits:
    """crumbs that fly when the beak hits: (time, how many, power, place, side the camera is on)"""
    def __init__(s,hits,wallx=.52):
        s.b=[]; s.wx=wallx
        for th,n,p,pl,sd in hits:
            for _ in range(n): s.b.append((crumb(.010+.034*R.random()**2.2*(1.25 if p>1 else 1)),th,A(pl)+R.normal(size=3)*.045,A([-(.5+1.6*R.random())*p,sd*(.35+1.1*R.random())*p,(-.5+1.7*R.random())*p]),R.random(3)*6,R.normal(size=3)*9))
    def pose(s,t):
        for o,th,p,v,r,sp in s.b:
            d=t-th; o.hide_render=bool(d<0 or d>1.7)
            if d>=0: x=p+v*d+A([0,0,-2.6])*d*d; x[0]=min(x[0],s.wx); o.location=x; o.rotation_euler=r+sp*d
def sky(top="0b63d6",mid="6fc0ff",low="ffe9c4",st=1.15):
    sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True; wt=sc.world.node_tree; bg=wt.nodes['Background'] if 'Background' in wt.nodes else wt.nodes.new('ShaderNodeBackground')
    tc=wt.nodes.new('ShaderNodeTexCoord'); se=wt.nodes.new('ShaderNodeSeparateXYZ'); wt.links.new(tc.outputs['Generated'],se.inputs[0]); rp=wt.nodes.new('ShaderNodeValToRGB'); wt.links.new(se.outputs[2],rp.inputs[0]); e=rp.color_ramp.elements; e[0].position=0; e[0].color=(*lin(low),1); e[1].position=.55; e[1].color=(*lin(top),1); x=e.new(.16); x.color=(*lin(mid),1); wt.links.new(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=st
    if not any(n.type=='OUTPUT_WORLD' and n.inputs[0].is_linked for n in wt.nodes): o=[n for n in wt.nodes if n.type=='OUTPUT_WORLD']; wt.links.new(bg.outputs[0],(o[0] if o else wt.nodes.new('ShaderNodeOutputWorld')).inputs[0])
    return rp,bg
def sun(rot,e,c,ang): d=bpy.data.lights.new('s','SUN'); d.energy=e; d.color=c; d.angle=rad(ang); o=bpy.data.objects.new('s',d); bpy.context.collection.objects.link(o); o.rotation_euler=[rad(q) for q in rot]; return o
def cam(lens=34,f=.95):
    c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(co); sc.camera=co; c.sensor_fit='VERTICAL'; c.sensor_height=24; c.lens=lens; c.clip_end=3000; c.dof.use_dof=f is not None
    if f: c.dof.aperture_fstop=f
    def go(eye,look,focus=None,lens=None,roll=0):
        e,l=Vector(eye),Vector(look); co.location=e; q=(l-e).to_track_quat('-Z','Y'); co.rotation_euler=(q.to_matrix()@Matrix.Rotation(rad(roll),3,'Z')).to_euler()
        if focus: c.dof.focus_distance=focus
        if lens: c.lens=lens
    return go
M={}
def mm(name,h,rough=.5,**k):
    if name not in M: M[name]=mat(name,tuple(lin(h)),rough,**k)
    return M[name]
def glow(name,h,e):
    if name not in M: m=mat(name,tuple(lin(h)),1); b=m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(*lin(h),1); b.inputs['Emission Strength'].default_value=e; M[name]=m
    return M[name]
def lathe(prof,loc,m,n=72,parent=None):
    P=A(prof,float); t=np.linspace(0,2*np.pi,n,endpoint=False); v=np.stack([P[:,None,0]*np.cos(t),P[:,None,0]*np.sin(t),np.broadcast_to(P[:,None,1],(len(P),n))],-1).reshape(-1,3)+A(loc); q=np.arange(len(P)*n).reshape(-1,n); o=mesh('l',v,np.stack([q[:-1],np.roll(q,-1,1)[:-1],np.roll(q,-1,1)[1:],q[1:]],-1).reshape(-1,4),m,parent=parent)
    e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=rad(40); return o
def beams(segs,m,parent=None):
    """many straight beams (from,to,thick) as one mesh"""
    V=[];F=[]
    for a,b,w in segs:
        a,b=A(a,float),A(b,float); d=nz(b-a); u=A([0,0,1.]) if abs(d[2])<.9 else A([1.,0,0]); x=nz(np.cross(d,u))*w/2; y=nz(np.cross(d,x))*w/2; k=len(V); V+= [p+s1*x+s2*y for p in(a,b) for s1,s2 in((-1,-1),(1,-1),(1,1),(-1,1))]; F+=[[k+i for i in f] for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    return mesh('beams',V,F,m,smooth=False,parent=parent)
def box(c,s,m,parent=None,bev=.0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c); o=bpy.context.object; o.scale=s; o.data.materials.append(m); o.parent=parent
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
    return o
def word(t,size,loc,rot,m,parent=None):
    cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.002; o=bpy.data.objects.new('t',cu); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=[rad(q) for q in rot]; cu.materials.append(m); o.parent=parent; return o
def orbiter(parent=None):
    """10 metres = 1. nose +z, belly +y, back -y (to the camera)"""
    O=empty(parent=parent); wh=mm('white','f4f5f6',.45); bk=mm('tile','1b1d22',.6); gr=mm('grey','b9bfc6',.5)
    zs=A([0,.12,.5,2.4,2.75,3.0,3.2,3.42,3.58,3.68,3.72]); hw=A([.25,.27,.28,.28,.275,.25,.21,.155,.095,.04,.004]); top=A([.30,.33,.33,.33,.33,.31,.23,.15,.09,.035,.004]); bot=A([.22,.24,.25,.25,.25,.24,.21,.16,.10,.045,.004])
    Z=np.r_[np.linspace(0,2.7,60),np.linspace(2.72,3.72,200)]; from scipy.interpolate import PchipInterpolator as Pi
    H,Tt,B=(Pi(zs,q)(Z) for q in(hw,top,bot)); n=240; a=np.linspace(0,2*np.pi,n,endpoint=False); ca,sa=np.cos(a),np.sin(a); ex=lambda q,p: np.sign(q)*np.abs(q)**p
    x=H[:,None]*ex(ca,.72); y=np.where(sa<0,Tt[:,None]*ex(sa,.85),B[:,None]*ex(sa,.5)); V=np.stack([x,y,np.broadcast_to(Z[:,None],x.shape)],-1); col=np.broadcast_to(lin("f4f5f6"),V.shape).copy(); dark=(y>.12*np.minimum(1,B[:,None]/.25))|(Z[:,None]>3.60); col[dark]=lin("1b1d22")
    win=(np.abs(Z[:,None]-3.24+.30*np.abs(x))<.045)&(y<-.05)&(y>-.26)&(np.abs(x)>.012)&(np.abs(np.abs(x)-.095)>.010); col[win]=lin("0a0c12")
    q=np.arange(len(Z)*n).reshape(-1,n); mesh('fus',V.reshape(-1,3),np.stack([q[:-1],np.roll(q,-1,1)[:-1],np.roll(q,-1,1)[1:],q[1:]],-1).reshape(-1,4),mat('fus',rough=.42,attr='Col',Coat_Weight=.2),col.reshape(-1,3),parent=O); mesh('bot',V[0],[list(range(i,i+1))+[ (i+1)%n,(n-i-2)%n,(n-i-1)%n] for i in range(0,n//2-1)],gr,smooth=False,parent=O)
    seam=mm('seam','8f979f',.7); beams([((0,-.333,.62),(0,-.333,2.62),.008)]+[((s_*.279,-.05,.62),(s_*.279,-.05,2.62),.008) for s_ in(-1,1)],seam,O)
    for zz in(.62,1.12,1.62,2.12,2.62): beams([((.28*math.cos(p)*.98,-.333*math.sin(p)-.001,zz),(.28*math.cos(p2)*.98,-.333*math.sin(p2)-.001,zz),.006) for p,p2 in zip(np.linspace(.35,2.79,16),np.linspace(.35,2.79,17)[1:])],seam,O)
    for s_ in(-1,1):                                       # the wings
        plan=A([[.24,.05],[.24,2.35],[.42,1.62],[.62,1.18],[1.17,.52],[1.19,.36],[1.12,.12],[.62,.02]]); th=A([.05,.05,.045,.04,.016,.012,.014,.035]); k=len(plan); T_=np.c_[plan[:,0]*s_,.13-th,plan[:,1]]; U_=np.c_[plan[:,0]*s_,.17+th*.4,plan[:,1]]
        bmw=bmesh.new(); a_=[bmw.verts.new(p) for p in T_]; b_=[bmw.verts.new(p) for p in U_]; bmw.faces.new(a_); f2=bmw.faces.new(b_); side=[bmw.faces.new((a_[i],a_[(i+1)%k],b_[(i+1)%k],b_[i])) for i in range(k)]; f2.material_index=1
        for i in(1,2,3): side[i].material_index=1
        bmesh.ops.recalc_face_normals(bmw,faces=bmw.faces); me=bpy.data.meshes.new('w'); bmw.to_mesh(me); o=bpy.data.objects.new('w',me); bpy.context.collection.objects.link(o); me.materials.append(wh); me.materials.append(bk); o.parent=O; b=o.modifiers.new('b','BEVEL'); b.width=.010; b.segments=2
        beams([((s_*.34,.075,.24),(s_*1.10,.100,.30),.008)],seam,O)
        pod=lathe([[.001,.98],[.06,.93],[.12,.76],[.135,.5],[.13,.1],[.10,-.02],[.001,-.02]],(0,0,0),wh,40,O); pod.location=(s_*.175,-.27,.0); lathe([[.03,0],[.05,-.06],[.065,-.14]],(s_*.18,-.30,-.02),bk,30,O)
    fin=A([[-.20,.05],[-.30,.98],[-.98,.16],[-1.02,-.14],[-.92,-.18],[-.33,.0]]); V=[];                                 # the tail
    for q_ in(-1,1): V+= [[q_*(.035 if y_>-.5 else .015),y_,z_] for y_,z_ in fin]
    bmw=bmesh.new(); vs=[bmw.verts.new(p) for p in V]; k=len(fin); bmw.faces.new(vs[:k]); bmw.faces.new(vs[k:]); [bmw.faces.new((vs[i],vs[(i+1)%k],vs[k+(i+1)%k],vs[k+i])) for i in range(k)]; bmesh.ops.recalc_face_normals(bmw,faces=bmw.faces); me=bpy.data.meshes.new('f'); bmw.to_mesh(me); o=bpy.data.objects.new('f',me); bpy.context.collection.objects.link(o); me.materials.append(wh); o.parent=O; b=o.modifiers.new('b','BEVEL'); b.width=.01; b.segments=2
    for x_,y_ in((0,-.16),(-.13,.06),(.13,.06)): lathe([[.045,.02],[.06,-.06],[.095,-.2],[.115,-.32],[.108,-.32],[.085,-.2],[.05,-.06],[.001,-.04]],(x_,y_,0),mm('bell','5d6168',.35,Metallic=.7),40,O)
    ink=mm('ink','1a1c22',.6); word('Discovery',.13,(.0,0,0),(0,0,0),ink,O).matrix_local=Matrix.Translation((.15,-.318,1.62))@Matrix.Rotation(rad(-27),4,'Z').inverted()@Matrix.Rotation(rad(90),4,'X')@Matrix.Rotation(rad(90),4,'Z'); word('USA',.2,(-.62,.068,.52),(90,0,0),ink,O); return O
def stack(k=1,at=(0,0,0),srb=True):
    """the whole shuttle, standing: tank, two boosters, orbiter in front (-y)"""
    S_=empty(at,s=k); f=mm('etank','ff8a35',.85); wh=mm('white','f4f5f6',.45)
    z=lambda pr: [[a,b+.80] for a,b in pr]; pr=[[.001,0],[.25,.03],[.38,.12],[.42,.26],[.42,2.95]]; lathe(z(pr),(0,0,0),f,96,S_); g=[]
    for i in range(60): g.append([.42+.008*(i%2),2.95+.0107*i])
    lathe(z(g),(0,0,0),mm('ribs','e8752a',.9),96,S_); u=np.linspace(0,1,24); lathe(z([[.42*max(.004,(1-q**1.9))**.86,3.60+1.22*q] for q in u]),(0,0,0),f,96,S_); lathe(z([[.022,4.70],[.018,4.86],[.001,4.92]]),(0,0,0),mm('grey','b9bfc6'),20,S_)
    for s_ in(-1,1):
        x=s_*.635; lathe([[.255,0],[.25,.02],[.195,.42],[.186,.46],[.186,3.95],[.180,3.98],[.115,4.40],[.05,4.55],[.001,4.57]],(x,0,0),wh,64,S_)
        for zz in(.62,1.55,2.45,3.35): lathe([[.186,0],[.193,.01],[.193,.05],[.186,.06]],(x,0,zz),mm('grey','b9bfc6'),64,S_)
        lathe([[.1875,0],[.1895,.004],[.1895,.13],[.1875,.134]],(x,0,3.55),mm('tile','1b1d22'),64,S_); lathe([[.10,.10],[.15,-.12],[.14,-.12],[.001,.0]],(x,0,0),mm('bell','5d6168'),40,S_); beams([((x-s_*.19,0,zz),(s_*.41,0,zz),.035) for zz in(1.0,3.85)],mm('grey','b9bfc6'),S_)
    o=orbiter(S_); o.location=(0,-.80,.60); beams([((s_*.12,-.41,1.0),(s_*.12,-.56,1.0),.04) for s_ in(-1,1)]+[((0,-.41,3.9),(0,-.56,3.75),.03)],mm('grey','b9bfc6'),S_); S_['orb']=o.name; return S_
def tower(parent=None,at=(1.95,.5,0),h=7.6):
    t=mm('steel','8b929c',.6); T_=empty(at,parent=parent); sg=[]; w=.60
    for a in(-w,w):
        for b in(-w,w): sg.append(((a,b,0),(a,b,h),.10))
    for i in range(13):
        z=i*h/12
        for a,b in(((-w,-w),(w,-w)),((w,-w),(w,w)),((w,w),(-w,w)),((-w,w),(-w,-w))):
            sg.append(((*a,z),(*b,z),.075))
            if i<12: sg.append(((*(a if i%2 else b),z),(*(b if i%2 else a),z+h/12),.045))
    beams(sg,t,T_)
    for i in range(1,13): box((0,0,i*h/12),(1.25,1.25,.03),mm('deck','a9afb7',.8),T_)
    beams([((-w,-.3,4.6),(-1.42,-.95,4.2),.16),((-w,0,5.95),(-1.65,-.40,5.95),.12)],t,T_); lathe([[.05,0],[.04,1.6],[.001,2.2]],(0,0,h),mm('mast','eef0f2',.5),16,T_); return T_
def platform(parent=None,at=(0,0,0)):
    P=empty(at,parent=parent); g=mm('plat','9aa1aa',.7); box((0.3,.1,-.42),(5.0,4.1,.76),g,P,.03); d=mm('plat2','7c838c',.7)
    for i in range(12): box((-2.0+i*.42,-1.97,-.42),(.05,.05,.74),d,P)
    beams([((-2.2,-1.95,.18),(2.8,-1.95,.18),.025),((-2.2,-1.95,.08),(2.8,-1.95,.08),.02)]+[((-2.2+i*.25,-1.95,-.04),(-2.2+i*.25,-1.95,.18),.02) for i in range(21)],mm('rail','e9b93a',.5),P); return P
def clouds(sp,seg=20,h='ffffff'):
    c=mm('cloud',h,1.)
    for x,y,z,k in sp:
        for _ in range(9): q=R.uniform(.8,2.0)*k; ball((x+R.normal()*3.0*k,y+R.normal()*1.0*k,z+R.normal()*.45*k),(q*1.5,q,q*.8),c,seg=seg)
def land(z=-3.2,bush=70,near=26,far=60,wide=22):
    bpy.ops.mesh.primitive_plane_add(size=900,location=(0,300,z)); bpy.context.object.data.materials.append(mm('grass','6fae3c',.9)); bpy.ops.mesh.primitive_plane_add(size=1,location=(0,150,z+.1)); o=bpy.context.object; o.scale=(900,110,1); o.data.materials.append(mm('sea','1f8fd0',.25))
    for _ in range(bush): x=R.uniform(-wide,wide); y=R.uniform(near,far); q=R.uniform(.35,1.1); ball((x,y,z+.2+q*.3),(q*1.3,q*1.3,q),mm('leaf','3f8a34',.8),seg=12)
def setup(w,h,sp=8,ex=-.15):
    sc.render.engine='CYCLES'; c=sc.cycles; c.samples=sp; c.use_denoising=True; c.denoising_quality='FAST'; c.max_bounces=3; c.adaptive_threshold=.1; sc.render.use_persistent_data=True; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=ex; sc.render.image_settings.file_format='PNG'
