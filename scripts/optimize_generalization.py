"""Select on fixed validation only. Do not read test data here."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,hashlib,time
import numpy as np,joblib
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error,f1_score,log_loss
from src.features import TemperatureClassifier

PAIRS=[('这部电影不好看','这部电影好看'),('不推荐这部电影','推荐这部电影'),('剧情一般，演技一般','剧情精彩，演技出色'),('剧情很差，演员表演很差','剧情很好，演员表演很好'),('没有感动到我','深深感动了我'),('剧情不错，但是演技太差','剧情不错，而且演技很好'),('剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀')]

def load(name):
 p=R/f'data/processed/{name}.csv';rows=list(csv.DictReader(p.open(encoding='utf-8-sig')))
 return [r['text'] for r in rows],np.array([int(r['user_rating']) for r in rows]),np.array([r['work_id'] for r in rows])

def metrics(p,y,g):
 pred=p@np.arange(1,6)
 return {'review_mae':float(mean_absolute_error(y,pred)),'movie_mae':float(np.mean([abs(pred[g==m].mean()-y[g==m].mean()) for m in sorted(set(g))])), 'macro_f1':float(f1_score(y,p.argmax(1)+1,average='macro')),'log_loss':float(log_loss(y,p,labels=[1,2,3,4,5])),'mean_bias':float((pred-y).mean())}

def main():
 old=joblib.load(R/'models/20261129T224721_polarity_multiclass.joblib');pipe=old['pipeline'];features=pipe.named_steps['features']
 xt,yt,gt=load('train');xv,yv,gv=load('validation')
 a=features.transform(xt);b=features.transform(xv);pair_x=[s for pair in PAIRS for s in pair];d=features.transform(pair_x)
 base=metrics(pipe.predict_proba(xv),yv,gv)
 base_correct=int(np.sum(np.diff((pipe.predict_proba(pair_x)@np.arange(1,6)).reshape(-1,2),axis=1)>0))
 report={'previous_version':old['version'],'baseline_validation':base,'selection_rule':'No test read. Require validation review MAE improvement, movie MAE no worse, diagnostic directions no worse. Minimize review MAE + 0.25 * movie MAE. Temperature is selected hyperparameter, not a claim of probability calibration.','candidates':[]}
 best=None
 for c in [2,8,32,128]:
  if c==2:clf=pipe.named_steps['classifier']
  else:
   clf=LogisticRegression(C=c,max_iter=600,tol=.0005,random_state=20261103);clf.fit(a,yt)
  for temp in [.6,.8,1.,1.2]:
   head=TemperatureClassifier(clf,temp);p=head.predict_proba(b);m=metrics(p,yv,gv)
   pairs=(head.predict_proba(d)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]))
   entry={'C':c,'temperature':temp,**m,'diagnostic_correct':correct};report['candidates'].append(entry);print(json.dumps(entry),flush=True)
   value=m['review_mae']+.25*m['movie_mae']
   if m['review_mae']<base['review_mae'] and m['movie_mae']<=base['movie_mae'] and correct>=base_correct and (best is None or value<best[0]):best=(value,head,entry,pairs)
 if best:
  _,head,chosen,pairs=best;newpipe=Pipeline([('features',features),('classifier',head)])
  version=time.strftime('%Y%m%dT%H%M%S')+'_generalization'
  card={'model_version':version,'selected_model':'char_polarity_temperature_logistic','new_validation':chosen,'data_hashes':old['metrics']['data_hashes'],'evaluation_note':'Selected on existing validation only. Previous test results belong to previous versions; test is a reused development-era holdout, not a new blind test. Temperature-selected probabilities have not been independently calibrated.'}
  bundle={'pipeline':newpipe,'version':version,'data_version':old['data_version'],'metrics':card}
  # Save candidate first. Deployment requires checks in a separate step.
  joblib.dump(bundle,R/f'models/{version}.joblib');report.update({'candidate_version':version,'selected':chosen,'pair_predictions':pairs.tolist(),'deployed':False})
 else:report.update({'candidate_version':None,'deployed':False})
 (R/'data/reports/generalization_optimization.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('SELECTED',report.get('selected'),flush=True)

if __name__=='__main__':main()
