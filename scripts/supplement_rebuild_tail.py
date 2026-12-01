"""Small paced supplement for source-tail movies missed by rate limits."""
from pathlib import Path
import urllib.request,urllib.error,json,time,random
R=Path(__file__).resolve().parents[1];C=R/'data/raw/rebuild_tail_supplement';C.mkdir(exist_ok=True)
rng=random.Random(20261130);offsets=[1550000+i*14000+rng.randrange(1000) for i in range(40)]
base='https://datasets-server.huggingface.co/rows?dataset=BerlinWang%2FDMSC&config=default&split=train';good=0;consecutive=0
for i,off in enumerate(offsets):
 p=C/f'{off}.json'
 if p.exists():good+=1;continue
 try:
  with urllib.request.urlopen(f'{base}&offset={off}&length=100',timeout=15) as f:d=json.load(f)
  assert len(d['rows'])==100 and not d.get('partial') and not any(r['truncated_cells'] for r in d['rows'])
  for r in d['rows']:r['row'].pop('Username',None)
  p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');good+=1;consecutive=0
 except Exception as e:
  consecutive+=1;print('Supplement request unavailable:',type(e).__name__,str(e),flush=True)
  if consecutive>=3:break
 if (i+1)%10==0:print('Supplement',good,'pages',flush=True)
 time.sleep(.75)
(C/'source_manifest.json').write_text(json.dumps({'api':base,'offsets':offsets,'successful_pages':good,'sampling':'40 seeded row windows across late tail, paced requests; stop after 3 consecutive failures. Source is same public DMSC mirror; do not claim independent random sampling.'},indent=2),encoding='utf8')
print('Supplement complete',good,'pages',flush=True)
