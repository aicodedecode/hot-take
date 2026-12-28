"""Builds the film from the rendered pictures. comp.py stills 0,1.2,...  |  comp.py video [fps]"""
import cv2,numpy as np,os,sys,subprocess;from collections import OrderedDict
from paths import WORK,CFG;from timeline import *
W,H,FPS=1600,900,60;K=WORK+'/keys/';WEB=bool(os.environ.get('WEB'));cv2.setNumThreads(3)
_c=OrderedDict()
def rd(n,w=W,h=H):
    if n not in _c:
        a=cv2.imread(K+n+'.png')
        if a is None: sys.exit('missing '+n)
        _c[n]=a if a.shape[1]==w and a.shape[0]==h else cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC)
        while len(_c)>24:_c.popitem(last=False)
    _c.move_to_end(n);return _c[n]
have=lambda p,n:[i for i in range(n) if os.path.exists(f'{K}{p}{i:03d}.png')]
HV={p:have(p,n) for p,n in(('h',NH),('m',NM),('p',NP),('s',NS),('x',NX))}
DIS=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);yy,xx=np.mgrid[0:H,0:W].astype(np.float32);_f=OrderedDict()
def tween(A,B,k,key):
    if key not in _f:
        g=[cv2.cvtColor(q,6) for q in(A,B)];_f[key]=(DIS.calc(*g,None),DIS.calc(*g[::-1],None))
        while len(_f)>4:_f.popitem(last=False)
    F,G=_f[key];h,w=A.shape[:2];x,y=xx[:h,:w],yy[:h,:w];return cv2.addWeighted(cv2.remap(A,x-F[...,0]*k,y-F[...,1]*k,1,borderMode=1),1-k,cv2.remap(B,x-G[...,0]*(1-k),y-G[...,1]*(1-k),1,borderMode=1),k,0)
def key(p,f,w=W,h=H,flow=True):
    L=HV[p];f=min(L[-1],max(L[0],f));a=max(i for i in L if i<=f);b=min(i for i in L if i>=f)
    if a==b: return rd(f'{p}{a:03d}',w,h).copy()
    k=(f-a)/(b-a);A,B=rd(f'{p}{a:03d}',w,h),rd(f'{p}{b:03d}',w,h)
    if k<.02: return A.copy()
    if k>.98: return B.copy()
    return tween(A,B,k,(p,a)) if flow else (A if k<.5 else B).copy()
def pmask(p,f):
    L=HV[p];i=min(L,key=lambda q:abs(q-f));m=rd(f'{p}{i:03d}_m');return m[...,2].astype(np.float32)/255,m[...,1].astype(np.float32)/255
UI={}
for f in os.listdir(WORK+'/ui'):
    a=cv2.imread(WORK+'/ui/'+f,-1).astype(np.float32);ys=np.where(a[...,3].any(1))[0];xs=np.where(a[...,3].any(0))[0];y0,y1,x0,x1=ys[0],ys[-1]+1,xs[0],xs[-1]+1;UI[f[:-4]]=(a[y0:y1,x0:x1,:3],a[y0:y1,x0:x1,3:]/255,x0,y0)
def put(im,n,op=1.,dy=0,m=None):
    """text layer; m: only where this mask is on"""
    if op<=.004: return im
    c,a,x,y=UI[n];h,w=a.shape[:2];y=int(round(y+dy));a0,a1=max(0,-y),min(h,H-y)
    if a1<=a0: return im
    d=im[y+a0:y+a1,x:x+w];q=a[a0:a1]*op
    if m is not None: q=q*m[y+a0:y+a1,x:x+w,None]
    d[:]=(d*(1-q)+c[a0:a1]*q+.5).astype(np.uint8);return im
def slide(a,b,s,soft=110,drift=.30):
    """scroll from page a to page b"""
    if s<=0: return a
    if s>=1: return b
    y0=(1-s)*(H+soft);A=cv2.warpAffine(a,np.float32([[1,0,0],[0,1,-s*H*.62]]),(W,H),borderMode=1);B=cv2.warpAffine(b,np.float32([[1,0,0],[0,1,y0*drift]]),(W,H),borderMode=1);e=np.clip((np.arange(H)-(y0-soft))/soft,0,1);e=(e*e*(3-2*e))[:,None,None].astype(np.float32);return (A*(1-e)+B*e+.5).astype(np.uint8)
rg=np.random.default_rng(5);_n=lambda n,a,k:cv2.GaussianBlur(np.interp(np.arange(H),np.linspace(0,H,n),rg.normal(0,a,n)).reshape(-1,1),(1,0),sigmaX=.1,sigmaY=k).ravel();_r=_n(9,26,28)+_n(70,7,3.5)
def wipe(a,b,s):
    """the next shade is dragged across like a stroke of paint"""
    if s<=0: return a
    if s>=1: return b
    E=-120+s*(W+620)-.38*np.arange(H)+_r;d=E[:,None]-xx;m=np.clip(d/2.5+.5,0,1)[...,None];r=np.exp(-((d-9)/6)**2)*.45-np.exp(-((d-22)/8)**2)*.22;o=a*(1-m)+b*m;sh=np.exp(-np.clip(-d,0,99)/12)*(d<0)*.35;return np.clip(o*(1+r*m[...,0]-sh)[...,None]+r[...,None].clip(0)*m*40,0,255).astype(np.uint8)
DARK=None
def meltim(t):
    global DARK
    if DARK is None: k=1-.62*np.clip(1-np.hypot(xx/760,(H-yy)/640),0,1);DARK=k[...,None]
    return (key('m',(t-T_MELT0)*MK)*DARK).astype(np.uint8)
FE=None
def pourim(t):
    global FE
    im=rd('p_empty').copy();x0,x1=CROP
    if t<T_POUR: return im
    c=key('p',(t-T_POUR)*PK,x1-x0,H)
    if FE is None: n=x1-x0;q=np.arange(n);FE=np.clip(np.minimum(q,n-1-q)/24,0,1)[None,:,None].astype(np.float32)
    im[:,x0:x1]=(im[:,x0:x1]*(1-FE)+c*FE+.5).astype(np.uint8);return im
def finalim(t):
    P=[(11.15,1),(11.75,2),(12.35,0)];im=rd('f0').copy()
    if WEB: return im
    for a,i in P: im=wipe(im,rd(f'f{i}'),io(t,a,a+.42))
    return im
def shade(t): return 0 if t<11.35 else 1 if t<11.95 else 2 if t<12.55 else 0
FOCUS=[397,900,990,496,1100,1000]                     # what phones look at in each scene, 0..1600
S1,S2,S3,S4=(1.45,2.15),(3.45,4.15),(7.50,8.10),(9.95,10.60)
def frame(t):
    pad=lambda q:np.ones((H,W),np.float32)*q;s1,s2,s3,s4=(io(t,*q) for q in(S1,S2,S3,S4));tm=lambda a,b,c,d:(ss(t,a,b)*(1-ss(t,c,d)),(1-ss(t,a,b))*44-ss(t,c,d)*66)
    light=None                                        # where the menu is cream
    if s1<1:
        im=key('h',t*HK)
        if not WEB: p,l=pmask('h',t*HK);im=put(im,'hero',m=1-l);im=put(im,'hero_b',m=p);im=put(im,'hero2',m=1-l)
        light=pad(0)
        if s1>0: im=slide(im,meltim(t),s1);light=np.repeat(np.clip((np.arange(H)-(1-s1)*(H+110)+70)/30,0,1)[:,None],W,1).astype(np.float32)
    elif s2<1:
        im=meltim(t);light=pad(1)
        if not WEB: o,d=tm(1.95,2.3,3.4,3.65);im=put(im,'melt',o,d)
        if s2>0: im=slide(im,pourim(t),s2);light=1-np.repeat(np.clip((np.arange(H)-(1-s2)*(H+110)+70)/30,0,1)[:,None],W,1).astype(np.float32)
    elif t<S3[1]:
        im=pourim(t) if t<T_SET else key('s',(t-T_SET)*SK);light=pad(0)
        if s3>0: im=slide(im,key('x',(t-T_MESS)*HK),s3)
    elif s4<1:
        f=(t-T_MESS)*HK;im=key('x',f);p,l=pmask('x',f);light=np.clip(p+l,0,1)
        if not WEB: im=put(im,'mess',1.,0,p)
        if s4>0: im=slide(im,finalim(t),s4);light=np.maximum(light,s4)
    else: im=finalim(t);light=pad(1)
    if s2>0 and s3<=0 and not WEB:
        o,d=tm(4.0,4.35,5.55,5.8);im=put(im,'pour',o,d);o,d=tm(6.72,7.0,7.4,7.6);im=put(im,'set',o,d)
    elif not WEB and s3>0 and s3<1: o,d=tm(6.72,7.0,7.4,7.6);im=put(im,'set',o,d)
    if WEB: return im
    if s4>0: o,d=tm(10.35,10.7,99,100);im=put(im,'final',o,d);im=put(im,f'pick{shade(t)}',o,d)
    return put(put(im,'nav_ink',1.,0,1-light),'nav_cream',1.,0,light)
def clock(v):
    """video seconds -> scene seconds: rests on the finished lipstick and on the last picture"""
    return v if v<7.3 else max(7.3,min(D-1/60,v-.35))
if __name__=='__main__':
    if sys.argv[1]=='stills':
        for t in map(float,sys.argv[2].split(',')): cv2.imwrite(f'{WORK}/check_{t:05.2f}.jpg',frame(t),[1,92])
    else:
        FPS=int(sys.argv[2]) if len(sys.argv)>2 else 60;k,parts=map(int,(sys.argv[3] if len(sys.argv)>3 else '0/1').split('/'));out=WORK+(f'/part{k}.mp4' if parts>1 else '/video.mp4');tmp=WORK+f'/tmp{k}.mp4';total=int((D+.35+.5)*FPS);p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','16','-maxrate','22M','-bufsize','30M','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',tmp],stdin=subprocess.PIPE)
        for i in range(total*k//parts,total*(k+1)//parts): p.stdin.write(frame(clock(i/FPS)).tobytes())
        p.stdin.close();assert p.wait()==0;os.replace(tmp,out);print('ok',out)
