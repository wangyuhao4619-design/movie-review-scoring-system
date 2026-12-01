"""Learn calibration from out-of-fold predictions on training movies only."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import json,time,hashlib
import numpy as np,joblib
from sklearn.base import clone
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from src.features import LogProbabilityCalibrator
from scripts.optimize_generalization import load,metrics,PAIRS

def main():
 old=joblib.load(R/'models/20261129T224721_polarity_multiclass.joblib');pipe=old['pipeline'];xt,yt,gt=load('train');xv,yv,gv=load('validation')
 cache=R/'.build/grouped_oof_calibration.joblib'
 config={'train_hash':old['metrics']['data_hashes']['train'],'version':old['version'],'folds':5}
 if cache.exists() and joblib.load(cache)['config']==config:oof=joblib.load(cache)['oof']
 else:
  oof=np.zeros((len(yt),5));x=np.array(xt,dtype=object)
  for k,(tr,ho) in enumerate(GroupKFold(n_splits=5).split(x,yt,gt)):
   m=clone(pipe);m.fit(x[tr].tolist(),yt[tr]);oof[ho]=m.predict_proba(x[ho].tolist());print('OOF fold',k+1,'done',flush=True)
  joblib.dump({'config':config,'oof':oof},cache)
 features=pipe.named_steps['features'];clf=pipe.named_steps['classifier'];b=features.transform(xv);pairx=[s for pair in PAIRS for s in pair];d=features.transform(pairx)
 base=metrics(pipe.predict_proba(xv),yv,gv);bp=(pipe.predict_proba(pairx)@np.arange(1,6)).reshape(-1,2);guard=int(np.sum(bp[:,1]>bp[:,0]));best=None
 report={'previous_version':old['version'],'baseline_validation':base,'protocol':'5 folds grouped by movie, fit vocabulary and classifier in each train fold. Fit calibrator on out-of-fold TRAIN probabilities and labels. Validation selects C and mixing weight. No test read. Require review MAE, movie MAE and absolute mean bias no worse, diagnostic directions preserved. Minimize review MAE + 0.25 * movie MAE.','candidates':[],'train_oof_metrics':metrics(oof,yt,gt)}
 for c in [.01,.1,1,10]:
  calibrator=LogisticRegression(C=c,max_iter=400,tol=.0005,random_state=20261103).fit(np.log(np.maximum(oof,1e-9)),yt)
  for weight in [.25,.5,1.]:
   head=LogProbabilityCalibrator(clf,calibrator,weight);p=head.predict_proba(b);m=metrics(p,yv,gv);pairs=(head.predict_proba(d)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]));e={'C':c,'weight':weight,**m,'diagnostic_correct':correct};report['candidates'].append(e);print(e,flush=True)
   value=m['review_mae']+.25*m['movie_mae']
   if m['review_mae']<base['review_mae'] and m['movie_mae']<=base['movie_mae'] and abs(m['mean_bias'])<=abs(base['mean_bias']) and correct>=guard and (best is None or value<best[0]):best=(value,head,e,pairs)
 if best:
  _,head,e,pairs=best;version=time.strftime('%Y%m%dT%H%M%S')+'_group_calibrated';card={'model_version':version,'selected_model':'char_polarity_group_calibrated','new_validation':{'mae':e['review_mae'],**e},'data_hashes':old['metrics']['data_hashes'],'evaluation_note':report['protocol']+' Reused old test will be a version comparison only.'};bundle={'pipeline':Pipeline([('features',features),('classifier',head)]),'version':version,'data_version':old['data_version'],'metrics':card};joblib.dump(bundle,R/f'models/{version}.joblib');report.update({'candidate_version':version,'selected':e,'pair_predictions':pairs.tolist(),'deployed':False})
 else:report.update({'candidate_version':None,'deployed':False})
 (R/'data/reports/group_calibration_optimization.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('SELECTED',report.get('selected'),flush=True)

if __name__=='__main__':main()
