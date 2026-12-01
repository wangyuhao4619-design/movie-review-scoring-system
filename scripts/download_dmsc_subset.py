"""Download seeded non-overlapping row windows over the full DMSC dataset."""
import urllib.request,urllib.parse,json,concurrent.futures,time,random,csv,hashlib
from pathlib import Path
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[1];raw=R/'data/raw';total=2125056;seed=20261103;windows=400;length=100
rng=random.Random(seed);edges=[i*total//windows for i in range(windows+1)];offsets=[rng.randint(edges[i],edges[i+1]-length) for i in range(windows)]
base='https://datasets-server.huggingface.co/rows?dataset=BerlinWang%2FDMSC&config=default&split=train'
cache=raw/'dmsc_pages';cache.mkdir(exist_ok=True)
def fetch(off):
 p=cache/f'{off}.json'
 if p.exists():return json.loads(p.read_text(encoding='utf8'))
 for attempt in range(4):
  try:
   with urllib.request.urlopen(f'{base}&offset={off}&length={length}',timeout=45) as r:d=json.load(r)
   assert not d.get('partial');assert len(d['rows'])==length
   if any(x.get('truncated_cells') for x in d['rows']):raise RuntimeError('Truncated text cells')
   # Do not retain uploader-provided usernames in local subset.
   for x in d['rows']:x['row'].pop('Username',None)
   p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');return d
  except Exception:
   if attempt==3:raise
   time.sleep(1+attempt)
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
 for i,d in enumerate(pool.map(fetch,offsets),1):
  for item in d['rows']:r=item['row'];r['source_row_index']=item['row_idx'];rows.append(r)
  if i%40==0:print(f'Fetched {i}/{windows} pages, {len(rows)} rows',flush=True)
rows.sort(key=lambda r:r['source_row_index']);p=raw/'dmsc_source_subset.csv';cols=list(rows[0])
with p.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
manifest={'dataset':'DMSC','original_source_page':'https://www.kaggle.com/datasets/utmhikari/doubanmovieshortcomments','original_license_as_listed':'CC0: Public Domain','mirror':'https://huggingface.co/datasets/BerlinWang/DMSC','mirror_revision_observed':'8ec5cab010e5371fe1f8f5ff731286e15323fa75','mirror_license_as_listed':'apache-2.0','api':base,'api_revision_note':'Rows API uses its current indexed dataset; observed repository revision is recorded, but API is not asserted revision-pinned. Cached pages and file hashes freeze the actual downloaded sample.','source_total_rows_reported':total,'sample_rows_downloaded':len(rows),'sampling':f'{windows} equal row-index strata, one seeded random non-overlapping {length}-row window per stratum; clustered sampling, not independent row sampling','seed':seed,'offsets':offsets,'raw_subset_filename':p.name,'raw_subset_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'downloaded_at_utc':datetime.now(timezone.utc).isoformat(),'privacy':'Username removed; no new individual identifiers collected','license_note':'Original and mirror publisher declarations differ; retain both and source attribution.'}
(raw/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8');print('COMPLETE',len(rows),'rows',flush=True)
