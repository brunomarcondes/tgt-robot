"""Narração. Usa a ElevenLabs com o tempo de cada letra. Guarda cada parágrafo para não gastar crédito duas vezes."""
import base64, hashlib, subprocess, sys, urllib.request, time
import numpy as np, soundfile as sf
from common import *
SR = 48000
CFG = json.loads((ROOT / 'channel.json').read_text(encoding='utf-8'))
def eleven(text, prev, nxt):
    v = CFG['voice']; body = {'text': text, 'model_id': v['model'], 'seed': v['seed'], 'voice_settings': v['settings']}
    if v['model'] == 'eleven_multilingual_v2': body.update(previous_text=prev[-300:], next_text=nxt[:300])
    key = hashlib.sha256(json.dumps([v['id'], body], sort_keys=True).encode()).hexdigest()[:16]
    f = ROOT / 'cache' / 'voice' / f'{key}.json'; f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v['id']}/with-timestamps?output_format=mp3_44100_128", json.dumps(body).encode(), {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
        for n in range(4):
            try: f.write_bytes(urllib.request.urlopen(req, timeout=300).read()); break
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:300]
                if e.code in (400, 422) and 'voice_settings' in body and 'setting' in msg.lower():
                    body.pop('voice_settings'); req.data = json.dumps(body).encode(); print('::warning::ajuste de velocidade não aceito; usei o padrão da voz'); continue
                if e.code in (429, 500, 502, 503) and n < 3: time.sleep(8 * (n + 1)); continue
                fail([f'ElevenLabs respondeu {e.code}: {msg}'])
    r = json.loads(f.read_text()); mp3 = f.with_suffix('.mp3'); mp3.write_bytes(base64.b64decode(r['audio_base64']))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp3), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    mp3.unlink(); a = r['alignment']
    return np.frombuffer(raw, np.float32), a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']
def mock(text, *_):                            # ensaio sem voz: serve para testar o vídeo sem gastar crédito
    t, st, en = .05, [], []
    for ch in text:
        d = .058 + (.32 if ch in '.!?:' else .16 if ch == ',' else 0); st.append(t); t += d; en.append(t)
    return np.zeros(int((t + .1) * SR), np.float32), list(text), st, en
def main(ep, mode):
    if mode == 'teste': CFG['voice'].update(CFG['test_voice'])   # voz gratuita, só para avaliar; nunca publica
    E = load(ep); P = paragraphs(E); out, chars, pauses = [np.zeros(int(.55 * SR), np.float32)], [], {}
    t = .55; i = 0
    for item in E['script']:
        if isinstance(item, dict):
            pauses[item['id']] = [t, t + item['pause']]; out.append(np.zeros(int(item['pause'] * SR), np.float32)); t += item['pause']; continue
        a, c, s, e = (mock if mode == 'mock' else eleven)(item, P[i - 1] if i else '', P[i + 1] if i + 1 < len(P) else '')
        got = ''.join(c)
        if got.strip() != item.strip(): fail([f'a voz devolveu um texto diferente no parágrafo {i + 1}'])
        off = len(got) - len(got.lstrip()); c, s, e = c[off:off + len(item)], s[off:], e[off:]
        chars += [[ch, t + x, t + y] for ch, x, y in zip(c, s, e)] + [['\n', t + e[len(item) - 1], t + e[len(item) - 1]]]
        gap = np.zeros(int(CFG['voice']['gap'] * SR), np.float32); out += [a, gap]; t += (len(a) + len(gap)) / SR; i += 1
    v = np.concatenate(out); sf.write(build_dir(ep) / 'voice.wav', v, SR)
    (build_dir(ep) / 'chars.json').write_text(json.dumps({'chars': chars, 'pauses': pauses, 'end': t}))
    print(f'narração: {t:.1f} s, {sum(map(len, P))} caracteres, modo {mode}')
if __name__ == '__main__': main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'eleven')
