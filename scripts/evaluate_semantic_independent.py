"""One post-selection comparison on untouched new movies, plus prior version."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,hashlib
import joblib,numpy as np
from src.core import normalize
from scripts.train_semantic import measures

def main():
 bundle=joblib.load(R/'models/current.joblib');assert bundle['metrics']['selected_model']=='semantic_roberta_tiny'
 training=json.loads((R/'data/reports/semantic_rebuild_training.json').read_text(encoding='utf8'))
 old=joblib.load(R/f"models/{training['baseline_version']}.joblib")
 p=R/'data/rebuild/new_test.csv';assert hashlib.sha256(p.read_bytes()).hexdigest()==bundle['metrics']['data_hashes']['new_test']
 with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 x=[normalize(r['text']) for r in rows];y=np.array([int(r['user_rating']) for r in rows]);g=np.array([r['work_id'] for r in rows]);newp=bundle['pipeline'].predict_proba(x);oldp=old['pipeline'].predict_proba(x)
 comparison=[]
 for name in sorted({r['work_name'] for r in rows}):
  m=np.array([r['work_name']==name for r in rows]);actual=float(2*y[m].mean());before=float(2*(oldp[m]@np.arange(1,6)).mean());raw=float(2*(newp[m]@np.arange(1,6)).mean());estimate=bundle['aggregation_calibration'].estimate(newp[m]) if 'aggregation_calibration' in bundle else None;after=2*estimate['expected_rating'] if estimate and estimate['applied'] else raw;comparison.append({'电影':name,'评论数':int(m.sum()),'实际样本均分（10分制）':actual,'前版预测（10分制）':before,'新模型单条均值（10分制）':raw,'新模型作品评分（10分制）':after,'新模型偏差':after-actual})
 report={'model_version':bundle['version'],'previous_version':old['version'],'test_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':len(y),'movies':len(comparison),'new_model':measures(newp,y,g),'previous_model':measures(oldp,y,g),'movie_comparison':comparison,'protocol':'New movies were assigned before training by hash of names. No training or validation script reads this test file. This evaluation runs only after validation checkpoint selection and deployment. Source sampling is clustered and star labels unreviewed; new-test findings must not be used to tune this version.'}
 report['new_model']['calibrated_movie_mae']=float(np.mean([abs(x['新模型偏差'])/2 for x in comparison]))
 (R/'data/reports/semantic_independent_test.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__':main()
