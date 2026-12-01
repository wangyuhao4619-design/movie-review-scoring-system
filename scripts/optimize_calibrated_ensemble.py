"""Joint ordinal and movie-held-out calibration, validation selection only."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import json,time
import numpy as np,joblib
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from scipy.optimize import minimize
from src.features import OrdinalRidgeClassifier,LogProbabilityCalibrator,ProbabilityEnsemble
from scripts.optimize_generalization import load,metrics,PAIRS

def main():
 old=joblib.load(R/'models/20261129T224721_polarity_multiclass.joblib');pipe=old['pipeline'];xt,yt,gt=load('train');xv,yv,gv=load('validation');feat=pipe.named_steps['features'];clf=pipe.named_steps['classifier'];a=feat.transform(xt);b=feat.transform(xv);px=[s for pair in PAIRS for s in pair];d=feat.transform(px)
 oof=joblib.load(R/'.build/grouped_oof_calibration.joblib');assert oof['config']['version']==old['version']
 # Fixed component configurations: ordinal alpha=1 and strongest regularized
 # calibration C=.01. Only two mixing weights are selected below.
 ridge=OrdinalRidgeClassifier(alpha=1.).fit(a,yt)
 cal=LogisticRegression(C=.01,max_iter=400,tol=.0005,random_state=20261103).fit(np.log(np.maximum(oof['oof'],1e-9)),yt)
 calibrated=LogProbabilityCalibrator(clf,cal,1.)
 base=metrics(pipe.predict_proba(xv),yv,gv);best=None;report={'previous_version':old['version'],'baseline_validation':base,'protocol':'Uses training-only 5-fold movie-grouped OOF calibration and training-only ordinal ridge. Only validation is used to select blend weights. No test read. Require review MAE improvement, movie MAE and absolute mean bias no worse, 7 known directions correct. Minimize review MAE + 0.25 movie MAE. Multiple experiments on 2 validation movies can overfit; new independent films required.','candidates':[]}
 for ridge_weight in [.1,.25,.5]:
  for cal_weight in [.25,.5,.75]:
   if ridge_weight+cal_weight>1:continue
   first=ProbabilityEnsemble(clf,ridge,ridge_weight/(1-cal_weight))
   head=ProbabilityEnsemble(first,calibrated,cal_weight)
   p=head.predict_proba(b);m=metrics(p,yv,gv);pairs=(head.predict_proba(d)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]));e={'ridge_alpha':1.,'calibrator_C':.01,'ridge_weight':ridge_weight,'calibration_weight':cal_weight,**m,'diagnostic_correct':correct};report['candidates'].append(e);print(e,flush=True);value=m['review_mae']+.25*m['movie_mae']
   if m['review_mae']<base['review_mae'] and m['movie_mae']<=base['movie_mae'] and abs(m['mean_bias'])<=abs(base['mean_bias']) and correct==7 and (best is None or value<best[0]):best=(value,head,e,pairs)
 # Refine the convex mixture on validation rather than rounding weights to
 # a coarse grid. Constraints remain the same; test data is still untouched.
 basep=clf.predict_proba(b);calp=calibrated.predict_proba(b)
 for alpha in [.1,1.]:
  ordinal=OrdinalRidgeClassifier(alpha=alpha).fit(a,yt);rp=ordinal.predict_proba(b)
  def mix(w):return (1-w.sum())*basep+w[0]*rp+w[1]*calp
  def objective(w):
   v=metrics(mix(w),yv,gv);return v['review_mae']+.25*v['movie_mae']
  def constraints(w):
   v=metrics(mix(w),yv,gv)
   return np.array([1-w.sum(),base['review_mae']-v['review_mae'],base['movie_mae']-v['movie_mae'],abs(base['mean_bias'])-abs(v['mean_bias']),base['log_loss']-v['log_loss']])
  opt=minimize(objective,[.1,.2],method='SLSQP',bounds=[(0,.999),(0,.999)],constraints={'type':'ineq','fun':constraints},options={'maxiter':100,'ftol':1e-10})
  if not opt.success or constraints(opt.x).min() < -1e-8:continue
  rw,cw=map(float,opt.x);head=ProbabilityEnsemble(ProbabilityEnsemble(clf,ordinal,rw/(1-cw)),calibrated,cw);m=metrics(head.predict_proba(b),yv,gv);pairs=(head.predict_proba(d)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]));e={'ridge_alpha':alpha,'calibrator_C':.01,'ridge_weight':rw,'calibration_weight':cw,**m,'diagnostic_correct':correct,'weight_selection':'constrained validation optimization'};report['candidates'].append(e);print('REFINED',e,flush=True)
  value=m['review_mae']+.25*m['movie_mae']
  if m['review_mae']<base['review_mae']-1e-6 and correct==7 and (best is None or value<best[0]):best=(value,head,e,pairs)
 if best:
  _,head,e,pairs=best;version=time.strftime('%Y%m%dT%H%M%S')+'_calibrated_ordinal_ensemble';card={'model_version':version,'selected_model':'char_polarity_calibrated_ordinal_ensemble','new_validation':{'mae':e['review_mae'],**e},'data_hashes':old['metrics']['data_hashes'],'evaluation_note':report['protocol']+' Previously viewed test is a reused comparison set.'};bundle={'pipeline':Pipeline([('features',feat),('classifier',head)]),'version':version,'data_version':old['data_version'],'metrics':card};joblib.dump(bundle,R/f'models/{version}.joblib');report.update({'candidate_version':version,'selected':e,'pair_predictions':pairs.tolist(),'deployed':False})
 else:report.update({'candidate_version':None,'deployed':False})
 (R/'data/reports/calibrated_ensemble_optimization.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('SELECTED',report.get('selected'),flush=True)

if __name__=='__main__':main()
