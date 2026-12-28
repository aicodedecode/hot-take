"""Everything, start to finish: pictures, text, video, web page. render_all.py [--draft|--web]   run it again to continue"""
import os,subprocess,sys,time
from paths import WORK,HERE
d='--draft' in sys.argv;q='--web' in sys.argv;t=time.time()
# width, samples, every n-th picture, scenes. The pictures left out are filled in between two neighbours.
# The fast paint scene keeps every picture, and can be smaller because the lipstick is motion-blurred.
P=[(640,6,2,'final','pour'),(640,6,6,'hero'),(640,6,4,'set'),(640,6,6,'melt'),(640,6,3,'mess')] if d else [(1600,14,1,'final','pour'),(1600,14,2,'hero'),(1600,12,2,'set'),(1600,12,2,'melt'),(1280,10,1,'mess')]
if q:P=[(1280,12,2,'final','pour'),(1280,12,6,'hero'),(1280,12,4,'set'),(1280,12,6,'melt'),(1280,12,2,'mess')]
def run(*a,tries=1):
    for k in range(tries):
        r=subprocess.run([sys.executable,'-u',HERE+'/'+a[0],*map(str,a[1:])],cwd=HERE).returncode
        if r==0: return
        print('stopped with code',r,'- trying again' if k<tries-1 else '',flush=True);time.sleep(3)
    sys.exit(r)
run('ui.py')
for w,s,n,*k in P: run('anim.py',w,s,'0/1',n,*k,tries=4)
if not q: run('comp.py','video',30 if d else 60)
run('export_web.py',WORK+'/web');print('all done in',round((time.time()-t)/60),'minutes:',WORK)
