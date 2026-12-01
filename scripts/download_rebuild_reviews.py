"""Stratified row-window sample over the previously uncovered source tail."""
from pathlib import Path
import urllib.request,json,random,time,concurrent.futures,hashlib
R=Path(__file__).resolve().parents[1];C=R/'data/raw/rebuild_tail_pages';C.mkdir(exist_ok=True)
start,end,n=970132,2125056,180;rng=random.Random(20261130)
edges=[start+(end-start)*i//n for i in range(n+1)]
offsets=[rng.randint(edges[i],edges[i+1]-100) for i in range(n)]
base='https://datasets-server.huggingface.co/rows?dataset=BerlinWang%2FDMSC&config=default&split=train'
def fetch(off):
 p=C/f'{off}.json'
 if p.exists():return p
 for attempt in range(3):
  try:
   req=urllib.request.Request(f'{base}&offset={off}&length=100',headers={'User-Agent':'MovieReviewResearch/2.0'})
   with urllib.request.urlopen(req,timeout=35) as f:d=json.load(f)
   if d.get('partial') or len(d.get('rows',[]))!=100 or any(x.get('truncated_cells') for x in d['rows']):raise ValueError('Incomplete source page')
   for x in d['rows']:x['row'].pop('Username',None)
   p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');return p
  except Exception:
   if attempt==2:raise
   time.sleep(1+attempt)
files=[];failed=[];started=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 futures={pool.submit(fetch,off):off for off in offsets}
 for i,f in enumerate(concurrent.futures.as_completed(futures),1):
  try:files.append(f.result())
  except Exception as exc:failed.append({'offset':futures[f],'error':str(exc)})
  if i%20==0:print('Tail sample',i,'/',n,'pages; elapsed',round(time.monotonic()-started),'s',flush=True)
manifest={'original_source':'https://www.kaggle.com/datasets/utmhikari/doubanmovieshortcomments','mirror':'https://huggingface.co/datasets/BerlinWang/DMSC','api':base,'seed':20261130,'offsets':offsets,'sampling':'180 fixed equal row-index strata in uncovered tail, one seeded 100-row window per stratum; clustered, not independent random row sampling. No old train/val/test files overwritten.','rows':len(files)*100,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},'failed':failed,'license_note':'Original Kaggle publisher lists CC0; mirror historically lists apache-2.0. Both are publisher declarations, not an independent rights audit.'}
(C/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8');print('Complete',manifest['rows'],'rows, failures',len(failed),flush=True)
