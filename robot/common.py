import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def ep_dir(ep): return ROOT / 'episodes' / ep
def load(ep): return json.loads((ep_dir(ep) / 'episode.json').read_text(encoding='utf-8'))
def build_dir(ep):
    d = ROOT / 'build' / ep; d.mkdir(parents=True, exist_ok=True); return d
def paragraphs(E): return [p for p in E['script'] if isinstance(p, str)]
def full_text(E): return '\n'.join(paragraphs(E))
def sentences(text): return [s.strip() for s in re.split(r'(?<=[.!?:])\s+', text) if s.strip()]
def fail(msgs):
    for m in msgs: print('::error::' + m)
    sys.exit(1)
