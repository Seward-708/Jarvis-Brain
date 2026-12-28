import bpy,sys,time,math,numpy as np
from mathutils import Matrix,Vector,Euler
from skimage.measure import marching_cubes
R=np.random.default_rng(4); A=np.array; T0=time.time()
def nz(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def ell(p,c,r): q=(p-A(c))/A(r); n=np.linalg.norm(q,axis=-1); g=np.linalg.norm(q/A(r),axis=-1)+1e-6; return n*(n-1)/g
def noise(p,s=1,o=3):
    out=0;a=1;R2=np.random.default_rng(11)
    for k in range(o):
        for _ in range(4):
            d=nz(R2.normal(size=p.shape[-1]))*s*2**k*(.7+.6*R2.random()); out=out+a*np.sin(p@d*6.283+R2.random()*6.28)/4
        a*=.5
    return out
def mat(name,col=None,rough=.5,attr=None,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough
    if col: b.inputs['Base Color'].default_value=(*col,1)
    for n,v in k.items(): b.inputs[n.replace('_',' ')].default_value=v
    if attr: a=m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name=attr; m.node_tree.links.new(a.outputs['Color'],b.inputs['Base Color'])
    return m
def mesh(name,v,f,m,col=None,smooth=True,parent=None,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([],[],[]); v=np.asarray(v,'f4'); f=np.asarray(f,'i4')
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); n=f.shape[1]; me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,n)); me.update(calc_edges=True); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if col is not None: c=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); c.data.foreach_set('color',np.c_[col,np.ones(len(v))].astype('f4').ravel())
    if uv is not None: u=me.attributes.new('fuv','FLOAT_VECTOR','POINT'); u.data.foreach_set('vector',np.c_[uv,np.zeros(len(v))].astype('f4').ravel())
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(m); o.parent=parent; return o
def iso(fn,lo,hi,h=.02):
    ax=[np.arange(a,b,h) for a,b in zip(lo,hi)]; g=np.stack(np.meshgrid(*ax,indexing='ij'),-1); v,f,_,_=marching_cubes(fn(g),0,spacing=(h,)*3); return v+A(lo),f[:,::-1]
def grad(fn,p,e=2e-3): return nz(np.stack([fn(p+A(d)*e)-fn(p-A(d)*e) for d in np.eye(3)],-1))
def scatter(v,f,n,gap):
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; w=np.linalg.norm(np.cross(b-a,c-a),axis=1); i=R.choice(len(f),n,p=w/w.sum()); r=np.sqrt(R.random((n,1))); s=R.random((n,1)); p=a[i]*(1-r)+b[i]*r*(1-s)+c[i]*r*s
    from scipy.spatial import cKDTree
    t=cKDTree(p); ok=np.ones(n,bool)
    g=gap(p) if callable(gap) else np.full(n,gap)
    for k in range(n):
        if ok[k]:
            for j in t.query_ball_point(p[k],g[k]): 
                if j>k: ok[j]=False
    return p[ok]
def feathers(p,n,flow,L,W,col,lift=.14,nu=9,nv=5,curl=.10,jit=.10):
    """many little curved feathers: p place, n normal, flow direction, col(p_index,u,v)->rgb"""
    N=len(p); fl=nz(flow-n*(flow*n).sum(-1,keepdims=True)+R.normal(size=(N,3))*jit); fl=nz(fl-n*(fl*n).sum(-1,keepdims=True)); sd=np.cross(n,fl)
    L=np.broadcast_to(L,(N,))*(.88+.24*R.random(N)); W=np.broadcast_to(W,(N,)); lf=lift*(.6+.8*R.random(N))
    u=np.linspace(0,1,nu); v=np.linspace(-1,1,nv); w=np.sqrt(np.clip(np.minimum(.18+u*2.1,1),0,1))*np.sqrt(np.clip(1-((u-.52)/.48).clip(0)**2.6,0.004,1))
    U,Vv=np.meshgrid(u,v,indexing='ij'); WW=w[:,None]*Vv
    up=lf[:,None,None]*(U-U**2*.55)-curl*U**2*.5-.10*np.abs(WW)**2*(W/L)[:,None,None]*2
    P=p[:,None,None]+fl[:,None,None]*(L[:,None,None]*U)[...,None]+sd[:,None,None]*(W[:,None,None]*WW)[...,None]+n[:,None,None]*(L[:,None,None]*up+.006)[...,None]
    q=np.arange(nu*nv).reshape(nu,nv); F=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4); F=(F[None]+np.arange(N)[:,None,None]*nu*nv).reshape(-1,4)
    C=col(np.arange(N)[:,None,None],U[None],Vv[None]); return P.reshape(-1,3),F,np.broadcast_to(C,(N,nu,nv,3)).reshape(-1,3),np.broadcast_to(np.stack([U,WW],-1),(N,nu,nv,2)).reshape(-1,2)
def lin(h): c=A([int(h[i:i+2],16) for i in(0,2,4)])/255; return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
GREY,TAN,BUFF,BLACK,BROWN,RED,CREAM=map(lin,("9fb0c2","eeb072","ffeccb","1a191e","c08a58","f02a1c","fff8e8"))
def mixc(a,b,k): return a*(1-k[...,None])+b*k[...,None]
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def plume_mat():
    m=mat('plume',rough=.62,attr='Col',Sheen_Weight=.35,Sheen_Roughness=.4); t=m.node_tree; b=t.nodes['Principled BSDF']; L=t.links.new
    a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='fuv'; s=t.nodes.new('ShaderNodeSeparateXYZ'); L(a.outputs['Vector'],s.inputs[0])
    ab=t.nodes.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; L(s.outputs[1],ab.inputs[0])
    c=t.nodes.new('ShaderNodeMath'); c.operation='MULTIPLY_ADD'; L(ab.outputs[0],c.inputs[0]); c.inputs[1].default_value=-.55; L(s.outputs[0],c.inputs[2])
    d=t.nodes.new('ShaderNodeMath'); d.operation='MULTIPLY'; L(c.outputs[0],d.inputs[0]); d.inputs[1].default_value=95
    e=t.nodes.new('ShaderNodeMath'); e.operation='SINE'; L(d.outputs[0],e.inputs[0]); bu=t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.01; L(e.outputs[0],bu.inputs['Height']); L(bu.outputs[0],b.inputs['Normal'])
    tr=t.nodes.new('ShaderNodeBsdfTranslucent'); at=[n for n in t.nodes if n.type=='ATTRIBUTE' and n.attribute_name=='Col'][0]; L(at.outputs['Color'],tr.inputs[0]); mx=t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.18; o=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL'][0]; L(b.outputs[0],mx.inputs[1]); L(tr.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); return m
def tube(pts,rad,m,parent=None,n=14,name='tube'):
    P=A(pts,float); k=len(P); t=np.linspace(0,1,k); s=np.linspace(0,1,k*6)
    from scipy.interpolate import CubicSpline
    P=CubicSpline(t,P)(s); r=np.interp(s,np.linspace(0,1,len(rad)),rad); d=nz(np.gradient(P,axis=0)); up=A([0,0,1.]) if abs(d[0][2])<.9 else A([1.,0,0]); x=nz(np.cross(d,up)); y=np.cross(d,x); a=np.linspace(0,2*np.pi,n,endpoint=False)
    v=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*x[:,None]+np.sin(a)[None,:,None]*y[:,None])).reshape(-1,3); q=np.arange(len(P)*n).reshape(-1,n); f=np.stack([q[:-1],np.roll(q,-1,1)[:-1],np.roll(q,-1,1)[1:],q[1:]],-1).reshape(-1,4); return mesh(name,v,f,m,parent=parent)
def ball(c,r,m,parent=None,seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=1,location=c); o=bpy.context.object; o.scale=(r,)*3 if np.isscalar(r) else r; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.parent=parent; return o
def empty(loc=(0,0,0),rot=(0,0,0),parent=None,s=1):
    o=bpy.data.objects.new('e',None); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=[math.radians(x) for x in rot]; o.scale=(s,)*3; o.parent=parent; return o
def flicker(loc=(0,0,0),rot=(0,0,0),s=1,head=(0,0,0),lid=.55,brow=18,gaze=(.55,0)):
    """front is +x, up is +z"""
    root=empty(loc,rot,None,s); pl=plume_mat(); under=mat('under',tuple(BROWN*.5),.9)
    body=lambda p: smin(smin(ell(p,(0,0,-.05),(.40,.39,.62)),ell(p,(.08,0,.18),(.37,.38,.40)),.15),ell(p,(.10,0,.50),(.27,.28,.32)),.18)
    v,f=iso(body,(-.8,-.8,-1),(.8,.8,1.1)); mesh('body',v,f,under,parent=root)
    p=scatter(v,f,26000,lambda p:.026+.016*ss(.45,-.3,p[:,2])); n=grad(body,p); x,y,z=p.T; back=ss(.10,-.12,x+.10*np.abs(y))
    fl=np.c_[-.35+0*x,.0*y,-1+0*z]; size=.115+.055*ss(.5,-.3,z)
    bib=np.exp(-(((z-(.36-.9*np.abs(y)**1.7*1.4))/.075)**4))*(x>.05); base=mixc(np.broadcast_to(mixc(np.broadcast_to(BUFF,(len(p),3)),np.broadcast_to(CREAM,(len(p),3)),ss(.1,-.5,z)),(len(p),3)),np.broadcast_to(TAN,(len(p),3)),ss(.42,.55,z)*.9); base=mixc(base,np.broadcast_to(BROWN,(len(p),3)),back); base=mixc(base,np.broadcast_to(BLACK,(len(p),3)),bib); base*= (.9+.2*R.random(len(p)))[:,None]
    spot=(1-back)*(1-bib)*(z<.27)*(R.random(len(p))<.62)
    def col(i,u,vv): 
        c=base[i]; d=np.exp(-(((u-.72)/.13)**2+(vv/.42)**2)**2)*spot[i]; b=back[i]*(np.abs(((u*2.2)%1)-.5)<.17)*(1-0*vv); return mixc(np.broadcast_to(c,np.broadcast_shapes(c.shape,d[...,None].shape)),BLACK,np.clip(d+b*.85,0,1))
    V,F,C,U=feathers(p,n,fl,size,size*.42,col); mesh('bf',V,F,pl,C,parent=root,uv=U)
    # wings and tail
    for sd in(-1,1):
        c=A([-.10,sd*.40,-.06]); m=80; rows=[(.40,.17,.060,13),(.32,.18,.064,14),(.23,.19,.068,13),(.14,.21,.072,13),(.05,.24,.076,12),(-.05,.28,.080,11),(-.14,.32,.084,9)]; Ps=[];Ns=[];Fs=[];Ls=[];Ws=[]
        for zz,L,W,k in rows:
            for j in range(k):
                a=(j/(k-1)-.5)+R.normal()*.018; zz_=zz; zz=zz+R.normal()*.014; Ps.append([-.10+a*-.44,sd*(.415-.42*a*a-.05*(zz-.1)),zz+.03*math.cos(a*3)-abs(a)*.05]); Ns.append(nz(A([-.75*a*1.4,sd,.18]))); Fs.append([-.22,0,-1]); Ls.append(L);Ws.append(W); zz=zz_
        for j in range(8): Ps.append([-.12-.035*j,sd*(.41-.028*j),-.16-.02*j]); Ns.append(nz(A([-.12*j,sd,.05]))); Fs.append([-.30,-sd*.10,-1]); Ls.append(.62+.035*j); Ws.append(.075)
        Ps,Ns,Fs=map(lambda q:A(q,float),(Ps,Ns,Fs)); Ps+=Ns*.02*np.arange(len(Ps))[::-1,None]/len(Ps)*2
        def wc(i,u,vv): 
            bar=ss(.20,.13,np.abs(((u*np.where(A(Ls)[i]>.5,6.5,2.6)+.15*np.sin(i*3.1)+.12*np.abs(vv))%1)-.5))*(1+0*vv); c=mixc(np.broadcast_to(BROWN*1.02,bar.shape+(3,)),np.broadcast_to(BLACK,bar.shape+(3,)),bar*.92); edge=np.abs(vv)>.8; return np.where(edge[...,None]*np.ones(3,bool),c*1.15,c)
        def wc2(i,u,vv): return np.broadcast_to(wc(i,u,vv)*(.86+.28*R.random((len(Ps),1,1,1))),(len(Ps),)+u.shape[1:]+(3,))
        V,F,C,U=feathers(Ps,Ns,Fs,A(Ls),A(Ws),wc2,lift=.13,nu=30,nv=9,jit=.07,curl=.05); mesh('wing',V,F,pl,C,parent=root,uv=U)
    k=10; a=np.linspace(-1,1,k); Ps=np.c_[-.20-.03*np.abs(a),a*.13,-.50+0*a]; Ns=nz(np.c_[-1+0*a,a*.35,.28+0*a]); Fs=np.c_[.30+0*a,a*.20,-1+0*a]
    YEL=lin("e8b422"); tc=lambda i,u,vv: np.broadcast_to(mixc(np.broadcast_to(BLACK*1.3,(u*vv).shape+(3,)),np.broadcast_to(YEL,(u*vv).shape+(3,)),((np.abs(vv)<.1)*(u<.8)).astype(float)),(k,)+(u*vv).shape[1:]+(3,)); V,F,C,U=feathers(Ps,Ns,Fs,.72-.10*np.abs(a),.075,tc,lift=.03,nu=24,nv=9,jit=.0,curl=.02); mesh('tail',V,F,pl,C,parent=root,uv=U)
    # head
    H=empty((.12,0,.76),head,root)
    hd=lambda p: smin(smin(ell(p,(0,0,.03),(.385,.345,.335)),ell(p,(.10,.13,-.07),(.23,.20,.21)),.12),ell(p,(.10,-.13,-.07),(.23,.20,.21)),.12)
    v,f=iso(hd,(-.7,-.7,-.7),(.7,.7,.7),.016); mesh('head',v,f,under,parent=H)
    p=scatter(v,f,42000,lambda p:.015+.013*ss(.25,-.3,p[:,0])); eye=A([[.225,s_*.262,.075] for s_ in(-1,1)]); p=p[np.min(np.linalg.norm(p[:,None]-eye,axis=-1),axis=1)>.140]; p=p[~((p[:,0]>.33)&(np.hypot(p[:,1],p[:,2]+.03)<.07))]
    n=grad(hd,p); x,y,z=p.T; fl=nz(p-A([.62,0,-.02])); L=.062+.085*ss(.25,-.3,x)
    crown=ss(.10,.20,z+.18*x*0+.05*(x<0)); face=1-crown; malar=np.exp(-(((z+.17-.0*x)/.055)**4+((x-.16)/.17)**4)); nape=np.exp(-(((x+.27)/.13)**4+((z-.14)/.11)**4))
    hb=mixc(np.broadcast_to(TAN,(len(p),3)),np.broadcast_to(GREY,(len(p),3)),np.clip(crown+ss(-.12,-.25,x),0,1)); hb=mixc(hb,np.broadcast_to(BLACK,(len(p),3)),malar); hb=mixc(hb,np.broadcast_to(RED,(len(p),3)),nape); hb*=(.88+.24*R.random(len(p)))[:,None]
    V,F,C,U=feathers(p,n,fl,L,L*.34,lambda i,u,vv: np.broadcast_to(hb[i]*(.62+.5*u[...,None]),(len(p),)+u.shape[1:]+(3,)),lift=.42,nu=6,nv=3,jit=.22); mesh('hf',V,F,pl,C,parent=H,uv=U)
    slate=mat('beak',tuple(lin("3a3f48")),.33,Coat_Weight=.4)
    tube([[.30,0,.015],[.52,0,.012],[.80,0,-.003],[1.08,0,-.03]],[.098,.076,.046,.007],slate,H); tube([[.30,0,-.045],[.52,0,-.050],[.76,0,-.048],[.99,0,-.045]],[.078,.056,.032,.006],slate,H)
    white=mat('ew',(.93,.92,.90),.08,Coat_Weight=1.); iris=mat('iris',tuple(lin("5a2a12")),.15,Coat_Weight=1.); pup=mat('pup',(.004,.004,.005),.04,Coat_Weight=1.); glint=mat('gl',(1,1,1)); glint.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,1,1,1); glint.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.2; lidm=mat('lid',tuple(lin("6d747d")),.6)
    for q,sd in enumerate((-1,1)):
        c=A([.205,sd*.240,.085]); r=.165; ball(c,r,white,H); g=nz(A([gaze[0],sd*1.0+gaze[1],.02])); 
        for d,rr,mm,fl_ in((.060,.121,iris,.40),(.086,.088,pup,.52)):
            o=ball(c+g*d,(rr,rr,rr),mm,H)
        ball(c+g*.156+A([.036,0,.054]),.024,glint,H,16); ball(c+g*.163+A([-.034,0,-.036]),.012,glint,H,16)
        # upper lid: a cap that comes down to "lid", tilted for the mood
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=r*1.09); o=bpy.context.object; bm=o.data; 
        import bmesh; b=bmesh.new(); b.from_mesh(bm); bmesh.ops.delete(b,geom=[w for w in b.verts if w.co.z<r*1.09*lid-1e-4],context='VERTS'); b.to_mesh(bm); b.free(); bpy.ops.object.shade_smooth(); o.data.materials.append(lidm); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.012; o.location=c; o.rotation_euler=(math.radians(-sd*14),math.radians(brow),0); o.parent=H; o['g']=list(map(float,g)); o['lid']=1
        tube([[.05,sd*.02,0],[.05,sd*.02,0]],[.001,.001],lidm,H)
    # feet that hold the wall in front (+x)
    ft=mat('foot',tuple(lin("8a8f86")),.5); cl=mat('claw',tuple(BLACK),.25)
    for sd in(-1,1):
        tube([[.22,sd*.16,-.42],[.36,sd*.18,-.40],[.50,sd*.19,-.36]],[.05,.034,.034],ft,root)
        for dy,dz in((.06,.17),(-.04,.19),(.09,-.13),(-.05,-.15)):
            e=A([.545,sd*.19+dy,-.36+dz]); tube([[.50,sd*.19,-.36],[.555,sd*.19+dy*.5,-.36+dz*.5],list(e)],[.034,.027,.022],ft,root); tube([list(e-A([.0,0,0])),list(e+A([.035,dy*.12,dz*.12])),list(e+A([.075,dy*.05,dz*.16]))],[.021,.014,.002],cl,root)
    return root,H
