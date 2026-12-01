"""Check selected candidate before atomic deployment. No test-set selection."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,shutil,hashlib
import numpy as np,joblib
from src.core import Analyzer

def main():
 rp=R/'data/reports/calibrated_ensemble_optimization.json';report=json.loads(rp.read_text(encoding='utf8'));version=report['candidate_version']
 assert version, 'No eligible candidate'
 path=R/f'models/{version}.joblib';candidate=joblib.load(path)
 val=R/'data/processed/validation.csv'
 assert hashlib.sha256(val.read_bytes()).hexdigest()==candidate['metrics']['data_hashes']['validation']
 rows=list(csv.DictReader(val.open(encoding='utf-8-sig')))
 p=candidate['pipeline'].predict_proba([r['text'] for r in rows])
 assert p.shape==(4285,5) and np.isfinite(p).all() and (p>=0).all() and np.allclose(p.sum(1),1)
 a=Analyzer(path);cases=['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀','不推荐这部电影','推荐这部电影']
 predictions=a.predict(cases)
 assert predictions[1]['expected_rating']>predictions[0]['expected_rating']
 assert predictions[3]['expected_rating']>predictions[2]['expected_rating']
 # Keep the already reported evaluation as an immutable versioned comparison.
 previous=R/'data/reports/frozen_test_evaluation.json'
 if previous.exists():
  old=json.loads(previous.read_text(encoding='utf8'));archive=R/'data/reports/test_evaluations';archive.mkdir(exist_ok=True);(archive/f"{old['model_version']}.json").write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf8')
 shutil.copyfile(path,R/'models/current.tmp');(R/'models/current.tmp').replace(R/'models/current.joblib')
 (R/'models/model_card.json').write_text(json.dumps(candidate['metrics'],ensure_ascii=False,indent=2),encoding='utf8')
 report.update({'deployed':True,'probability_validation_rows':len(rows),'user_pair_after':[{'expected_rating':r['expected_rating'],'text_index':r['text_index']} for r in predictions[:2]]});rp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('Deployed',version,'validated',len(rows),'rows',json.dumps(report['user_pair_after']))

if __name__=='__main__':main()
