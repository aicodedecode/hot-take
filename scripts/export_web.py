"""Writes the live page: export_web.py <out folder>."""
import os,sys,json,shutil;os.environ['WEB']='1'
from comp import *;from paths import CFG
out=sys.argv[1];C=json.load(open(CFG)) if isinstance(CFG,str) else dict(CFG);fps=18;start=.35;end=11.0;os.makedirs(out+'/frames',exist_ok=True);n=int((end-start)*fps)+1;q=[cv2.IMWRITE_WEBP_QUALITY,76]
for i in range(n): cv2.imwrite(f'{out}/frames/{i:03d}.webp',frame(start+i/fps),q)
for i in range(3):
    cv2.imwrite(f'{out}/shade{i}.webp',rd(f'f{i}'),[cv2.IMWRITE_WEBP_QUALITY,84])
C.update(start=start,n=n,fps=fps,focus=FOCUS,t={'mess':T_MESS,'set':T_SET});R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
h=open(R+'/web/template.html').read().replace('/*CONFIG*/{}',json.dumps(C,ensure_ascii=False));open(out+'/index.html','w').write(h)
for f in('instrument-sans-wdth.woff2','instrument-sans-LICENSE.txt'): shutil.copy(R+'/assets/fonts/'+f,out)
print('ok',n,round(sum(os.path.getsize(os.path.join(d,f)) for d,_,F in os.walk(out) for f in F)/1e6,1),'MB')
