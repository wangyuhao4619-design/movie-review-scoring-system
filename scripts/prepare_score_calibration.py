"""Hold out extra source comments for post-training score calibration."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,random,struct,zlib,io,hashlib,re
from collections import defaultdict,Counter
from src.core import normalize
def key(t):return hashlib.sha256(''.join(t.split()).casefold().encode()).hexdigest()
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
train=rows(R/'data/rebuild/train.csv');oldtrain=rows(R/'data/processed/train.csv');names={r['work_name'] for r in oldtrain}
# Use held-out text hashes only for duplicate exclusion, never test labels.
blocked={key(normalize(r['text'])) for s in ['train','validation','new_test','test_reused'] for r in rows(R/f'data/rebuild/{s}.csv')}
blocked.update(key(normalize(r['text'])) for r in oldtrain)
pools=defaultdict(list);count=Counter();seen={};conflicts=set();rng=random.Random(20261130)
with (R/'data/raw/dmsc_kaggle.zip.part').open('rb') as f:
 header=f.read(30);sig,ver,flags,method,tm,dt,crc,cs,us,nl,el=struct.unpack('<IHHHHHIIIHH',header);assert sig==0x04034b50 and method==8;f.read(nl+el);dec=zlib.decompressobj(-15);out=io.BytesIO()
 while block:=f.read(1024*1024):out.write(dec.decompress(block))
out.seek(0)
for i,r in enumerate(csv.DictReader(io.TextIOWrapper(out,encoding='utf-8-sig',errors='ignore',newline=''))):
 name=r.get('Movie_Name_CN')
 if name not in names or None in r:continue
 text=normalize(r.get('Comment',''));h=key(text)
 try:y=int(r['Star'])
 except (ValueError,TypeError):continue
 if h in blocked or len(text)<4 or len(text)>5000 or not re.search(r'[\u4e00-\u9fff]',text) or y not in range(1,6):continue
 if h in seen:
  if seen[h]!=y:conflicts.add(h)
  continue
 seen[h]=y;count[name]+=1;item={'comment_id':'dmsc_'+str(r.get('ID',i)),'work_id':'dmsc_'+hashlib.sha256(name.encode()).hexdigest()[:12],'work_name':name,'text':text,'user_rating':y,'text_sha256':h}
 if len(pools[name])<250:pools[name].append(item)
 else:
  j=rng.randrange(count[name])
  if j<250:pools[name][j]=item
result=[r for pool in pools.values() for r in pool if r['text_sha256'] not in conflicts]
p=R/'data/rebuild/calibration.csv'
with p.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
manifest={'rows':len(result),'movies':dict(Counter(r['work_name'] for r in result)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'purpose':'Extra comments from original 10 training movies, not used to fine-tune semantic encoder. Train/validation/test text hashes excluded for exact dedup; no held-out test labels used.','sampling':'Seeded reservoir at most250 per original training movie from complete recovered source records. Conflicting exact labels removed.'}
(R/'data/rebuild/calibration_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8');print('Calibration rows',len(result),flush=True)
