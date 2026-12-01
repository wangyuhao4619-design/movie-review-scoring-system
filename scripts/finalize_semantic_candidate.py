"""Freeze selected weights, verify validation improvement, deploy before test."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,hashlib,shutil
import numpy as np,joblib
from src.core import Analyzer,normalize
from scripts.train_semantic import measures

def main():
 rp=R/'data/reports/semantic_rebuild_training.json';report=json.loads(rp.read_text(encoding='utf8'));version=report['candidate_version'];candidate_path=R/f'models/{version}.joblib';bundle=joblib.load(candidate_path)
 # Support candidates created by a training process started before immutable
 # artifact export was added. Preserve its selected weights before deployment.
 original=R/bundle['pipeline'].model_dir;frozen=R/'models/semantic_versions'/version
 if original.resolve()!=frozen.resolve():
  shutil.copytree(original,frozen,dirs_exist_ok=True);bundle['pipeline'].model_dir='models/semantic_versions/'+version
 previous=joblib.load(R/'models/current.joblib')
 bundle['metrics']['data_hashes']['test']=previous['metrics']['data_hashes']['test']
 bundle['metrics']['weight_sha256']=hashlib.sha256((frozen/'model.safetensors').read_bytes()).hexdigest()
 with (R/'data/rebuild/validation.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 x=[normalize(r['text']) for r in rows];y=np.array([int(r['user_rating']) for r in rows]);g=np.array([r['work_id'] for r in rows]);p=bundle['pipeline'].predict_proba(x);actual=measures(p,y,g)
 assert np.isfinite(p).all() and (p>=0).all() and np.allclose(p.sum(1),1,atol=1e-6)
 baseline=report['baseline_validation_expanded']
 assert actual['mae']<baseline['mae'],('Validation review MAE did not improve',actual,baseline)
 assert actual['mae']+.25*actual['movie_mae']<baseline['mae']+.25*baseline['movie_mae'],('Validation composite did not improve',actual,baseline)
 joblib.dump(bundle,candidate_path)
 check=Analyzer(candidate_path);lo,hi=check.predict(['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀']);nlo,nhi=check.predict(['不推荐这部电影','推荐这部电影'])
 assert hi['expected_rating']>lo['expected_rating'] and nhi['expected_rating']>nlo['expected_rating']
 shutil.copyfile(candidate_path,R/'models/current.tmp');(R/'models/current.tmp').replace(R/'models/current.joblib')
 (R/'models/model_card.json').write_text(json.dumps(bundle['metrics'],ensure_ascii=False,indent=2),encoding='utf8')
 report.update({'deployed':True,'deployment_validation':actual,'validation_probability_rows_checked':len(rows),'user_pair_after':[lo,hi]});rp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('DEPLOYED',version,json.dumps(actual),flush=True)

if __name__=='__main__':main()
