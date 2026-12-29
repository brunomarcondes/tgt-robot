"""Desenha os quadros no Chrome sem tela. Uso: render.py EP long|short PARTE TOTAL | probe | thumb | stills t1 t2"""
import sys, base64, subprocess
from common import *
from playwright.sync_api import sync_playwright
NM = ROOT / 'node_modules'
def page(b, ep, short):
    B = build_dir(ep); w, h = (1080, 1920) if short else (1920, 1080); pg = b.new_page(viewport={'width': w, 'height': h}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.errs = errs
    css = f"@font-face{{font-family:'Rozha One';src:url('file://{NM}/@fontsource/rozha-one/files/rozha-one-latin-400-normal.woff2')}}@font-face{{font-family:'Archivo';font-weight:100 900;src:url('file://{NM}/@fontsource-variable/archivo/files/archivo-latin-wght-normal.woff2')}}"
    (B / 'page.html').write_text(f'<!doctype html><meta charset=utf-8><style>{css}</style><body></body>'); pg.goto(f'file://{B}/page.html')
    pg.evaluate("Promise.all([400,500,600,700,800].map(w=>document.fonts.load(w+' 40px Archivo')).concat(document.fonts.load('40px \"Rozha One\"')))")
    for f in ('d3-array/dist/d3-array.min.js', 'd3-geo/dist/d3-geo.min.js', 'topojson-client/dist/topojson-client.min.js'): pg.add_script_tag(path=str(NM / f))
    T = json.loads((B / 'timeline.json').read_text()); world = (NM / 'world-atlas/countries-50m.json').read_text()
    pg.evaluate(f"(()=>{{const w={world};window.GEO=topojson.feature(w,w.objects.countries)}})()")
    pg.evaluate("([e,w,h,p])=>{window.EP=e;window.VW=w;window.VH=h;window.PIECES=p;window.IMGS={}}", [T, w, h, T['pieces'] if short else None])
    for f in sorted((B / 'images').glob('*.jpg')) if (B / 'images').exists() else []:
        pg.evaluate("([k,d])=>new Promise(r=>{const i=new Image();i.onload=r;i.src='data:image/jpeg;base64,'+d;window.IMGS[k]=i})", [f.stem, base64.b64encode(f.read_bytes()).decode()])
    pg.add_script_tag(path=str(ROOT / 'engine/engine.js'))
    if errs: fail(errs)
    return pg
def main():
    ep, kind = sys.argv[1], sys.argv[2]; B = build_dir(ep)
    with sync_playwright() as p:
        exe = os.environ.get('CHROME') or next((x for x in ('/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(x)), None)
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        if kind == 'thumb': (B / 'thumb.png').write_bytes(base64.b64decode(page(b, ep, False).evaluate('thumb()')))
        elif kind == 'stills':
            short = sys.argv[3] == 'short'; pg = page(b, ep, short)
            for t in map(float, sys.argv[4:]): (B / f"st_{'s' if short else 'l'}_{t:06.2f}.jpg").write_bytes(base64.b64decode(pg.evaluate(f'shot({t})')))
            print(pg.evaluate('WARN'), pg.errs)
        elif kind == 'probe':                  # confere textos cortados e quadros vazios antes de gastar tempo no render
            bad = []
            for short in (False, True):
                pg = page(b, ep, short); end = pg.evaluate('END'); n = int(end * 2); empty = 0
                for i in range(n):
                    t = i / 2 + .2; r = pg.evaluate(f'probe({min(t, end - 1)})')
                    empty = empty + 1 if r < .003 else 0
                    if empty == 6: bad.append(f"{'vertical' if short else 'longo'}: tela quase vazia por volta de {t:.0f} s")
                bad += [f"{'vertical' if short else 'longo'}: {m}" for m in pg.evaluate('WARN')] + pg.errs
            if bad: fail(sorted(set(bad)))
            print('quadros conferidos, sem texto cortado nem tela vazia')
        else:
            short, i, n = kind == 'short', int(sys.argv[3]), int(sys.argv[4]); pg = page(b, ep, short); N = round(pg.evaluate('END') * 30); a, z = N * i // n, N * (i + 1) // n; out = B / f'{kind}_{i:02d}.mp4'; tmp = B / f'tmp_{kind}_{i:02d}.mp4'
            ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '30', '-i', '-', '-vf', 'format=yuv420p', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-threads', '2', str(tmp)], stdin=subprocess.PIPE)
            for f in range(a, z): ff.stdin.write(base64.b64decode(pg.evaluate(f'shot({f / 30})')))
            ff.stdin.close()
            if ff.wait() or pg.errs: fail(['falha no render'] + pg.errs)
            tmp.rename(out); print(out.name, z - a, 'quadros')
        b.close()
main()
