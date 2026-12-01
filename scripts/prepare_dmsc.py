"""Prepare a deterministic, movie-disjoint DMSC subset. No synthetic labels."""
import csv,zipfile,io,html,unicodedata,re,json,hashlib,random,heapq
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1];RAW=ROOT/'data/raw';OUT=ROOT/'data/processed';REPORT=ROOT/'data/reports'
SEED=20261103;TARGET=30000;CAP=2400
rng=random.Random(SEED)
def normalize(t):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',html.unescape(re.sub(r'<[^>]+>','',t or '')))).strip()
def key(t):return re.sub(r'\s+','',t).casefold()
def digest(t):return hashlib.sha256(t.encode('utf8')).hexdigest()
counts=Counter();rawstars=Counter();seen={};conflicts=set();pools=defaultdict(list);seenwork=Counter();names={}
manifest=json.loads((RAW/'source_manifest.json').read_text(encoding='utf8'))
with (RAW/manifest['raw_subset_filename']).open(encoding='utf-8-sig',newline='') as f:
 if True:
  reader=csv.DictReader(f);columns=reader.fieldnames;print('Columns:',columns,flush=True)
  required={'Movie_Name_CN','Star','Comment'}
  if not required.issubset(columns):raise ValueError('Unexpected source schema')
  for rownum,row in enumerate(reader,1):
   counts['raw_rows']+=1
   try:
    rating=int(row['Star'])
    if rating not in range(1,6):raise ValueError()
   except (ValueError,TypeError):counts['invalid_star']+=1;continue
   rawstars[rating]+=1
   text=normalize(row['Comment']);name=(row.get('Movie_Name_CN') or row.get('Movie_Name_EN') or '').strip()
   if not name:counts['missing_movie']+=1;continue
   if len(text)<4 or not re.search(r'[\u4e00-\u9fff]',text):counts['too_short_or_no_chinese']+=1;continue
   h=digest(key(text))
   if h in seen:
    counts['normalized_duplicate_rows']+=1
    if seen[h]!=rating:conflicts.add(h)
    continue
   seen[h]=rating;wid='dmsc_'+digest(name)[:12];names[wid]=name;seenwork[wid]+=1
   record={'comment_id':'dmsc_'+str(row.get('ID') or rownum),'work_id':wid,'work_name':name,'text':text,'user_rating':rating,'sentiment':('negative' if rating<=2 else 'neutral' if rating==3 else 'positive'),'comment_time':row.get('Date',''),'source':'DMSC_Kaggle_utmhikari','source_row':int(row.get('source_row_index',rownum-1))+1,'text_sha256':h}
   pool=pools[wid]
   if len(pool)<CAP:pool.append(record)
   else:
    pos=rng.randrange(seenwork[wid])
    if pos<CAP:pool[pos]=record
   if rownum%500000==0:print('Scanned',rownum,flush=True)
counts['unique_normalized_eligible_texts']=len(seen);counts['conflicting_text_groups']=len(conflicts)
# Remove every sampled text known to carry conflicting star labels in the downloaded source subset.
for wid in pools:pools[wid]=[r for r in pools[wid] if r['text_sha256'] not in conflicts]
del seen
works=sorted(w for w,v in pools.items() if v)
base,extra=divmod(TARGET,len(works));sample=[]
for i,w in enumerate(works):
 n=min(base+(i<extra),len(pools[w]));sample.extend(rng.sample(pools[w],n))
# Near-duplicate candidate blocking on sampled subset. Equal 3-gram Jaccard >= .90 is duplicate.
# Three equal-sized sets of lexical-minimum 3-gram hashes give deterministic candidate buckets.
# This is heuristic detection, not proof that all semantic paraphrases are removed.
buckets=defaultdict(list);shingles=[];kept=[];near_removed=0;candidate_cap_hits=0
for r in sorted(sample,key=lambda r:r['text_sha256']):
 text=key(r['text']);sh=set(text[i:i+3] for i in range(max(1,len(text)-2)))
 if not sh:sh={text}
 hashes=sorted(int.from_bytes(hashlib.blake2b(x.encode('utf8'),digest_size=8).digest(),'big') for x in sh)
 sig=[(i,tuple(hashes[i:i+2])) for i in (0,2,4) if len(hashes[i:i+2])==2]
 candidates=set()
 for k in sig:candidates.update(buckets[k])
 if len(candidates)>2000:candidate_cap_hits+=1
 dup=False
 for j in sorted(candidates)[:2000]:
  other=shingles[j]
  if min(len(sh),len(other))/max(len(sh),len(other))<.90:continue
  if len(sh&other)/len(sh|other)>=.90:dup=True;break
 if dup:near_removed+=1;continue
 j=len(kept);kept.append(r);shingles.append(sh)
 for k in sig:buckets[k].append(j)
# All comments for each movie are assigned to exactly one split, independently of star labels.
works=sorted({r['work_id'] for r in kept});random.Random(SEED).shuffle(works)
n=len(works);nval=max(1,round(n*.15));ntest=max(1,round(n*.15));ntrain=n-nval-ntest
assign={w:('train' if i<ntrain else 'validation' if i<ntrain+nval else 'test') for i,w in enumerate(works)}
for r in kept:r['split']=assign[r['work_id']]
fields=['comment_id','work_id','work_name','text','user_rating','sentiment','comment_time','source','source_row','text_sha256','split']
def write(path,rows,cols):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=cols);wr.writeheader();wr.writerows({k:r[k] for k in cols} for r in rows)
kept.sort(key=lambda r:(r['split'],r['work_id'],r['source_row']))
write(OUT/'reviews_clean.csv',kept,fields)
for split in ['train','validation','test']:write(OUT/(split+'.csv'),[r for r in kept if r['split']==split],fields)
write(OUT/'movie_split_manifest.csv',[{'work_id':w,'work_name':names[w],'split':assign[w],'rows':sum(r['work_id']==w for r in kept)} for w in sorted(works)],['work_id','work_name','split','rows'])
# Balanced star sampling for manual inspection only, not an independent test benchmark.
review=[]
for k in range(1,6):
 rows=[r for r in kept if r['user_rating']==k];review+=rng.sample(rows,min(100,len(rows)))
for r in review:r.update({'manual_sentiment':'','text_star_agree':'','reviewer_notes':''})
write(OUT/'manual_review_500.csv',review,fields+['manual_sentiment','text_star_agree','reviewer_notes'])
stat={s:{'rows':sum(r['split']==s for r in kept),'movies':sum(v==s for v in assign.values()),'stars':dict(sorted(Counter(r['user_rating'] for r in kept if r['split']==s).items())),'sentiments':dict(Counter(r['sentiment'] for r in kept if r['split']==s))} for s in ['train','validation','test']}
for a in ['train','validation','test']:
 for b in ['train','validation','test']:
  if a==b:continue
  assert not ({r['work_id'] for r in kept if r['split']==a}&{r['work_id'] for r in kept if r['split']==b})
  assert not ({r['text_sha256'] for r in kept if r['split']==a}&{r['text_sha256'] for r in kept if r['split']==b})
assert all(set(stat[s]['stars'])==set(range(1,6)) for s in stat)
report={'seed':SEED,'source_columns':columns,'filter_counts':dict(counts),'raw_star_counts':dict(rawstars),'sampling':'From complete-movie records recovered from an already downloaded original ZIP prefix; partial last movie excluded. Uniform reservoir per movie, followed by approximately equal per-movie quotas. Natural within-movie star distribution is retained; sample does not represent platform-wide movie distribution.','target_rows_before_near_dedup':TARGET,'sampled_before_near_dedup':len(sample),'near_duplicate_rows_removed':near_removed,'near_duplicate_method':'Subset-level character trigram Jaccard >=0.90; deterministic min-hash-prefix candidate buckets; heuristic, not exhaustive','candidate_cap_hits':candidate_cap_hits,'final_rows':len(kept),'movies':len(works),'split_stats':stat,'checks':{'movie_disjoint':True,'normalized_text_hash_disjoint':True,'all_five_stars_present_each_split':True},'manual_review_rows':len(review),'manual_review_status':'unreviewed, overlaps model data; not an independent benchmark','files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.csv'))}}
(REPORT/'data_quality_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

