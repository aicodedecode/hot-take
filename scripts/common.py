# Blender (Cycles) toolbox: studio, materials and shapes shared by every render job
import bpy,math,random,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));SKILL=os.path.dirname(HERE)
WORK=os.path.abspath(os.environ.get('WORK',SKILL+'/work'));OUT=WORK+'/out/';os.makedirs(OUT,exist_ok=True)
DRAFT=float(os.environ.get('QUALITY','1'))   # 0.2 = quick noisy preview, 1 = final
from mathutils import Vector,noise,Euler
import numpy as np
def reset(w=800,h=900,spp=64,transparent=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles
    c.device='CPU';c.samples=max(4,int(spp*DRAFT));c.use_adaptive_sampling=True;c.adaptive_threshold=.04
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=10;c.transmission_bounces=10;c.transparent_max_bounces=24;c.glossy_bounces=5;c.diffuse_bounces=3;c.volume_bounces=0
    c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=6;c.blur_glossy=.5
    s.render.film_transparent=transparent;c.film_transparent_glass=transparent
    s.render.resolution_x=w;s.render.resolution_y=h;s.render.use_persistent_data=True
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - High Contrast';s.view_settings.exposure=.45
    s.render.image_settings.file_format='PNG'
    return s
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);
        try: s.m.use_nodes=True
        except Exception: pass
        s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,k,**kw):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in kw.items():
            if a in('i',):
                for q,v in b.items():
                    if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,x.inputs[q])
                    else: x.inputs[q].default_value=v
            else: setattr(x,a,b)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def ramp(s,fac,stops):
        r=s.n('ValToRGB');s.l(fac,r.inputs[0]);e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p;q.color=(*c,1) if len(c)==3 else c
        return r.outputs[0]
def lin(h): 
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)
def mesh(name,v,f,smooth=True,mat=None):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def lathe(name,prof,seg=128,mat=None):
    v=[];f=[];idx=[]
    for r,z in prof:
        if r<1e-6: idx.append([len(v)]*seg);v.append((0,0,z))
        else:
            b=len(v);v+=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for i in range(seg)];idx.append([b+i for i in range(seg)])
    for a,b in zip(idx,idx[1:]):
        for i in range(seg):
            j=(i+1)%seg;q=[a[i],a[j],b[j],b[i]];q=list(dict.fromkeys(q))
            if len(q)>2:f.append(q)
    return mesh(name,v,f,mat=mat)
def fillet(pts,rad,n=6):
    out=[]
    for i,p in enumerate(pts):
        r=rad[i]
        if r==0 or i in(0,len(pts)-1): out.append(p);continue
        p=Vector(p);a=(Vector(pts[i-1])-p);b=(Vector(pts[i+1])-p);r=min(r,a.length*.49,b.length*.49);A=p+a.normalized()*r;B=p+b.normalized()*r
        for k in range(n+1):
            t=k/n;out.append(tuple(A*(1-t)**2+p*2*t*(1-t)+B*t*t))
    return out
# ------------ materials
def shadow_clear(g,bsdf,k=(.93,.95,.96)):
    lp=g.n('LightPath');tr=g.n('BsdfTransparent',i={'Color':(*k,1)});mx=g.n('MixShader');g.l(lp.outputs['Is Shadow Ray'],mx.inputs[0]);g.l(bsdf.outputs[0],mx.inputs[1]);g.l(tr.outputs[0],mx.inputs[2]);return mx
# ------------ studio
BG=lin('#ecdccb')
def studio(bg=BG,floor=True):
    s=bpy.context.scene;w=bpy.data.worlds.new('w');s.world=w
    try:w.use_nodes=True
    except Exception:pass
    t=w.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputWorld');b=t.nodes.new('ShaderNodeBackground');b.inputs[0].default_value=(.97,.92,.86,1);b.inputs[1].default_value=.6;t.links.new(b.outputs[0],o.inputs[0])
    if floor:
        g=N('sweep');d=g.n('BsdfDiffuse',i={'Color':(*bg,1)});g.l(d.outputs[0],g.out.inputs[0])
        v=[];f=[];P=[(-14,0),(3,0)]+[(3+3.5*math.sin(a),3.5-3.5*math.cos(a)) for a in np.linspace(.1,math.pi/2,14)]+[(6.5,16)]
        for y,z in P: v+=[(-30,y,z),(30,y,z)]
        f=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)];mesh('sweep',v,f,mat=g.m)
    def area(loc,to,sx,sy,p,col=(1,1,1),spread=math.pi):
        l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;l.color=col;l.spread=spread;ob=bpy.data.objects.new('a',l);ob.location=loc;ob.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(ob);return ob
    return area
def camera(loc,to,lens=85,dof=None,fstop=2.8,shift=(0,0)):
    s=bpy.context.scene;c=bpy.data.cameras.new('c');c.lens=lens;o=bpy.data.objects.new('c',c);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o);s.camera=o;c.shift_x,c.shift_y=shift
    if dof: c.dof.use_dof=True;c.dof.focus_distance=dof;c.dof.aperture_fstop=fstop
    return o
H=2.7;RI=.80;RO=.88;ZI=.2
def render(path): 
    bpy.context.scene.render.filepath=path;bpy.ops.render.render(write_still=True)
