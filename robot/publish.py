"""Publica pela Windsor (vídeo por link público) ou pela API do YouTube, se houver credenciais de um projeto auditado.
Modo em channel.json: off = não envia; private = envia privado, para teste; live = agenda ou publica."""
import sys, datetime as dt, urllib.request, urllib.parse
from common import *
CFG = json.loads((ROOT / 'channel.json').read_text())['publish']
CFG['mode'] = os.environ.get('PUB_MODE') or CFG['mode']
def post(url, body, head):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json', **head}), timeout=900).read())
    except urllib.error.HTTPError as e: fail([f'{e.code}: {e.read().decode()[:400]}'])
def account():                                 # descobre a conta do YouTube ligada à Windsor quando ela não foi informada
    if os.environ.get('WINDSOR_ACCOUNT'): return os.environ['WINDSOR_ACCOUNT']
    u = 'https://onboard.windsor.ai/api/common/ds-accounts?' + urllib.parse.urlencode({'datasource': 'youtube', 'api_key': os.environ['WINDSOR_API_KEY']})
    try: r = json.loads(urllib.request.urlopen(u, timeout=60).read())
    except Exception as e: fail([f'não consegui descobrir a conta na Windsor ({type(e).__name__}); informe WINDSOR_ACCOUNT'])
    ids = [a.get('account_id') or a.get('id') for a in (r if isinstance(r, list) else r.get('data', [])) if isinstance(a, dict)]
    if len(ids) != 1 or not ids[0]: fail([f'esperava 1 canal ligado à Windsor e encontrei {len(ids)}; informe WINDSOR_ACCOUNT'])
    return ids[0]
def windsor(video, title, desc, tags, when):
    p = {'video_url': video, 'title': title[:100], 'description': desc, 'tags': tags, 'made_for_kids': False, 'category_id': '27', 'privacy_status': 'private' if CFG['mode'] == 'private' or when else 'public'}
    if when and CFG['mode'] == 'live': p['publish_at'] = when
    u = 'https://connectors.windsor.ai/youtube/actions?' + urllib.parse.urlencode({'api_key': os.environ['WINDSOR_API_KEY']})
    r = post(u, {'account': account(), 'action': 'upload_video', 'params': p}, {})
    if r.get('error'): fail([f"Windsor: {r['error']}"])
    return r
def youtube(path, title, desc, tags, when, thumb=None, srt=None):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload as M
    c = Credentials(None, refresh_token=os.environ['YT_REFRESH_TOKEN'], client_id=os.environ['YT_CLIENT_ID'], client_secret=os.environ['YT_CLIENT_SECRET'], token_uri='https://oauth2.googleapis.com/token'); y = build('youtube', 'v3', credentials=c)
    st = {'privacyStatus': 'private' if when or CFG['mode'] == 'private' else 'public', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}
    if when and CFG['mode'] == 'live': st['publishAt'] = when
    r = y.videos().insert(part='snippet,status', body={'snippet': {'title': title, 'description': desc, 'tags': tags, 'categoryId': '27', 'defaultLanguage': 'en', 'defaultAudioLanguage': 'en'}, 'status': st}, media_body=M(str(path), chunksize=-1, resumable=True)).execute()
    if thumb: y.thumbnails().set(videoId=r['id'], media_body=M(str(thumb))).execute()
    if srt: y.captions().insert(part='snippet', body={'snippet': {'videoId': r['id'], 'language': 'en', 'name': 'English'}}, media_body=M(str(srt), mimetype='application/octet-stream')).execute()
    return r
def credit(m):                                 # plano gratuito da ElevenLabs: o crédito no título é obrigatório
    m['title'] = m['title'][:82] + ' | elevenlabs.io'
    m['short_title'] = m['short_title'].replace(' #shorts', '')[:74] + ' | elevenlabs.io #shorts'
    for k in ('description', 'short_description'): m[k] = m[k].replace('Narration uses an AI-generated voice.', 'Narration uses an AI-generated voice by elevenlabs.io.')
def main(ep, tag=None):
    if CFG['mode'] == 'off': return print('publicação desligada')
    log = ROOT / 'episodes' / ep / 'published.json'; out = json.loads(log.read_text()) if log.exists() else {}
    if out.get('mode') != CFG['mode']: out = {'mode': CFG['mode']}
    elif CFG['mode'] == 'private': out = {'mode': 'private'}
    if out.get('long') and out.get('short'): fail(['este episódio já foi publicado; nada foi enviado de novo'])
    E = load(ep); B = build_dir(ep); m = json.loads((B / 'metadata.json').read_text()); when = m.get('publish_at')
    if when and dt.datetime.fromisoformat(when) <= dt.datetime.now(dt.timezone.utc): when = None
    if (tag or '').endswith('-teste'): credit(m)
    yt, wi = os.environ.get('YT_REFRESH_TOKEN'), os.environ.get('WINDSOR_API_KEY')
    if not (yt or wi):
        if tag: fail(['falta o segredo WINDSOR_API_KEY'])
        return print('::warning::sem acesso ao YouTube: o vídeo ficou na página da versão')
    for kind, suf, t, d in (('long', '', m['title'], m['description']), ('short', '-vertical', m['short_title'], m['short_description'])):
        if out.get(kind): continue
        name = f"{E['slug']}{suf}.mp4"
        if yt: out[kind] = youtube(B / name, t, d, m['tags'], when, *((B / 'thumb.png', B / f"{E['slug']}-en.srt") if kind == 'long' else ()))['id']
        else: out[kind] = windsor(f"{os.environ['RELEASE_URL']}/{name}", t, d, m['tags'], when)
        log.write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(kind, 'enviado:', t)
if __name__ == '__main__': main(*sys.argv[1:3])
