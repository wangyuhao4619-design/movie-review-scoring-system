"""Compare squared-loss ordinal heads using validation, never test labels."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import json,time
import numpy as np,joblib
from sklearn.pipeline import Pipeline
from src.features import OrdinalRidgeClassifier,ProbabilityEnsemble
from scripts.optimize_generalization import load,metrics,PAIRS

def main():
 old=joblib.load(R/'models/20261129T224721_polarity_multiclass.joblib');pipe=old['pipeline'];xt,yt,gt=load('train');xv,yv,gv=load('validation');feat=pipe.named_steps['features'];clf=pipe.named_steps['classifier'];a=feat.transform(xt);b=feat.transform(xv);px=[s for pair in PAIRS for s in pair];d=feat.transform(px)
 base=metrics(pipe.predict_proba(xv),yv,gv);best=None;report={'previous_version':old['version'],'baseline_validation':base,'selection_rule':'Validation only, no test read. Require review MAE improvement, movie MAE and absolute mean bias no worse, and all 7 known diagnostic directions correct. Minimize review MAE + 0.25 movie MAE. Ordinal cumulative probabilities use squared loss and monotonic projection; no independent probability calibration claim.','candidates':[]}
 for alpha in [.1,1.,10.,100.]:
  ridge=OrdinalRidgeClassifier(alpha).fit(a,yt)
  for weight in [.25,.5,1.]:
   head=ProbabilityEnsemble(clf,ridge,weight);p=head.predict_proba(b);m=metrics(p,yv,gv);pairs=(head.predict_proba(d)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]));entry={'alpha':alpha,'weight':weight,**m,'diagnostic_correct':correct};report['candidates'].append(entry);print(entry,flush=True);value=m['review_mae']+.25*m['movie_mae']
   if m['review_mae']<base['review_mae'] and m['movie_mae']<=base['movie_mae'] and abs(m['mean_bias'])<=abs(base['mean_bias']) and correct==7 and (best is None or value<best[0]):best=(value,head,entry,pairs)
 if best:
  _,head,e,pairs=best;version=time.strftime('%Y%m%dT%H%M%S')+'_ordinal_ensemble';card={'model_version':version,'selected_model':'char_polarity_logistic_ordinal_ridge','new_validation':{'mae':e['review_mae'],**e},'data_hashes':old['metrics']['data_hashes'],'evaluation_note':report['selection_rule']+' Previous test has been viewed and is a reused comparison set.'};bundle={'pipeline':Pipeline([('features',feat),('classifier',head)]),'version':version,'data_version':old['data_version'],'metrics':card};joblib.dump(bundle,R/f'models/{version}.joblib');report.update({'candidate_version':version,'selected':e,'pair_predictions':pairs.tolist(),'deployed':False})
 else:report.update({'candidate_version':None,'deployed':False})
 (R/'data/reports/ordinal_ensemble_optimization.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('SELECTED',report.get('selected'),flush=True)

if __name__=='__main__':main()
