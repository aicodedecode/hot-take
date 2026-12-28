"""check_web.py <folder> <out prefix> : opens the page on a computer and a phone, scrolls through it, saves sheets and reports problems"""
import sys,io,threading,functools,http.server;from playwright.sync_api import sync_playwright;from PIL import Image;from ui import browser
D,O=sys.argv[1:3]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
http.server.ThreadingHTTPServer.request_queue_size=256
S=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=S.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{S.server_port}/'
T=[.35,.8,1.3,1.8,2.8,3.8,5,6.0,7.2,8.7,9.4,9.8,10.3,11]
with sync_playwright() as p:
    b=browser(p)
    for n,w,h,m,c in[q for q in(('desktop',1440,810,False,4),('phone',390,844,True,7),('tablet',1024,768,True,5),('tabletup',820,1180,True,6),('wide',1920,900,False,4)) if len(sys.argv)<4 or q[0] in sys.argv[3:]]:
        g=b.new_page(viewport={'width':w,'height':h},is_mobile=m,has_touch=m) if m else b.new_page(viewport={'width':w,'height':h});E=[];g.on('console',lambda x:E.append(x.text) if x.type=='error' else 0);g.on('pageerror',lambda x:E.append(str(x)));g.on('response',lambda r:E.append(f'{r.status} {r.url}') if r.status>399 else 0)
        g.goto(U);g.wait_for_load_state('networkidle',timeout=60000);I=[]
        for t in T:
            g.evaluate("t=>{const s=document.querySelector('#story');scrollTo(0,s.offsetTop+(s.offsetHeight-innerHeight)*(t-.35)/10.65)}",t);g.wait_for_timeout(900);I.append(Image.open(io.BytesIO(g.screenshot())))
        g.click('#pick button:nth-child(2)');g.wait_for_timeout(260);I.append(Image.open(io.BytesIO(g.screenshot())));g.wait_for_timeout(600);g.click('#pick button:nth-child(3)');g.wait_for_timeout(900);I.append(Image.open(io.BytesIO(g.screenshot())))
        g.evaluate("document.querySelector('#more').scrollIntoView()");g.wait_for_timeout(600);I.append(Image.open(io.BytesIO(g.screenshot())));g.evaluate("scrollTo(0,1e9)");g.wait_for_timeout(300);I.append(Image.open(io.BytesIO(g.screenshot())))
        print(n,'errors:',E,'sideways scroll:',g.evaluate('document.documentElement.scrollWidth>innerWidth'));k=1800//c;H=k*h//w;R=-(-len(I)//c);o=Image.new('RGB',(k*c,H*R))
        for i,a in enumerate(I):o.paste(a.convert('RGB').resize((k,H),3),((i%c)*k,(i//c)*k))
        o.save(f'{O}_{n}.jpg',quality=88);g.close()
    b.close()
