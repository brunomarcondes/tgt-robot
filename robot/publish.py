"""Publica pela Windsor (vídeo por link público) ou pela API do YouTube, se houver credenciais de um projeto auditado.
Modo em channel.json: off = não envia; private = envia privado, para teste; live = agenda ou publica."""
import sys, datetime as dt, urllib.request, urllib.parse
from common import *
CFG = json.loads((ROOT / 'channel.json').read_text())['publish']
def post(url, body, head):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json', **head}), timeout=900).read())
    except urllib.error.HTTPError as e: fail([f'{e.code}: {e.read().decode()[:400]}'])
def windsor(video, title, desc, tags, when):
    p = {'video_url': video, 'title': title[:100], 'description': desc, 'tags': tags, 'made_for_kids': False, 'category_id': '27', 'privacy_status': 'private' if CFG['mode'] == 'private' or when else 'public'}
    if when and CFG['mode'] == 'live': p['publish_at'] = when
    u = 'https://connectors.windsor.ai/youtube/actions?' + urllib.parse.urlencode({'api_key': os.environ['WINDSOR_API_KEY']})
    r = post(u, {'account': os.environ['WINDSOR_ACCOUNT'], 'action': 'upload_video', 'params': p}, {})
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
def main(ep):
    if CFG['mode'] == 'off': return print('publicação desligada')
    log = ROOT / 'episodes' / ep / 'published.json'
    if log.exists() and CFG['mode'] == 'live' and json.loads(log.read_text()).get('mode') == 'live': fail(['este episódio já foi publicado; nada foi enviado de novo'])
    E = load(ep); B = build_dir(ep); m = json.loads((B / 'metadata.json').read_text()); when = m.get('publish_at')
    if when and dt.datetime.fromisoformat(when) <= dt.datetime.now(dt.timezone.utc): when = None
    out = {'mode': CFG['mode']}
    if os.environ.get('YT_REFRESH_TOKEN'):
        out['long'] = youtube(B / f"{E['slug']}.mp4", m['title'], m['description'], m['tags'], when, B / 'thumb.png', B / f"{E['slug']}-en.srt")['id']
        out['short'] = youtube(B / f"{E['slug']}-vertical.mp4", m['short_title'], m['short_description'], m['tags'], when)['id']
    elif os.environ.get('WINDSOR_API_KEY'):
        base = os.environ['RELEASE_URL']
        out['long'] = windsor(f"{base}/{E['slug']}.mp4", m['title'], m['description'], m['tags'], when)
        out['short'] = windsor(f"{base}/{E['slug']}-vertical.mp4", m['short_title'], m['short_description'], m['tags'], when)
    else: return print('::warning::sem credenciais de publicação; o vídeo ficou só na página de releases')
    log.write_text(json.dumps(out, indent=1)); print(out)
if __name__ == '__main__': main(sys.argv[1])
