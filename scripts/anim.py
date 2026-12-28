"""Every picture of the film. anim.py <width> <samples> <lane>/<lanes> <step> [scene...]   finished pictures are skipped"""
import sys,time;sys.path.insert(0,__file__.rsplit('/',1)[0]);from lip import *;from lip import melt as melt_scene
CREAMY=lin('#efe0d1');A=None
from timeline import *
w,spp=int(sys.argv[1]),int(sys.argv[2]);lane,lanes=map(int,sys.argv[3].split('/'));step=int(sys.argv[4]);only=sys.argv[5:];KEYS=WORK+'/keys/';os.makedirs(KEYS,exist_ok=True)
def fastmask(name,W_=800,H_=450):
    """where the paint is visible (red) and where the lipstick covers it (green), worked out from the geometry. The text uses it."""
    import cv2;s=bpy.context.scene;s.render.use_motion_blur=False;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();c=s.camera.evaluated_get(dg);P=np.array(c.calc_matrix_camera(dg,x=W_,y=H_)@c.matrix_world.inverted());im=np.zeros((H_,W_,3),np.uint8);red=np.zeros((H_,W_),np.uint8)
    def px(o):
        n=len(o.data.vertices);v=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',v);v=np.c_[v.reshape(-1,3),np.ones(n)]@np.array(o.matrix_world).T;q=v@P.T;return np.c_[(q[:,0]/q[:,3]+1)/2*W_,(1-q[:,1]/q[:,3])/2*H_],v[:,2]
    for o in s.objects:
        if o.type=='MESH' and o.name.startswith('smear'):
            q,z=px(o);q=q[z>.002].astype(int);q=q[(q[:,0]>=0)&(q[:,0]<W_)&(q[:,1]>=0)&(q[:,1]<H_)];red[q[:,1],q[:,0]]=255
    im[...,2]=cv2.morphologyEx(red,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    for o in s.objects:
        if o.type=='MESH' and not o.name.startswith(('smear','page')): h=cv2.convexHull(px(o)[0].astype(np.float32));cv2.fillConvexPoly(im,np.round(h*16).astype(np.int32),(0,255,0),cv2.LINE_AA,4)
    cv2.imwrite(KEYS+name+'_m.png',im)
def start(exp=0.):
    global A;s,A=rig(w,w*9//16,spp,'Standard',exp=exp);return s
def toplight():
    page(CREAMY);world(.45);sun(150,33,2.6);A((4,10,10),(2,0,0),10,2.5,500,(1,.98,.96));A((12,-3,7),(3,0,0),1,7,160,(1,.95,.92))
def hero(i,name):
    start();toplight();t=i/HK;e=hero_p(t);P=HERO_PATH;C,L=spline(P,600);k=e*599;a=int(k);b=min(599,a+1);x,y=C[a]+(C[b]-C[a])*(k-a)
    smear(P,2.95,7,wax(),dry=.55,tail=1.15,ds=.010,nu=460,end=e);lipstick((x+.10,y+.02,.08),math.radians(30+5*(1-ease(t/1.3))),R=1.38,L=3.3);top_cam();render(KEYS+name+'.png');fastmask(name)
def melt(i,name):
    start();melt_scene(A,i/MK*1.25);render(KEYS+name+'.png')
def stage(shift,lens,bg=CREAMY,dist=15):
    g=N('sweep');d=g.n('BsdfDiffuse',i={'Color':(*bg,1)});g.l(d.outputs[0],g.out.inputs[0]);P=[(-20,0),(3,0)]+[(3+4*math.sin(a),4-4*math.cos(a)) for a in np.linspace(.1,math.pi/2,16)]+[(7,24)];V=[]
    for y,z in P: V+=[(-40,y,z),(40,y,z)]
    mesh('sweep',V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)],mat=g.m);world(.46);A((-15,-13,17),(0,1,1.6),6,8,2300,(1,.96,.90));A((15,-10,9),(0,0,1.8),3,8,620,(1,.98,.95));A((0,1,16),(0,2,0),18,12,640,(1,.98,.95));camera((0,-dist,3.9),(0,0,2.05),lens=lens,shift=(shift,.02))
def block(z,lv=.42):
    g=N('acrylic');b=g.n('BsdfGlass',i={'Color':(.99,.997,.995,1),'Roughness':0,'IOR':1.42});g.l(shadow_clear(g,b,(1,1,1)).outputs[0],g.out.inputs[0]);import bmesh;bm=bmesh.new();bmesh.ops.create_cube(bm,size=2)
    for v in bm.verts: v.co=Vector((v.co.x*1.75,v.co.y*1.15,(v.co.z+1)*1.75+z))
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.09,segments=5,profile=.6,affect='EDGES');me=bpy.data.meshes.new('block');bm.to_mesh(me);bm.free();me.materials.append(g.m);bpy.context.scene.collection.objects.link(bpy.data.objects.new('block',me))
    # the empty bullet-shaped hollow, faintly frosted
    f=N('hollow');t=f.n('BsdfTransparent');h=f.n('BsdfTranslucent',i={'Color':(.9,.8,.75,1)});m=f.n('MixShader',i={0:.10});f.l(t.outputs[0],m.inputs[1]);f.l(h.outputs[0],m.inputs[2]);f.l(m.outputs[0],f.out.inputs[0]);o=slug(3.49,f.m,.79,cap=False,above=lv);o.location.z=z
WR=.78
def slug(zt,mat,R=WR,cap=True,above=None):
    """wax in the mold: flat top at zt, slanted rounded tip at the bottom"""
    V=[];seg=120;rows=70
    for j in range(rows+1):
        for i in range(seg):
            a=math.tau*i/seg;bot=.42+R*(1+math.cos(a))*.62;top=max(zt,bot+.002);z=bot+(top-bot)*j/rows;k=min(1,(z-bot)/.16);q=R-.14*(1-math.sqrt(max(0,1-(1-k)**2)));
            if bot<=zt: V.append((q*math.cos(a),q*math.sin(a),z))
            else: xm=(zt-.42)/.62-R;ym=math.sqrt(max(0,R*R-xm*xm));V.append((xm,max(-ym,min(ym,R*math.sin(a))),zt)) # low level: the surface ends at the slanted wall
    F=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(rows) for i in range(seg)]
    if above is not None: F=[f for f in F if sum(V[q][2] for q in f)/4>above]
    F=F+([tuple(range(seg))[::-1]] if above is None or above<.45 else [])+([tuple(range(rows*seg,rows*seg+seg))] if cap else []);return mesh('slug',V,F,mat=mat)
hot=lambda k=0.,inside=1.:wax(tuple(mix(a,b,inside) for a,b in zip(lin('#c40a18'),lin('#f01426'))),rough=.14+.14*k,bump=.02+.04*k,name='hot')
def pour(i,name):
    s=start();stage(-.17,50)
    if i>=0:
        t=T_POUR+i/PK;lv=.46+2.80*pour_p(t);m=hot();
        if pour_p(t)>0: slug(lv,m)
        ln=max(lv,.905);lo=max(ln-.03,mix(7.5,.5,seg(t,T_POUR,T_POUR+.18)**1.6));hi=mix(9.,ln,seg(t,T_STOP,T_STOP+.24)**1.7) if t>T_STOP else 9.
        if pour_p(t)>0 and lv<.9: # runs down the wall into the pool
            V=[];nn=30;x1=(lv-.42)/.62-WR-.05
            for j in range(nn+1):
                x=mix(.12,x1,j/nn);z=.42+.62*(WR+x)
                for k in range(13): b=math.pi*k/12;hw=.15+.10*(j/nn)**2;V.append((x-.05*math.sin(b),hw*math.cos(b),z+.075*math.sin(b)+.004))
            mesh('run',V,[(j*13+k,j*13+k+1,(j+1)*13+k+1,(j+1)*13+k) for j in range(nn) for k in range(12)],mat=m)
        if hi-lo>.12:
            n=160;V=[];sg=24;hit=pour_p(t)>0
            for j in range(n+1):
                z=lo+(hi-lo)*j/n;q=(.115+.022*noise.noise(Vector((0,0,z*1.3+t*9))))*(1+.09*(z-ln))+(.16*math.exp(-(z-ln)/.07) if hit else 0);q*=min(1,((hi-z)/.25+.02))**.5*(1 if hit else min(1,(z-lo)/.2+.02)**.5);cx=.02*noise.noise(Vector((z*.8+t*4,3,0)));V+=[(cx+q*math.cos(math.tau*k/sg),q*math.sin(math.tau*k/sg),z) for k in range(sg)]
            mesh('stream',V,[(j*sg+k,j*sg+(k+1)%sg,(j+1)*sg+(k+1)%sg,(j+1)*sg+k) for j in range(n) for k in range(sg)],mat=m)
        r=s.render;r.use_border=r.use_crop_to_border=True;r.border_min_x,r.border_max_x=CROP[0]/1600,CROP[1]/1600;r.border_min_y,r.border_max_y=0,1
    block(0,lv if i>=0 and pour_p(t)>0 else .42);render(KEYS+name+'.png')
TURN=.62                                              # shows the slanted face of the finished lipstick
def sett(i,name):
    start();t=T_SET+i/SK;stage(mix(-.17,.19,io(t,T_SET+.10,T_SET+1.05)),mix(50,45,io(t,T_SET+.10,T_SET+1.05)));u=io(t,T_SET,T_SET+.75);cool=ss(t,T_SET+.2,T_SET+1.2)
    if u<1: block(u*6.5,3.26 if u<.02 else .42)
    o=slug(3.26,hot(cool,1-ss(u,.15,.6)));me=o.data;c=1.84
    for v in me.vertices: v.co.z-=c
    fl=io(t,T_SET+.45,T_SET+1.15);dn=ss(t,T_SET+1.22,T_SET+1.42);o.rotation_euler=(0,math.pi*fl,0);o.location=(0,0,mix(c,4.02,io(t,T_SET+.30,T_SET+.85))-.62*dn-.05*math.sin(math.pi*seg(t,T_SET+1.42,T_SET+1.56)))
    o.rotation_euler=(0,math.pi*fl,TURN*fl)
    x=mix(9,0,1-(1-seg(t,T_SET+.55,T_SET+1.15))**3)
    for q in tube(WR,ch=.75,bh=2.35): q.location=(x,0,2.35)
    render(KEYS+name+'.png')
def mess(i,name):
    start();toplight();m=wax();e=mess_p(T_MESS+i/HK);Ls=[spline(P,50)[1] for P,_,_ in MESS];d=e*sum(Ls);pos=None
    for k,((P,W_,sd),L) in enumerate(zip(MESS,Ls)):
        if d<=0: break
        q=min(1,d/L);d-=L;last=k==len(MESS)-1
        if q*L>.1: smear(P,W_,sd,m,ds=.02,nu=280,dry=.42 if last else (.30 if k==3 else 0),tail=.8,groove=1. if last else .55,z0=.016*k,end=q)
        C,_=spline(P,600);j=min(599,int(q*599));pos=C[j];z=.016*k;tan=(C[min(599,j+4)]-C[max(0,j-4)])/((min(599,j+4)-max(0,j-4))/599*L)
    if pos is not None:
        o=lipstick((pos[0]-.05,pos[1]-.05,z+.09),math.radians(-28),R=1.38,L=3.3);v=(mess_p(T_MESS+(i+.5)/HK)-mess_p(T_MESS+(i-.5)/HK))*sum(Ls) if i<NX-1 else 0
        if v>.02: # real motion blur, only the lipstick moves
            s=bpy.context.scene;bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR';s.frame_set(1);b=o.location.copy();d=Vector((*(tan*v),0))
            for f,k in((0,-1),(2,1)): o.location=b+d*k;o.keyframe_insert('location',frame=f)
            s.frame_set(1);s.render.use_motion_blur=True;s.render.motion_blur_shutter=.55
    top_cam();render(KEYS+name+'.png');fastmask(name)
def final(i,name):
    start();c=lin(SHADES[i]);stage(-.17,58,tuple(x*1.0 for x in c));o=slug(3.0,wax(tuple(min(1,x*1.7+.004) for x in c),rough=.22,bump=.05,name='shade'))
    o.rotation_euler=(0,math.pi,TURN);o.location=(0,0,2.35+2.38);[setattr(q,'location',(0,0,2.35)) for q in tube(WR,ch=.75,bh=2.35)]
    b=[n for n in o.data.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];b.inputs['Specular IOR Level'].default_value=.12;b.inputs['Coat Weight'].default_value=.10
    render(KEYS+name+'.png')
JOBS=[('final',final,f'f{i}',i) for i in range(3)]+[('pour',pour,'p_empty',-1)]+[(k,fn,f'{p}{i:03d}',i) for k,fn,p,n in(('hero',hero,'h',NH),('melt',melt,'m',NM),('pour',pour,'p',NP),('set',sett,'s',NS),('mess',mess,'x',NX)) for i in range(n) if i%step==0 or i==n-1]
JOBS=[j for j in JOBS if not only or j[0] in only][lane::lanes];t0=time.time()
for c,(k,fn,name,i) in enumerate(JOBS):
    f=KEYS+name+('_m.png' if k in('hero','mess') else '.png')
    if os.path.exists(f): continue
    a=time.time();fn(i,name);print('done',name,round(time.time()-a,1),f'{c+1}/{len(JOBS)}',round(time.time()-t0),flush=True)
