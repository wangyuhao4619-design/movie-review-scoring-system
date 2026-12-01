"""Freeze data, select on validation, evaluate once, save deployable bundle."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import bootstrap
import csv,json,time,hashlib,warnings,platform
from datetime import datetime,timezone
import numpy as np,sklearn,joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score,mean_absolute_error,confusion_matrix,classification_report

def load(name):
 p=ROOT/'data/processed'/f'{name}.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
 return [x['text'] for x in r],np.array([int(x['user_rating']) for x in r]),r,hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 start=time.monotonic();xt,yt,rt,ht=load('train');xv,yv,rv,hv=load('validation');xs,ys,rs,hs=load('test')
 assert not ({r['work_id'] for r in rt}&{r['work_id'] for r in rs})
 vector=TfidfVectorizer(analyzer='char',ngram_range=(2,4),max_features=30000,min_df=2,sublinear_tf=True);a=vector.fit_transform(xt);b=vector.transform(xv)
 candidates=[('logreg_C0.5',LogisticRegression(C=.5,max_iter=300,tol=.001,random_state=20261103)),('logreg_C2',LogisticRegression(C=2,max_iter=300,tol=.001,random_state=20261103)),('naive_bayes',MultinomialNB(alpha=1))]
 records=[];best=None
 for name,clf in candidates:
  t=time.monotonic()
  with warnings.catch_warnings(record=True) as ws: warnings.simplefilter('always');clf.fit(a,yt)
  f=float(f1_score(yv,clf.predict(b),average='macro'));records.append({'model':name,'validation_five_star_macro_f1':f,'fit_seconds':time.monotonic()-t,'warnings':[str(w.message) for w in ws]});print(records[-1],flush=True)
  if best is None or f>best[0]:best=(f,name,clf)
 _,name,clf=best;pipe=Pipeline([('tfidf',vector),('clf',clf)]);prob=pipe.predict_proba(xs);classes=clf.classes_;expected=prob@classes;pred=classes[prob.argmax(1)]
 sp=np.column_stack([prob[:,classes<=2].sum(1),prob[:,classes==3].sum(1),prob[:,classes>=4].sum(1)]);st=np.where(ys<=2,0,np.where(ys==3,1,2));sd=sp.argmax(1)
 majority=int(np.bincount(yt).argmax());mean=float(yt.mean());groups={}
 for r,y,p in zip(rs,ys,expected):groups.setdefault(r['work_id'],[[],[]]);groups[r['work_id']][0].append(float(y));groups[r['work_id']][1].append(float(p))
 version=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+name
 metrics={'model_version':version,'selected_model':name,'validation_comparison':records,'test_rows':len(ys),'five_star_mae':float(mean_absolute_error(ys,expected)),'five_star_macro_f1':float(f1_score(ys,pred,average='macro')),'sentiment_macro_f1':float(f1_score(st,sd,average='macro')),'classification_report':classification_report(ys,pred,output_dict=True,zero_division=0),'confusion_matrix':confusion_matrix(ys,pred,labels=[1,2,3,4,5]).tolist(),'baseline_majority_star_macro_f1':float(f1_score(ys,np.full(len(ys),majority),average='macro')),'baseline_mean_star_mae':float(mean_absolute_error(ys,np.full(len(ys),mean))),'movie_mean_star_mae':float(np.mean([abs(np.mean(x)-np.mean(y)) for x,y in groups.values()])),'test_movies':len(groups),'total_seconds':time.monotonic()-start,'data_hashes':{'train':ht,'validation':hv,'test':hs},'sklearn':sklearn.__version__,'python':platform.python_version(),'limitations':'14 movies from partial source download; 2 test movies; star-derived weak labels; manual review not completed. BERT not trained.'}
 bundle={'pipeline':pipe,'version':version,'data_version':ht[:12],'metrics':metrics}
 (ROOT/'models').mkdir(exist_ok=True);joblib.dump(bundle,ROOT/'models/current.joblib');joblib.dump(bundle,ROOT/'models'/f'{version}.joblib');(ROOT/'models/model_card.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8');(ROOT/'data/reports/baseline_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(metrics,ensure_ascii=False,indent=2),flush=True)
