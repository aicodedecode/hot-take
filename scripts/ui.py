"""Website text as transparent 1600x900 pictures. All wording comes from config.json."""
import base64,os
from playwright.sync_api import sync_playwright
from paths import WORK,SKILL,CFG as C
BR='<br>'.join;INK='#1d0a0b';CREAM='#f6e9dc'
FONT=base64.b64encode(open(SKILL+'/assets/fonts/instrument-sans-wdth.woff2','rb').read()).decode()
CSS=f'''@font-face{{font-family:Inst;font-weight:400 700;font-stretch:75% 100%;src:url(data:font/woff2;base64,{FONT})}}
*{{box-sizing:border-box;margin:0}}html,body{{width:1600px;height:900px;background:transparent;overflow:hidden}}body{{font:500 24px/1.38 Inst;position:relative}}
.h{{font-weight:700;font-stretch:75%;letter-spacing:-.04em;word-spacing:.07em;line-height:.84}}.a{{position:absolute}}.b{{display:inline-block;font-weight:600;font-size:20px;padding:15px 28px;border-radius:99px}}'''
def nav(c): return f'<div class="a" style="color:{c};left:56px;top:32px;display:flex;gap:44px;align-items:center"><div class="h" style="font-size:36px;letter-spacing:-.03em">{C["brand"]}</div><div style="display:flex;gap:32px;font-size:18px">{"".join(f"<span>{m}</span>" for m in C["menu"])}</div></div>'
def bag(c,k): return f'<div class="a b" style="right:52px;top:26px;padding:11px 22px;font-size:18px;background:{c};color:{k}">{C["bag"]}</div>'
def step(k,x,y,size,c): return f'<div class="a" style="color:{c};left:{x}px;top:{y}px"><div class="h" style="font-size:{size}px;white-space:nowrap">{BR(C[k]["title"])}</div><p style="margin-top:26px;font-size:25px;white-space:nowrap">{BR(C[k].get("text",[]))}</p></div>'
L={'nav_ink':nav(INK)+bag(INK,CREAM),'nav_cream':nav(CREAM)+bag(CREAM,INK),
'hero':f'<div class="a h" style="color:{INK};left:50px;top:150px;font-size:300px">{C["hero"]["title"][0]}</div>',
'hero_b':f'<div class="a h" style="color:{CREAM};left:50px;top:402px;font-size:300px">{C["hero"]["title"][1]}</div>',
'hero2':f'<div class="a" style="color:{INK};left:60px;bottom:44px;font-size:24px">{BR(C["hero"]["text"])}<br><span class="b" style="margin-top:22px;background:{INK};color:{CREAM}">{C["button"]}</span></div>',
'melt':step('melt',72,480,170,CREAM),'pour':step('pour',72,300,170,INK),'set':step('set',930,300,170,INK),
'mess':f'<div class="a h" style="color:{CREAM};left:50px;top:150px;font-size:310px">{BR(C["mess"]["title"])}</div>'}
L['final']=f'<div class="a h" style="color:{CREAM};left:66px;top:196px;font-size:210px">{BR(C["shades"]["title"])}</div>'
for i in range(3):
    L[f'pick{i}']='<div class="a" style="left:74px;top:606px;display:flex;gap:14px">'+''.join(f'<span class="b" style="display:flex;gap:12px;align-items:center;padding:13px 24px 13px 16px;font-size:21px;'+(f'background:{CREAM};color:{INK}' if j==i else f'color:{CREAM};box-shadow:inset 0 0 0 2px {CREAM}')+f'"><i style="width:22px;height:22px;border-radius:50%;background:{h};box-shadow:0 0 0 2px {CREAM}"></i>{n}</span>' for j,(n,h) in enumerate(C['shades']['list']))+'</div>'
def browser(p):
    if os.environ.get('CHROME'): return p.chromium.launch(executable_path=os.environ['CHROME'])
    try: return p.chromium.launch(channel='chrome')
    except Exception: return p.chromium.launch()
if __name__=='__main__':
    os.makedirs(WORK+'/ui',exist_ok=True)
    with sync_playwright() as p:
        br=browser(p);pg=br.new_page(viewport={'width':1600,'height':900})
        for n,h in L.items(): pg.set_content(f'<style>{CSS}</style><body>{h}</body>');pg.evaluate('document.fonts.ready.then(()=>1)');pg.screenshot(path=f'{WORK}/ui/{n}.png',omit_background=True)
        br.close()
    print('ui ok',len(L))
