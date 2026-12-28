"""Hot Take: smear, bullet, tube. Page plane is XY (x right, y up on screen), camera looks down -Z. Frame is 16 x 9 units."""
import sys
from common import *
from paths import CFG
RED=lin(CFG['shades']['list'][0][1])                    # the strokes use the first shade
def smooth(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def fbm1(n,r,octs):
    """1D noise 0-mean, octs: list of (cells, amplitude)"""
    x=np.linspace(0,1,n);o=np.zeros(n)
    for c,a in octs: o+=a*np.interp(x,np.linspace(0,1,c+1),r.uniform(-1,1,c+1))
    return o
def noise2(ns,nu,r,cs,cu):
    """smooth 2D noise 0..1 on a (ns,nu) grid with cs x cu cells"""
    import cv2;g=r.random((cs+3,cu+3)).astype(np.float32);b=cv2.resize(g,(int(nu*(cu+3)/cu),int(ns*(cs+3)/cs)),interpolation=cv2.INTER_CUBIC);return b[:ns,:nu]
def spline(P,n):
    P=np.array(P,float);Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(Q)-2):
        t=np.linspace(0,1,200,endpoint=False)[:,None];a,b,c,d=Q[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o=np.vstack(o+[P[-1:]]);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))];s=np.linspace(0,L[-1],n);return np.c_[np.interp(s,L,o[:,0]),np.interp(s,L,o[:,1])],L[-1]
_C={}
def smear(path,width,seed=1,mat=None,ds=.008,nu=420,end=1.,z0=0.,dry=1.,tail=1.7,groove=1.):
    """One stroke of soft wax. end: 0..1 how far it has been drawn."""
    key=(str(path),width,seed,ds,nu,round(end,5),z0,dry,tail,groove)
    if key in _C: return _put(*_C[key],mat)
    r=np.random.default_rng(seed);C,L=spline(path,int(spline(path,50)[1]/ds));ns=len(C);T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N_=np.c_[-T[:,1],T[:,0]]
    u=np.linspace(-1.12,1.12,nu);s=np.arange(ns)*ds
    # stroke outline: the edges wander a little, and the start is rounded like the tip
    wl=1+fbm1(ns,r,[(int(L*1.2)+2,.022),(int(L*6)+2,.012),(int(L*28)+2,.006)]);wr=1+fbm1(ns,r,[(int(L*1.2)+2,.022),(int(L*6)+2,.012),(int(L*28)+2,.006)])
    start=np.sqrt(np.clip(1-(1-np.clip(s/(width*.42),0,1))**2,0,1));W=np.where(u[None]<0,wl[:,None],wr[:,None])*np.maximum(start,.02)[:,None]
    q=u[None]/W;aq=np.abs(q)
    # grooves: fixed across the stroke, drifting slowly along it
    base=np.zeros((ns,nu))
    for cu,a,cs in((9,.30,3),(26,.34,4),(70,.26,7),(170,.15,12)): base+=a*(noise2(ns,nu,r,max(2,int(L/cs*2)),cu)-.5)*2
    body=.052+.044*groove*base+.012*(noise2(ns,nu,r,int(L*2.2)+2,5)-.5)
    ridge=np.exp(-((aq-.955)/.040)**2)*(.055+.055*noise2(ns,nu,r,int(L*3)+2,3))+np.exp(-((aq-.86)/.05)**2)*.014
    pile=np.exp(-((s/(width*.42)-.32)/.30)**2)[:,None]*.075*(.6+.8*noise2(ns,nu,r,int(L*4)+2,9))*(1-aq**4).clip(0)
    h=(body+ridge+pile)*(1-smooth(.985,1.03,aq))
    # chatter: faint cross ripples where the wax grabs the page
    ph=np.cumsum(ds*(26+9*fbm1(ns,r,[(int(L*2)+2,1.)])));h+=(np.sin(ph)[:,None]*.0014*(noise2(ns,nu,r,int(L*1.4)+2,4)>.52))*(aq<.95)
    # dry tail: the wax runs out groove by groove
    if dry>0:
        run=smooth(L-width*tail,L-.02,s)[:,None];thr=run**1.25*(1.28*dry);keep=.40*noise2(ns,nu,r,int(L*1.0)+2,24)+.30*noise2(ns,nu,r,int(L*2.4)+2,85)+.40*noise2(ns,nu,r,int(L*9)+2,60)
        h=h*np.clip(1-.55*run,0,1)-smooth(-.05,.10,thr-keep*1.02)*.13
    if end<1: h-=.3*smooth(end*L-.03,end*L+.0,s)[:,None]
    h=np.where(aq>1.03,-.05,h);h=np.maximum(h,-.05)
    X=C[:,None,0]+N_[:,None,0]*u[None]*width/2;Y=C[:,None,1]+N_[:,None,1]*u[None]*width/2
    v=np.stack([X,Y,h+z0],-1).reshape(-1,3).astype(np.float32);i=np.arange((ns-1)*nu).reshape(ns-1,nu)[:,:-1].ravel();keepf=(np.maximum.reduce([h.ravel()[i],h.ravel()[i+1],h.ravel()[i+nu],h.ravel()[i+nu+1]])>-.01);i=i[keepf]
    f=np.stack([i,i+nu,i+nu+1,i+1],-1).astype(np.int32)
    if end>=1: _C[key]=(v,f)
    return _put(v,f,mat)
def _put(v,f,mat):
    m=bpy.data.meshes.new('smear');m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));m.polygons.foreach_set('use_smooth',np.ones(len(f),bool));m.update(calc_edges=True)
    o=bpy.data.objects.new('smear',m);bpy.context.scene.collection.objects.link(o);m.materials.append(mat or wax());return o
def wax(col=RED,rough=.30,name='wax',bump=.12):
    g=N(name);tc=g.n('TexCoord');n1=g.n('TexNoise',i={'Vector':tc.outputs['Object'],'Scale':38,'Detail':4,'Roughness':.6});bp=g.n('Bump',i={'Strength':bump,'Distance':.012,'Height':n1.outputs[0]});rg=g.n('MapRange',i={'Value':n1.outputs[0],'To Min':rough*.8,'To Max':rough*1.35})
    b=g.n('BsdfPrincipled',i={'Base Color':(*col,1),'Roughness':rg.outputs[0],'Normal':bp.outputs[0],'Specular IOR Level':.5,'Subsurface Weight':.22,'Subsurface Radius':(1,.12,.10),'Subsurface Scale':.05,'Coat Weight':.30,'Coat Roughness':.13});g.l(b.outputs[0],g.out.inputs[0]);return g.m
def metal(col,rough,name):
    g=N(name);b=g.n('BsdfPrincipled',i={'Base Color':(*col,1),'Metallic':1.,'Roughness':rough});g.l(b.outputs[0],g.out.inputs[0]);return g.m
def lacquer(col,name='lacquer'):
    g=N(name);b=g.n('BsdfPrincipled',i={'Base Color':(*col,1),'Roughness':.4,'Specular IOR Level':.12,'Coat Weight':.32,'Coat Roughness':.04});g.l(b.outputs[0],g.out.inputs[0]);return g.m
def bullet(R=.60,L=1.9,mat=None,slant=.95,worn=0.):
    """Slanted wax bullet along +Z, face looks towards +X. z=0 is the collar."""
    seg=160;fr=.13;V=[];top=lambda a:L-slant*R*(math.cos(a))
    side=26;fil=9;cap=26
    for j in range(side+1):
        for i in range(seg): a=math.tau*i/seg;V.append((R*math.cos(a),R*math.sin(a),(top(a)-fr*(1.1+.5*math.cos(a)))*j/side))
    nx=Vector((slant,0,1)).normalized()
    for j in range(1,fil+1):
        t=j/fil*math.pi/2
        for i in range(seg):
            a=math.tau*i/seg;d=fr*(1.1+.5*math.cos(a));rr=R-fr*(1-math.cos(t));V.append((rr*math.cos(a),rr*math.sin(a),top(a)-d+(d-(R-rr)*-slant*math.cos(a)*0-0)*math.sin(t)+slant*(R-rr)*math.cos(a)*math.sin(t)))
    for j in range(1,cap+1):
        k=1-j/cap
        for i in range(seg):
            a=math.tau*i/seg;rr=(R-fr)*k;x,y=rr*math.cos(a),rr*math.sin(a);V.append((x,y,L-slant*x+.05*(1-k*k)*(1-worn)))
    rows=side+1+fil+cap;F=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(rows-1) for i in range(seg)]
    return mesh('bullet',V,F,mat=mat or wax(rough=.24,bump=.05,name='bw'))
def engrave(text,R,z0,mat,size=.3,target_arc=1.66,depth=.012,proud=.6):
    """the handle, wrapped as gold foil print around the base (radius R+.19), facing -Y. baked to a mesh"""
    rr=R+.19
    def build(S):
        cu=bpy.data.curves.new('t','FONT');cu.body=text;cu.size=S;cu.extrude=depth;cu.align_x='CENTER';cu.align_y='CENTER'
        o=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get();me=o.evaluated_get(dg).to_mesh()
        vs=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',vs);vs=vs.reshape(-1,3)
        fs=[tuple(q.vertices) for q in me.polygons]
        o.evaluated_get(dg).to_mesh_clear()
        bpy.data.objects.remove(o);bpy.data.curves.remove(cu)
        return vs,fs
    vs,fs=build(size);w0=float(vs[:,0].max()-vs[:,0].min())
    if target_arc:
        S2=size*target_arc/max(w0,1e-6);vs,fs=build(S2)
    ang=-math.pi/2+vs[:,0]/rr
    rad=rr+vs[:,2]-depth*(1-proud)
    return mesh('engrave',np.c_[rad*np.cos(ang),rad*np.sin(ang),vs[:,1]+z0].tolist(),fs,mat=mat)
def tube(R=.60,body=(.004,.0035,.0035),ch=1.25,bh=3.7):
    """collar (gold) and base (black lacquer) under the bullet, going to -Z."""
    gold=metal((.95,.62,.28),.14,'gold');lq=lacquer(body)
    a=lathe('collar',fillet([(R+.012,-.25),(R+.012,.02),(R+.075,.02),(R+.075,-ch),(R+.02,-ch)],[0,.02,.025,.02,0]),160,gold);b=lathe('base',fillet([(R+.05,-ch+.1),(R+.19,-ch+.1),(R+.19,-bh),(0,-bh)],[0,.035,.06,0]),160,lq);c=lathe('ring',fillet([(R+.10,-ch+.06),(R+.215,-ch+.06),(R+.215,-ch-.17),(R+.10,-ch-.17)],[0,.02,.02,0]),160,gold);t=None
    if CFG.get('handle'):
        zc=((-ch+.1)+(-bh))/2;t=engrave(CFG['handle'],R,zc,gold,size=(bh-ch+.1)*.16)
    return [a,b,c]+([t] if t else [])
def lipstick(tip,az,R=.95,L=2.5,mat=None,slant=1.15,lean=0.,body=(.004,.0035,.0035)):
    """Bullet pressed on the page at tip; the tube leans towards azimuth az (radians). lean>0 lifts it onto the front edge."""
    from mathutils import Matrix
    e=bpy.data.objects.new('lip',None);bpy.context.scene.collection.objects.link(e)
    for o in [bullet(R,L,mat,slant)]+tube(R,body): o.parent=e
    th=math.atan(slant)+lean;aim=Vector((math.cos(az)*math.sin(th),math.sin(az)*math.sin(th),math.cos(th)));z=-aim;x=(Vector((0,0,-1))-z*z.dot(Vector((0,0,-1)))).normalized();y=z.cross(x)
    M=Matrix((x,y,z)).transposed();e.matrix_world=Matrix.Translation(Vector(tip)-M@Vector((0,0,L)))@M.to_4x4();return e
def page(col=(.86,.775,.69),size=40):
    g=N('page');tc=g.n('TexCoord');n1=g.n('TexNoise',i={'Vector':tc.outputs['Object'],'Scale':30,'Detail':6,'Roughness':.7});bp=g.n('Bump',i={'Strength':.10,'Distance':.01,'Height':n1.outputs[0]});b=g.n('BsdfPrincipled',i={'Base Color':(*col,1),'Roughness':.85,'Specular IOR Level':.15,'Normal':bp.outputs[0]});g.l(b.outputs[0],g.out.inputs[0]);s=size;return mesh('page',[(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0)],[(0,1,2,3)],mat=g.m)
def rig(w,h,spp,view='AgX',look='AgX - Medium High Contrast',exp=0.):
    s=reset(w,h,spp);s.view_settings.view_transform=view;s.view_settings.look=look if view=='AgX' else 'None';s.view_settings.exposure=exp
    if os.environ.get('DEV','GPU' if sys.platform=='darwin' else 'CPU')=='GPU':
     try:
         p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type=='METAL') for d in p.devices];s.cycles.device='GPU'
     except Exception as e: print('cpu:',e)
    s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('THREADS','6'))
    A=studio(floor=False);wn=[n for n in s.world.node_tree.nodes if n.type=='BACKGROUND'][0];wn.inputs[0].default_value=(1,.97,.94,1);wn.inputs[1].default_value=.42
    return s,A
def sun(az,el,power,soft=3.,col=(1,.96,.91)):
    """even light over the whole page: az/el in degrees, from where it shines"""
    l=bpy.data.lights.new('sun','SUN');l.energy=power;l.angle=math.radians(soft);l.color=col;o=bpy.data.objects.new('sun',l);a,e=math.radians(az),math.radians(el);o.rotation_euler=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_euler();bpy.context.scene.collection.objects.link(o);return o
def world(p,c=(1,.97,.94)): w=[n for n in bpy.context.scene.world.node_tree.nodes if n.type=='BACKGROUND'][0];w.inputs[0].default_value=(*c,1);w.inputs[1].default_value=p
def top_cam(h=26.,f=None,to=(0,0,0)): return camera((to[0],to[1]-.001,h),to,lens=36*h/16,dof=h if f else None,fstop=f or 8)

def grid(name,X,Y,Z,mat):
    n,m=Z.shape;v=np.stack([X,Y,Z],-1).reshape(-1,3);i=np.arange((n-1)*m).reshape(n-1,m)[:,:-1].ravel();f=np.stack([i,i+1,i+m+1,i+m],-1);return mesh(name,v.tolist(),f.tolist(),mat=mat)
def melt(A,turn=0.):
    """a pot of molten wax, seen close. turn: how far it has been stirred"""
    n=700;x=np.linspace(-6,6,n);X,Y=np.meshgrid(x,x);r=np.hypot(X,Y)+1e-3;th=np.arctan2(Y,X);rg=np.random.default_rng(4)
    q=noise2(n,n,rg,7,7);ph=2*th+3.1*np.log(r+.35)+2.2*q+2*turn;Z=.13*np.sin(ph)*np.exp(-r/6)+.055*np.sin(3*ph+4*q)*np.exp(-r/5)-.55*np.exp(-(r/.8)**2)+.10*(q-.5);Z=np.where(r>5.6,-1,Z)
    g=N('molten');b=g.n('BsdfPrincipled',i={'Base Color':(*lin('#a30a14'),1),'Roughness':.10,'Subsurface Weight':.3,'Subsurface Radius':(1,.10,.06),'Subsurface Scale':.25,'Coat Weight':1.,'Coat Roughness':.03});g.l(b.outputs[0],g.out.inputs[0]);grid('molten',X,Y,Z,g.m)
    lathe('pot',fillet([(5.45,-.6),(5.5,1.5),(5.8,1.62),(5.95,1.5),(5.95,-.6)],[0,.15,.1,.1,0]),200,metal((.62,.60,.58),.22,'steel'))
    world(.03,(1,.5,.35));A((2.2,9,4.2),(1,1,0),8,.8,560,(1,.80,.62));A((-9,3,3.0),(0,2,0),.35,5,110,(1,.62,.42));A((7,-2,7),(1,0,0),1.2,5,200,(1,.42,.30))
    D=Vector((0,-8.4,5.6));camera(D,(-.35,.35,-.1),lens=44,dof=(D-Vector((0,-.6,0))).length,fstop=.7)
