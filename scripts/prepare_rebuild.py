"""Expanded movie-disjoint data, preserving the original validation/test files."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,hashlib,random,struct,zlib,io,re
from collections import defaultdict,Counter
from src.core import normalize
O=R/'data/rebuild';O.mkdir(exist_ok=True);rng=random.Random(20261130)
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def key(t):return hashlib.sha256(''.join(t.split()).casefold().encode()).hexdigest()
old={s:read(R/f'data/processed/{s}.csv') for s in ['train','validation','test']}
oldnames={r['work_name'] for rows in old.values() for r in rows};trainnames={r['work_name'] for r in old['train']}
tail=[]
for p in sorted(p for folder in ['rebuild_tail_pages','rebuild_tail_probes','rebuild_tail_supplement'] for p in (R/'data/raw'/folder).glob('*.json')):
 if p.name=='source_manifest.json':continue
 for x in json.loads(p.read_text(encoding='utf8'))['rows']:
  r=x['row'];tail.append((r,x['row_idx']))
newnames=sorted({r['Movie_Name_CN'] for r,_ in tail}-oldnames,key=lambda n:hashlib.sha256(('20261130:'+n).encode()).hexdigest())
assert len(newnames)>=8
newassign={n:('new_test' if i<3 else 'new_validation' if i<6 else 'train') for i,n in enumerate(newnames)}
blocked={key(normalize(r['text'])) for s in ['validation','test'] for r in old[s]}
for r,_ in tail:
 if newassign.get(r['Movie_Name_CN'])!='train':blocked.add(key(normalize(r['Comment'])))
seen={};conflicts=set();pools=defaultdict(list);counts=Counter();filters=Counter()
def process(raw,idx,source,cap):
 name=raw['Movie_Name_CN'];text=normalize(raw.get('Comment',''))
 try:y=int(raw['Star'])
 except (ValueError,TypeError):filters['invalid_star']+=1;return
 if y not in range(1,6) or len(text)<4 or len(text)>5000 or not re.search(r'[\u4e00-\u9fff]',text):filters['invalid_text_or_star']+=1;return
 h=key(text)
 if h in blocked:filters['heldout_exact_text_removed']+=1;return
 if h in seen:
  if seen[h]!=y:conflicts.add(h)
  filters['duplicates']+=1;return
 seen[h]=y;counts[name]+=1
 rec={'comment_id':'dmsc_'+str(raw.get('ID',idx)),'work_id':'dmsc_'+hashlib.sha256(name.encode()).hexdigest()[:12],'work_name':name,'text':text,'user_rating':y,'sentiment':'negative' if y<=2 else 'neutral' if y==3 else 'positive','comment_time':raw.get('Date',''),'source':source,'source_row':idx+1,'text_sha256':h,'split':'train'}
 pool=pools[name]
 if len(pool)<cap:pool.append(rec)
 else:
  j=rng.randrange(counts[name])
  if j<cap:pool[j]=rec
prefix=R/'data/raw/dmsc_kaggle.zip.part'
with prefix.open('rb') as f:
 hdr=f.read(30);sig,ver,flags,method,tm,dt,crc,cs,us,nl,el=struct.unpack('<IHHHHHIIIHH',hdr);assert sig==0x04034b50 and method==8;f.read(nl+el)
 dec=zlib.decompressobj(-15);out=io.BytesIO()
 while block:=f.read(1024*1024):out.write(dec.decompress(block))
out.seek(0)
for idx,raw in enumerate(csv.DictReader(io.TextIOWrapper(out,encoding='utf-8-sig',errors='ignore',newline=''))):
 if raw.get('Movie_Name_CN') in trainnames and None not in raw:process(raw,idx,'DMSC_Kaggle_original_prefix',4000)
for raw,idx in tail:
 if newassign.get(raw['Movie_Name_CN'])=='train':process(raw,idx,'DMSC_HF_tail_row_windows',4000)
train=[r for pool in pools.values() for r in pool if r['text_sha256'] not in conflicts]
# Build held-out new data separately, removing duplicate/conflicting texts and
# overlap with old validation/test. Never promote their labels into training.
held={s:[] for s in ['new_validation','new_test']};hseen={};bad=set()
oldblocked={key(normalize(r['text'])) for s in ['validation','test'] for r in old[s]}
for raw,idx in tail:
 name=raw['Movie_Name_CN'];split=newassign.get(name)
 if split not in held:continue
 text=normalize(raw.get('Comment',''));h=key(text)
 try:y=int(raw['Star'])
 except (ValueError,TypeError):continue
 if y not in range(1,6) or len(text)<4 or len(text)>5000 or not re.search(r'[\u4e00-\u9fff]',text) or h in oldblocked:continue
 if h in hseen:
  if hseen[h]!=y:bad.add(h)
  continue
 hseen[h]=y
 held[split].append({'comment_id':'dmsc_'+str(raw.get('ID',idx)),'work_id':'dmsc_'+hashlib.sha256(name.encode()).hexdigest()[:12],'work_name':name,'text':text,'user_rating':y,'sentiment':'negative' if y<=2 else 'neutral' if y==3 else 'positive','comment_time':raw.get('Date',''),'source':'DMSC_HF_tail_row_windows','source_row':idx+1,'text_sha256':h,'split':split})
for split in held:held[split]=[r for r in held[split] if r['text_sha256'] not in bad]
sets={'train':train,'validation':old['validation']+held['new_validation'],'new_test':held['new_test'],'test_reused':old['test']}
for a,rows in sets.items():
 for b,other in sets.items():
  if a!=b:
   assert not ({r['work_id'] for r in rows}&{r['work_id'] for r in other})
   assert not ({key(normalize(r['text'])) for r in rows}&{key(normalize(r['text'])) for r in other})
fields=list(old['train'][0])
for split,rows in sets.items():
 rows.sort(key=lambda r:r['comment_id'])
 with (O/f'{split}.csv').open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(rows)
manifest={'seed':20261130,'new_movie_assignment':newassign,'assignment_rule':'Sort previously uncovered movie names by SHA256(seed:name), first 3 new test, next 3 new validation, remaining train. No star-based movie assignment.','splits':{s:{'rows':len(rows),'movies':dict(Counter(r['work_name'] for r in rows)),'sha256':hashlib.sha256((O/f'{s}.csv').read_bytes()).hexdigest()} for s,rows in sets.items()},'filters':dict(filters),'conflicting_training_text_groups':len(conflicts),'checks':{'movie_disjoint':True,'normalized_exact_text_disjoint':True},'limitations':['Near paraphrase detection is not exhaustive.','Original archive prefix cannot be CRC-verified; reused prior verified row-shape recovery.','New tail data uses clustered row-window samples.','Star labels remain unreviewed.','Old test is reused comparison; new test must not be loaded by training scripts.']}
(O/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'splits':{s:{'rows':len(v),'movies':len({r['work_id'] for r in v})} for s,v in sets.items()},'new_movie_assignment':newassign},ensure_ascii=True),flush=True)
