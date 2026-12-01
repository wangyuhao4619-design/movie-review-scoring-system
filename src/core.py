"""Shared inference, aggregation and transactional batch persistence."""
import csv,hashlib,io,json,sqlite3,uuid
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import joblib
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parents[1]
SENTIMENTS=['负面','中性','正面']
def normalize(text):
 import html,re,unicodedata
 return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',html.unescape(re.sub(r'<[^>]+>','',str(text))))).strip()
def score(probabilities):
 p=np.asarray(probabilities,dtype=float)
 if p.shape!=(5,) or not np.isfinite(p).all() or (p<0).any() or not np.isclose(p.sum(),1,atol=1e-6):raise ValueError('无效的五星概率')
 stars=float(p@np.arange(1,6));sp=[float(p[0]+p[1]),float(p[2]),float(p[3]+p[4])]
 # Deterministic ties prefer neutral, then negative, then positive.
 idx=max([1,0,2],key=lambda i:sp[i])
 return {'expected_rating':stars,'text_index':25*(stars-1),'sentiment':SENTIMENTS[idx],'p_negative':sp[0],'p_neutral':sp[1],'p_positive':sp[2],**{f'p{k+1}':float(v) for k,v in enumerate(p)}}
class Analyzer:
 def __init__(self,path=None):
  self.path=Path(path or ROOT/'models/current.joblib')
  if not self.path.exists():raise ValueError('尚无模型，请先运行训练脚本。')
  # Only load artifacts produced by this project, never user-uploaded pickle files.
  try:bundle=joblib.load(self.path)
  except AttributeError as exc:
   # A running Streamlit process can retain this module from an older model.
   # Retry only this known local-module mismatch; other load errors propagate.
   if "Can't get attribute" not in str(exc) or 'src.features' not in str(exc):raise
   import importlib
   from src import features
   importlib.invalidate_caches();importlib.reload(features)
   bundle=joblib.load(self.path)
  self.model=bundle['pipeline'];self.version=bundle['version'];self.data_version=bundle['data_version'];self.aggregation_calibration=bundle.get('aggregation_calibration')
 def predict(self,texts):
  normalized=[normalize(x) for x in texts]
  if any(not x for x in normalized):raise ValueError('评论不能为空')
  if any(len(x)>5000 for x in normalized):raise ValueError('评论超过5000字符，请缩短后重试；系统不会静默截断。')
  probs=self.model.predict_proba(normalized);classes=list(self.model.classes_)
  if set(classes)!=set(range(1,6)):raise ValueError('模型类别必须为1至5星')
  probs=probs[:,[classes.index(i) for i in range(1,6)]]
  return [{'text':t,**score(p),'model_version':self.version,'data_version':self.data_version} for t,p in zip(normalized,probs)]
def read_upload(content):
 if len(content)>10*1024*1024:raise ValueError('文件超过10MB，请拆分上传')
 try:raw=content.decode('utf-8-sig')
 except UnicodeDecodeError:raise ValueError('请使用UTF-8编码CSV')
 reader=csv.DictReader(io.StringIO(raw))
 if not reader.fieldnames or not {'work_id','text'}.issubset(reader.fieldnames):raise ValueError('CSV必须含work_id和text列')
 rows=[];seen=set();filtered={'empty':0,'duplicate':0,'too_long':0};total=0
 for row in reader:
  total+=1
  if total>10000:raise ValueError('文件超过10000行，请拆分上传')
  if None in row or row.get('text') is None:raise ValueError(f'第{total}行列数不匹配')
  t=normalize(row['text']);w=(row.get('work_id') or '').strip()
  if not t or not w:filtered['empty']+=1;continue
  if len(t)>5000:filtered['too_long']+=1;continue
  key=hashlib.sha256(''.join(t.split()).casefold().encode()).hexdigest()
  if key in seen:filtered['duplicate']+=1;continue
  seen.add(key);rows.append({'work_id':w,'work_name':row.get('work_name') or w,'text':t,'source':row.get('source') or '用户导入','comment_time':row.get('comment_time') or ''})
 if not rows:raise ValueError('清洗后没有有效评论')
 return rows,{'total':total,'valid':len(rows),'filtered':filtered}
def aggregate(rows,calibration=None):
 groups={}
 for r in rows:groups.setdefault(r['work_id'],[]).append(r)
 result=[]
 for wid,rs in groups.items():
  n=len(rs);dates=[r.get('comment_time','') for r in rs if r.get('comment_time')]
  result.append({'work_id':wid,'work_name':rs[0]['work_name'],'n':n,'text_index':sum(r['text_index'] for r in rs)/n,'expected_rating':sum(r['expected_rating'] for r in rs)/n,'negative':sum(r['sentiment']=='负面' for r in rs),'neutral':sum(r['sentiment']=='中性' for r in rs),'positive':sum(r['sentiment']=='正面' for r in rs),'sample_sufficient':n>=30,'source':','.join(sorted({r.get('source','') for r in rs})),'time_start':min(dates) if dates else '未知','time_end':max(dates) if dates else '未知'})
  if calibration is not None:
   estimation=calibration.estimate([[r[f'p{k}'] for k in range(1,6)] for r in rs])
   if estimation['applied']:
    summary=result[-1];summary['raw_expected_rating']=summary['expected_rating'];summary['raw_text_index']=summary['text_index'];summary['expected_rating']=estimation['expected_rating'];summary['text_index']=25*(estimation['expected_rating']-1);summary['movie_calibration']=estimation['method'];summary['estimated_star_distribution']=estimation['estimated_star_distribution'];summary['calibration_residual']=estimation['prediction_distribution_residual']
 return result
class Store:
 def __init__(self,path=None):
  self.path=Path(path or ROOT/'data/app.sqlite3');self.path.parent.mkdir(parents=True,exist_ok=True)
  with self.connect() as c:c.execute('CREATE TABLE IF NOT EXISTS batches (id TEXT PRIMARY KEY, identity TEXT UNIQUE, created TEXT, model_version TEXT, source_note TEXT, stats TEXT, rows_json TEXT, summaries_json TEXT)')
 @contextmanager
 def connect(self):
  c=sqlite3.connect(self.path,timeout=30)
  try:
   with c:yield c
  finally:c.close()
 def save(self,identity,model,source_note,stats,rows,summaries):
  bid=uuid.uuid4().hex[:12]
  with self.connect() as c:
   prior=c.execute('SELECT id FROM batches WHERE identity=?',(identity,)).fetchone()
   if prior:return prior[0],False
   c.execute('INSERT INTO batches VALUES (?,?,?,?,?,?,?,?)',(bid,identity,datetime.now(timezone.utc).isoformat(),model,source_note,json.dumps(stats,ensure_ascii=False),json.dumps(rows,ensure_ascii=False),json.dumps(summaries,ensure_ascii=False)))
  return bid,True
 def list(self):
  with self.connect() as c:return c.execute('SELECT id,created,model_version,source_note FROM batches ORDER BY created DESC').fetchall()
 def get(self,bid):
  with self.connect() as c:r=c.execute('SELECT stats,rows_json,summaries_json,model_version FROM batches WHERE id=?',(bid,)).fetchone()
  if not r:raise ValueError('批次不存在')
  return {'stats':json.loads(r[0]),'rows':json.loads(r[1]),'summaries':json.loads(r[2]),'model_version':r[3]}
def analyze_batch(analyzer,store,content,note='',progress=None):
 rows,stats=read_upload(content);result=[]
 for start in range(0,len(rows),128):
  # Any inference failure aborts before the single save transaction.
  part=rows[start:start+128];pred=analyzer.predict([x['text'] for x in part])
  result.extend({**r,**p} for r,p in zip(part,pred))
  if progress:progress(min(start+128,len(rows))/len(rows))
 summaries=aggregate(result,getattr(analyzer,'aggregation_calibration',None));identity=hashlib.sha256(content+analyzer.version.encode()+note.encode()).hexdigest()
 bid,created=store.save(identity,analyzer.version,note,stats,result,summaries)
 return bid,created

def export_csv(rows,batch_id):
 if not rows:return b''
 rows=[{**r,'batch_id':batch_id} for r in rows];fields=list(dict.fromkeys(k for r in rows for k in r));buf=io.StringIO();wr=csv.DictWriter(buf,fieldnames=fields);wr.writeheader()
 for r in rows:
  safe={k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in r.items()};wr.writerow(safe)
 return buf.getvalue().encode('utf-8-sig')
