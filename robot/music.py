"""Trilha e efeitos originais, compostos por código: sem direitos de terceiros."""
import sys, numpy as np, soundfile as sf, hashlib
from scipy.signal import butter, sosfilt
from common import *
SR = 48000
def main(ep, kind):
    B = build_dir(ep); T = json.loads((B / 'timeline.json').read_text()); short = kind == 'short'; PC = T['pieces']
    END = sum(b - a for a, b in PC) + 3.2 if short else T['end'] + T['outro']; N = int(END * SR); rng = np.random.default_rng(3); m = np.zeros((N, 2))
    seed = int(hashlib.md5(ep.encode()).hexdigest(), 16); root = (seed % 5) - 2; bpm = 88 + seed % 11       # cada episódio soa um pouco diferente
    def O(t):
        if not short: return t
        a = 0
        for p, e in PC:
            if t < p - .05: return None
            if t <= e: return a + max(0, t - p)
            a += e - p
        return None
    def add(x, t, g=1, pan=0):
        i = int(max(t, 0) * SR); x = x[:max(0, N - i)]; m[i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2); m[i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2)
    lp = lambda x, f, b='low': sosfilt(butter(2, f, b, fs=SR, output='sos'), x); hz = lambda n: 440 * 2 ** ((n + root - 69) / 12)
    def pad(ns, t, d, g):
        n = int((d + 2) * SR); u = np.arange(n) / SR; e = np.clip(u / 1.8, 0, 1) * np.clip((d + 2 - u) / 2, 0, 1)
        for k, q in enumerate(ns):
            for det, p in ((-.12, -.5), (.12, .5)):
                f = hz(q + det * .5); x = sum(np.sin(2 * np.pi * f * h * u + rng.random() * 6) / h ** 1.7 for h in range(1, 6)); add(lp(x, 900) * e * (1 + .12 * np.sin(u * .9 + k)), t, g / len(ns), p)
    def pl(q, t, g, p=0):
        n = int(1.6 * SR); u = np.arange(n) / SR; f = hz(q); add(sum(np.sin(2 * np.pi * f * h * u) * np.exp(-u * (2.4 + h * 1.8)) / h for h in range(1, 7)) * np.minimum(1, u / .004), t, g, p)
    def thud(t, g):
        n = int(.9 * SR); u = np.arange(n) / SR; add(np.sin(2 * np.pi * (48 * u + 4 * (1 - np.exp(-u * 22)))) * np.exp(-u * 6) + .35 * lp(rng.standard_normal(n), 700) * np.exp(-u * 28), t, g)
    def tick(t, g, f=2600, p=0):
        n = int(.06 * SR); u = np.arange(n) / SR; add((np.sin(2 * np.pi * f * u) + .4 * rng.standard_normal(n)) * np.exp(-u * 110), t, g, p)
    def whoosh(t, g):
        n = int(.75 * SR); u = np.arange(n) / SR; add(lp(lp(rng.standard_normal(n), 2200), 300, 'high') * np.sin(np.pi * u / .75) ** 2, t, g)
    b = 240 / bpm; PR = [[[38, 50, 57, 65], [34, 50, 58, 65], [43, 50, 58, 62], [33, 49, 57, 64]], [[33, 48, 57, 60], [41, 53, 57, 60], [38, 50, 53, 57], [40, 52, 56, 59]], [[38, 50, 57, 60], [41, 53, 57, 60], [36, 48, 55, 64], [43, 50, 59, 62]]]
    def chord(t): return PR[2 if t > END * .82 else int(t / (b * 16)) % 2][int(t / (2 * b)) % 4]
    for i in range(int(END / (2 * b)) + 1): pad(chord(i * 2 * b + .01), i * 2 * b, 2 * b, .16)
    for i in range(int(END / (b / 4))):
        t = i * b / 4; c = chord(t + .01)
        if (short or t > 1.2) and t < END - 2.3: pl([c[1], c[3], c[2], c[3] + 12][i % 4], t, .05 if i % 4 else .073, (-.35, .35)[i % 2])
    def hits(o):
        if isinstance(o, dict):
            if 't' in o: yield o['t'], 'cut' if o.get('_cut') else 'item'
            for k, v in o.items():
                if k == 'cut' and isinstance(v, dict): v['_cut'] = 1
                yield from hits(v)
        elif isinstance(o, list):
            for v in o: yield from hits(v)
    for s in T['scenes'][1:]:
        t = O(s['t0'])
        if t is not None: whoosh(t - .06, .18); thud(t + .22, .13)
    for t0, k in hits(T['scenes']):
        t = O(t0)
        if t is None: continue
        thud(t + .25, .5) if k == 'cut' else tick(t, .045, 1700)
    if short:
        thud(0, .6); a = 0
        for p, e in PC: a += e - p; whoosh(a - .06, .2); thud(a + .22, .16)
    u = np.arange(N) / SR; m *= (np.clip(u / (.05 if short else .4), 0, 1) * np.clip((END - u) / 1.2, 0, 1))[:, None]; m *= .75 / np.abs(m).max(); sf.write(B / f'music_{kind}.wav', m, SR)
    v, _ = sf.read(B / 'voice.wav')
    if short:
        parts = []
        for p, e in PC:
            x = v[int(p * SR):int(e * SR)].copy(); k = int(.02 * SR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); parts.append(x)
        v = np.concatenate(parts)
    out = np.zeros(N); out[:min(N, len(v))] = v[:N]; sf.write(B / f'voice_{kind}.wav', out, SR); print(f'trilha {kind}: {END:.1f} s')
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
