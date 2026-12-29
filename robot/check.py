"""Portão de qualidade. Substitui a aprovação humana: se algo falhar aqui, o episódio não é produzido."""
import re, sys
from urllib.parse import urlparse
from common import *
NUM = r'\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|half|percent)\b'
TYPES = set('statement number cards line bars hbars list chain cycle duel name image note map doc people title end'.split())
KINDS = {'banknote', 'building', 'place', 'document', 'object', 'map', 'artwork'}
BANNED = ['you should buy', 'you should invest', 'you should sell', 'our recommendation is']
def main(ep):
    E, err, warn = load(ep), [], []
    text = full_text(E); words = len(text.split())
    if not 600 <= words <= 1700: err.append(f'roteiro com {words} palavras; o intervalo é de 600 a 1.700')
    if len(E['title']) > 70: err.append('título com mais de 70 caracteres')
    # 1. fatos: toda frase com número precisa de uma afirmação com fontes
    claims = E.get('claims', [])
    for c in claims:
        if c['text'] not in text: err.append(f"afirmação não está no roteiro: {c['text']!r}")
        hosts = {urlparse(s['url']).netloc.replace('www.', '') for s in c.get('sources', [])}
        ok = len(hosts) >= 2 or (hosts and c.get('primary')) or c.get('kind') in ('illustration', 'narrative', 'derived')
        if not ok: err.append(f"faltam fontes (2 sites diferentes ou 1 primária): {c['text']!r}")
        if c.get('kind') == 'derived' and not c.get('how'): err.append(f"cálculo sem explicação: {c['text']!r}")
    for s in sentences(text.replace('\n', ' ')):
        if re.search(NUM, s, re.I) and not any(c['text'] in s or s in c['text'] for c in claims):
            err.append(f'frase com número e sem fonte: {s!r}')
    # 2. pessoas reais citadas precisam de fonte para o que se diz delas
    for p in E.get('people', []):
        if not p.get('sources'): err.append(f"pessoa sem fonte: {p['name']}")
    for b in BANNED:
        if b in text.lower(): warn.append(f'possível conselho financeiro: {b!r}')
    # 3. cenas
    prev = None; run = 0
    for s in E['scenes']:
        if s['type'] not in TYPES: err.append(f"cena desconhecida: {s['type']}")
        run = run + 1 if s['type'] == prev else 1; prev = s['type']
        if run > 3: err.append(f"mais de 3 cenas seguidas do tipo {s['type']}")
        if s['type'] == 'image' and s['id'] not in E.get('images', {}): err.append(f"imagem sem ficha: {s['id']}")
    if len({s['type'] for s in E['scenes']}) < 7: err.append('menos de 7 tipos de cena: o vídeo fica repetitivo')
    # 4. imagens baixadas pelo robô: nunca retratos
    for k, im in E.get('images', {}).items():
        if im.get('portrait'): continue
        if im.get('kind') not in KINDS: err.append(f"imagem {k}: tipo {im.get('kind')!r} não permitido no download automático")
    for m in warn: print('::warning::' + m)
    if err: fail(err)
    print(f'OK: {words} palavras, {len(E["scenes"])} cenas, {len(claims)} afirmações com fonte')
if __name__ == '__main__': main(sys.argv[1])
