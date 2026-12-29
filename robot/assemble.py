"""Junta as partes, mixa voz e trilha, confere o resultado e escreve a descrição."""
import sys, subprocess, re
from common import *
def run(*a): return subprocess.run(a, check=True, capture_output=True, text=True)
def main(ep, mode):
    E = load(ep); B = build_dir(ep); T = json.loads((B / 'timeline.json').read_text()); err = []
    for kind, name in (('long', E['slug']), ('short', E['slug'] + '-vertical')):
        parts = sorted(B.glob(f'{kind}_[0-9][0-9].mp4')); (B / 'l.txt').write_text(''.join(f"file '{p}'\n" for p in parts)); run('ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(B / 'l.txt'), '-c', 'copy', str(B / f'v_{kind}.mp4'))
        voice = '[0:a]anull' if mode == 'mock' else '[0:a]highpass=70,loudnorm=I=-16:TP=-2'
        run('ffmpeg', '-y', '-v', 'error', '-i', str(B / f'voice_{kind}.wav'), '-i', str(B / f'music_{kind}.wav'), '-filter_complex', voice + ',aresample=48000,asplit[v1][v2];[1:a]volume=-15dB,aresample=48000[m];[m][v1]sidechaincompress=threshold=.03:ratio=3:attack=60:release=500[d];[v2][d]amix=2:normalize=0:duration=longest,volume=4.2dB,alimiter=limit=.8:level=0:attack=5:release=80[a]', '-map', '[a]', str(B / f'mix_{kind}.wav'))
        out = B / f'{name}.mp4'; run('ffmpeg', '-y', '-v', 'error', '-i', str(B / f'v_{kind}.mp4'), '-i', str(B / f'mix_{kind}.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out))
        if out.stat().st_size > 98e6:           # a Windsor aceita até 100 MB
            d = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)).stdout); k = int(92e6 * 8 / d / 1000 - 200); tmp = B / 'small.mp4'
            run('ffmpeg', '-y', '-v', 'error', '-i', str(out), '-c:v', 'libx264', '-b:v', f'{k}k', '-maxrate', f'{k * 2}k', '-bufsize', f'{k * 3}k', '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', str(tmp)); tmp.rename(out)
        want = sum(b - a for a, b in T['pieces']) + 3.2 if kind == 'short' else T['end'] + T['outro']; got = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)).stdout)
        if abs(want - got) > .5: err.append(f'{name}: duração {got:.1f} s, esperado {want:.1f} s')
        lo = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(out), '-vn', '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-1])
        if mode != 'mock' and not -18 < lo < -12: err.append(f'{name}: volume {lo} LUFS')
        print(f'{out.name}: {got:.1f} s, {out.stat().st_size / 1e6:.0f} MB, {lo} LUFS')
    ch = json.loads((B / 'chars.json').read_text())['chars']; text = ''.join(c[0] for c in ch); lines = []
    for a, label in E['chapters']:
        t = 0 if not lines else ch[text.index(a)][1] - .3; lines.append(f'{int(t // 60)}:{int(t % 60):02d} {label}')
    cr = json.loads((B / 'credits.json').read_text()); src = []
    for c in E['claims']:
        for s in c.get('sources', []):
            if s['name'] not in src: src.append(s['name'])
    d = E['intro'] + '\n\nCHAPTERS\n' + '\n'.join(lines) + '\n\nSOURCES\n' + '\n'.join(src) + ('\n\nIMAGE CREDITS\n' + '\n'.join(sorted(set(cr.values()))) if cr else '') + '\n\nNarration uses an AI-generated voice. Maps, charts, illustrations and music are original.\nThis video is about history. It is not financial advice.'
    if len(d) > 4900: err.append('descrição longa demais')
    (B / 'metadata.json').write_text(json.dumps({'title': E['title'], 'description': d, 'tags': E['tags'], 'short_title': E['shortTitle'], 'short_description': E['shortDescription'], 'publish_at': E.get('publishAt')}, ensure_ascii=False, indent=1), encoding='utf-8')
    if err: fail(err)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'eleven')
