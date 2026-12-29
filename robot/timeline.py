"""Casa cada cena com a palavra em que ela entra. As âncoras são trechos do próprio roteiro."""
import sys, copy
from common import *
def main(ep):
    E = load(ep); B = build_dir(ep); C = json.loads((B / 'chars.json').read_text()); ch = C['chars']; text = ''.join(c[0] for c in ch); err = []
    def find(a, frm):
        i = text.find(a, frm)
        if i < 0: err.append(f"âncora não encontrada (ou fora de ordem): {a!r}"); return frm
        return i
    def walk(o, frm):
        if isinstance(o, dict):
            if 'at' in o: o['t'] = ch[find(o['at'], frm)][1]
            for v in o.values(): walk(v, frm)
        elif isinstance(o, list):
            for v in o: walk(v, frm)
    pos = 0; scenes = []
    for s in copy.deepcopy(E['scenes']):
        a = s.pop('at')
        if a.startswith('@'): s['t0'] = C['pauses'][a[1:]][0] - .1
        else: pos = find(a, pos); s['t0'] = max(0, ch[pos][1] - .32); walk(s, pos)
        scenes.append(s)
    scenes[0]['t0'] = 0; end = C['end'] + .1; scenes.append({'type': 'end', 't0': end})
    for a, b in zip(scenes, scenes[1:]):
        d = b['t0'] - a['t0']
        if d < 1.1: err.append(f"cena curta demais ({d:.1f} s): {a['type']} em {a['t0']:.1f}")
        if d > 17: err.append(f"cena longa demais ({d:.1f} s): {a['type']} em {a['t0']:.1f}")
    words, w = [], None
    for c, s, e in ch:
        if c.isspace():
            if w: words.append(w); w = None
        elif w: w[0] += c; w[2] = e
        else: w = [c, s, e]
    if w: words.append(w)
    pieces, p = [], 0
    for a, b in E['short']:
        i = find(a, p); j = find(b, i) + len(b) - 1; p = j; pieces.append([max(0, ch[i][1] - (.3 if pieces else .5)), ch[j][2] + .28])
    dur = sum(b - a for a, b in pieces) + 3.2
    if not 58 <= dur <= 95: err.append(f'corte vertical com {dur:.0f} s; o alvo é de 60 a 90 s')
    if err: fail(err)
    cr = json.loads((B / 'credits.json').read_text()) if (B / 'credits.json').exists() else {}
    for s in scenes:
        k = s.get('id') or s.get('portrait')
        if k: s['credit'] = cr.get(k, '')
    T = {'titleLines': E['titleLines'], 'next': E['next'], 'thumb': E['thumb'], 'scenes': scenes, 'words': words, 'end': end, 'outro': 12.5, 'pieces': pieces}
    (B / 'timeline.json').write_text(json.dumps(T, ensure_ascii=False)); srt(words, B / f"{E['slug']}-en.srt")
    print(f'{len(scenes)} cenas, {end + 12.5:.0f} s no longo, {dur:.0f} s no vertical')
def srt(W, path):
    f = lambda t: f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t % 1 * 1000):03d}'; cues, g = [], []
    for w in W:
        if g and (len(' '.join(x[0] for x in g)) + len(w[0]) > 74 or g[-1][0][-1] in '.!?' or w[1] - g[-1][2] > .7): cues.append(g); g = []
        g.append(w)
    cues.append(g); out = []
    for i, g in enumerate(cues):
        s = ' '.join(x[0] for x in g); e = g[-1][2] + .15
        if i + 1 < len(cues): e = min(e, cues[i + 1][0][1])
        if len(s) > 40: k = min((abs(j - len(s) / 2), j) for j, c in enumerate(s) if c == ' ')[1]; s = s[:k] + '\n' + s[k + 1:]
        out.append(f'{i + 1}\n{f(g[0][1])} --> {f(e)}\n{s}\n')
    path.write_text('\n'.join(out), encoding='utf-8')
if __name__ == '__main__': main(sys.argv[1])
