"""Bounded download of public model assets; freeze exact revisions and hashes."""
from pathlib import Path
import urllib.request,json,hashlib,time,concurrent.futures
R=Path(__file__).resolve().parents[1];O=R/'models/pretrained_chinese_tiny';O.mkdir(exist_ok=True)
REPO='uer/roberta-tiny-wwm-chinese-cluecorpussmall'
def read_json(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MovieReviewResearch/2.0'}),timeout=40) as f:return json.load(f)
info=read_json('https://huggingface.co/api/models/'+REPO);revision=info['sha']
files=['config.json','vocab.txt','pytorch_model.bin','README.md']
entries=[]
for name in files:
 p=O/name;url=f'https://huggingface.co/{REPO}/resolve/{revision}/{name}'
 if not p.exists():
  start=time.monotonic()
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MovieReviewResearch/2.0'}),timeout=50) as inp,p.with_suffix(p.suffix+'.part').open('wb') as out:
   total=0
   while block:=inp.read(1024*1024):
    out.write(block);total+=len(block)
    if total>200*1024*1024:raise ValueError('Model asset exceeds bound')
  p.with_suffix(p.suffix+'.part').replace(p)
 entries.append({'name':name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'url':url})
 print('Model asset',name,p.stat().st_size,flush=True)
manifest={'repository':REPO,'revision':revision,'source_page':'https://huggingface.co/'+REPO,'license_as_declared':info.get('cardData',{}).get('license'),'files':entries}
(O/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
# Probe source rows across the not-yet-downloaded tail, with a small fixed bound.
cache=R/'data/raw/rebuild_tail_probes';cache.mkdir(exist_ok=True)
offsets=list(range(1000000,2100001,100000))
base='https://datasets-server.huggingface.co/rows?dataset=BerlinWang%2FDMSC&config=default&split=train'
def fetch(off):
 p=cache/f'{off}.json'
 if p.exists():return off,json.loads(p.read_text(encoding='utf8'))
 d=read_json(f'{base}&offset={off}&length=100')
 for x in d.get('rows',[]):x['row'].pop('Username',None)
 p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');return off,d
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for future in concurrent.futures.as_completed([pool.submit(fetch,i) for i in offsets]):
  try:
   off,d=future.result();print('Tail source',off,sorted({x['row']['Movie_Name_CN'] for x in d['rows']}),flush=True)
  except Exception as exc:print('Tail source unavailable:',str(exc),flush=True)
