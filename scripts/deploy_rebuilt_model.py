"""Validate selected semantic model and deploy without consulting test labels."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import json,csv,hashlib,shutil
import joblib,numpy as np
from src.core import Analyzer,normalize
from scripts.train_semantic import measures

def main():
 rp=R/'data/reports/semantic_rebuild_selection.json';report=json.loads(rp.read_text(encoding='utf8'));version=report['model_version'];p=R/f'models/{version}.joblib';bundle=joblib.load(p)
 with (R/'data/rebuild/validation.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 x=[normalize(r['text']) for r in rows];y=np.array([int(r['user_rating']) for r in rows]);g=np.array([r['work_id'] for r in rows]);probs=bundle['pipeline'].predict_proba(x)
 assert probs.shape==(len(rows),5) and np.isfinite(probs).all() and (probs>=0).all() and np.allclose(probs.sum(1),1,atol=1e-6)
 m=measures(probs,y,g);assert m['mae']<report['baseline_validation']['mae'];assert abs(m['mae']-report['selected']['mae'])<1e-6
 a=Analyzer(p);before,after=a.predict(['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀']);negative,positive=a.predict(['不推荐这部电影','推荐这部电影']);assert after['expected_rating']>before['expected_rating'] and positive['expected_rating']>negative['expected_rating']
 shutil.copyfile(p,R/'models/current.tmp');(R/'models/current.tmp').replace(R/'models/current.joblib')
 (R/'models/model_card.json').write_text(json.dumps(bundle['metrics'],ensure_ascii=False,indent=2),encoding='utf8')
 report.update({'deployed':True,'validation_probability_rows_checked':len(rows),'deployment_validation':m,'user_pair_after':[before,after]});rp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('DEPLOYED',version,json.dumps(m),flush=True)

if __name__=='__main__':main()
