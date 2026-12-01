"""Select a semantic hybrid and movie calibration on validation, never test."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,time,hashlib,shutil
import numpy as np,joblib,torch
from sklearn.pipeline import Pipeline,FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from src.semantic import SemanticRatingModel
from src.features import ProbabilityEnsemble,TemperatureClassifier
from src.features import PolarityFeatures
from src.movie_calibration import MoviePriorEstimator
from src.core import normalize
from scripts.train_semantic import measures

def read(name):
 with (R/f'data/rebuild/{name}.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 return [normalize(r['text']) for r in rows],np.array([int(r['user_rating']) for r in rows]),np.array([r['work_id'] for r in rows])

def main():
 report=json.loads((R/'data/reports/semantic_rebuild_training.json').read_text(encoding='utf8'))
 assert 'candidate_version' in report,'Fine-tuning must finish before model selection'
 old=joblib.load(R/f"models/{report['baseline_version']}.joblib")
 original=joblib.load(R/f"models/{report['candidate_version']}.joblib")
 source=R/original['pipeline'].model_dir;version=time.strftime('%Y%m%dT%H%M%S')+'_semantic_rebuilt';frozen=R/'models/semantic_versions'/version
 shutil.copytree(source,frozen);semantic=SemanticRatingModel('models/semantic_versions/'+version)
 xt,yt,gt=read('train');xv,yv,gv=read('validation');xc,yc,gc=read('calibration')
 pairx=[normalize(s) for s in ['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀','不推荐这部电影','推荐这部电影','这部电影不好看','这部电影好看']]
 # Predict once per model; all hyperparameter comparisons reuse frozen arrays.
 sp=semantic.predict_proba(xv);sc=semantic.predict_proba(xc);sd=semantic.predict_proba(pairx)
 op=old['pipeline'].predict_proba(xv);oc=old['pipeline'].predict_proba(xc);od=old['pipeline'].predict_proba(pairx)
 baseline=measures(op,yv,gv);trials=[];best=None
 # Refit the statistical branch on expanded data as well. Rebuilding must not
 # leave that branch frozen to the old, narrower 21k-comment training subset.
 cache=R/'.build/rebuilt_statistical.joblib';train_hash=hashlib.sha256((R/'data/rebuild/train.csv').read_bytes()).hexdigest()
 cached=joblib.load(cache) if cache.exists() else None
 if cached and cached['train_hash']==train_hash:stat=cached['pipeline']
 else:
  stat=Pipeline([('features',FeatureUnion([('char',TfidfVectorizer(analyzer='char',ngram_range=(1,5),max_features=80000,min_df=2,sublinear_tf=True)),('polarity',PolarityFeatures())])),('classifier',LogisticRegression(C=2,max_iter=500,tol=.001,random_state=20261130))]);stat.fit(xt,yt);joblib.dump({'train_hash':train_hash,'pipeline':stat},cache)
 fp=stat.predict_proba(xv);fc=stat.predict_proba(xc);fd=stat.predict_proba(pairx)
 bases={'previous':(old['pipeline'],op,oc,od),'retrained':(stat,fp,fc,fd)}
 for base_name,(_,bp,bc,bd) in bases.items():
  for temperature in [1.,1.5,2.,3.]:
   def tempered(p):
    z=np.log(np.maximum(p,1e-12))/temperature;z-=z.max(1,keepdims=True);q=np.exp(z);return q/q.sum(1,keepdims=True)
   vp,cp,dp=tempered(sp),tempered(sc),tempered(sd)
   for weight in [.25,.5,.75,1.]:
    p=(1-weight)*bp+weight*vp;c=(1-weight)*bc+weight*cp;d=(1-weight)*bd+weight*dp
    m=measures(p,yv,gv);directions=(d@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(directions[:,1]>directions[:,0]));entry={'statistical_branch':base_name,'semantic_weight':weight,'temperature':temperature,**m,'known_directions':correct};trials.append(entry)
    value=m['mae']+.25*m['movie_mae']
    if correct==3 and m['mae']<baseline['mae'] and (best is None or value<best[0]):best=(value,entry,p,c)
 if best is None:raise RuntimeError('No semantic candidate improved validation review MAE while preserving known directions; do not deploy.')
 _,selected,vp,cp=best
 # Learn prediction confusion from extra, unseen fine-tuning comments.
 confusion=np.column_stack([cp[yc==k].mean(0) for k in range(1,6)]);prior=np.bincount(yc,minlength=6)[1:]/len(yc)
 calibration_trials=[];calbest=None;raw_movie=selected['movie_mae']
 for strength in [.0001,.001,.01,.1]:
  for blend in [.5,1.]:
   est=MoviePriorEstimator(confusion,prior,strength,blend);errors=[];details=[]
   for movie in sorted(set(gv)):
    mask=gv==movie;r=est.estimate(vp[mask]);actual=float(yv[mask].mean());errors.append(abs(r['expected_rating']-actual));details.append({'work_id':movie,'actual_stars':actual,**r})
   mae=float(np.mean(errors));entry={'strength':strength,'blend':blend,'movie_mae':mae};calibration_trials.append(entry)
   if mae<raw_movie*.95 and (calbest is None or mae<calbest[0]):calbest=(mae,est,entry,details)
 head=ProbabilityEnsemble(bases[selected['statistical_branch']][0],TemperatureClassifier(semantic,selected['temperature']),selected['semantic_weight'])
 manifest=json.loads((R/'data/rebuild/manifest.json').read_text(encoding='utf8'))
 metrics={'model_version':version,'selected_model':'semantic_roberta_tiny','new_validation':selected,'baseline_validation_expanded':baseline,'data_hashes':{**{s:d['sha256'] for s,d in manifest['splits'].items()},'test':old['metrics']['data_hashes']['test']},'pretrained_source':report['source']['source_page'],'pretrained_revision':report['source']['revision'],'weight_sha256':hashlib.sha256((frozen/'model.safetensors').read_bytes()).hexdigest(),'evaluation_note':'Fine-tune on18 training movies, choose checkpoint/temperature/blend on5 validation movies. Extra calibration comments are not fine-tuning examples. Test text hashes used only for preprocessing duplicate exclusions; no test labels used for fitting or selection. Old test is reused comparison; new3 movies untouched by model selection.'}
 bundle={'pipeline':head,'version':version,'data_version':manifest['splits']['train']['sha256'][:12],'metrics':metrics}
 if calbest:
  metrics['aggregation_calibration']=calbest[2];bundle['aggregation_calibration']=calbest[1]
 result={'model_version':version,'baseline_version':old['version'],'baseline_validation':baseline,'retrained_statistical_validation':measures(fp,yv,gv),'review_candidates':trials,'selected':selected,'movie_calibration_trials':calibration_trials,'aggregation_calibration':calbest[2] if calbest else None,'validation_movies':calbest[3] if calbest else [],'calibration_source_sha256':hashlib.sha256((R/'data/rebuild/calibration.csv').read_bytes()).hexdigest(),'protocol':metrics['evaluation_note'],'deployed':False}
 joblib.dump(bundle,R/f'models/{version}.joblib');(R/'data/reports/semantic_rebuild_selection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print('SELECTED',json.dumps({'review':selected,'movie_calibration':result['aggregation_calibration']}),flush=True)

if __name__=='__main__':main()
