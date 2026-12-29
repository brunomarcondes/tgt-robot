"""Baixa do Wikimedia Commons imagens de coisas e lugares (nunca retratos), confere a licença e grava o crédito."""
import re, sys, urllib.request, urllib.parse, io
from common import *
UA = {'User-Agent': 'GeopoliticalTradeBot/1.0 (https://www.youtube.com/@geopoliticaltrade)'}
OK = re.compile(r'^(CC0|Public domain|PD|CC BY(-SA)? [\d.]+.*)$', re.I)
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
def main(ep):
    from PIL import Image
    E = load(ep); out = build_dir(ep) / 'images'; out.mkdir(exist_ok=True); credits = {}
    for k, im in E.get('images', {}).items():
        lib = ROOT / 'images' / 'library' / f"{im.get('file', k)}.jpg"
        if lib.exists():                       # biblioteca do canal (inclui retratos que você colocou)
            Image.open(lib).convert('RGB').save(out / f'{k}.jpg', quality=92); credits[k] = im['credit']; continue
        if im.get('portrait'): print(f'{k}: retrato ausente, entra o cartão com o nome'); continue
        try:
            q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': 'File:' + im['commons'], 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|mime', 'iiurlwidth': 1920})
            info = next(iter(json.loads(get('https://commons.wikimedia.org/w/api.php?' + q))['query']['pages'].values()))['imageinfo'][0]
            meta = info['extmetadata']; lic = meta['LicenseShortName']['value']
            if not OK.match(lic) or 'NC' in lic or 'ND' in lic: raise ValueError('licença não permitida: ' + lic)
            author = re.sub('<[^>]+>', '', meta.get('Artist', {}).get('value', 'Unknown')).strip()[:80]
            Image.open(io.BytesIO(get(info.get('thumburl') or info['url']))).convert('RGB').save(out / f'{k}.jpg', quality=92)
            credits[k] = f'Photo: {author}, {lic}, via Wikimedia Commons'
        except Exception as e: print(f'::warning::imagem {k} não entrou ({e}); a cena vira texto')
    (build_dir(ep) / 'credits.json').write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding='utf-8')
if __name__ == '__main__': main(sys.argv[1])
