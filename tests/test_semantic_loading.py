"""Regression coverage for meta tensors and concurrent first inference."""
import sys,json,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from src.core import Analyzer
from src.semantic import SemanticRatingModel

def semantic_component(model):
 if isinstance(model,SemanticRatingModel):return model
 for attr in ['first','second','estimator']:
  if hasattr(model,attr):
   try:return semantic_component(getattr(model,attr))
   except ValueError:pass
 raise ValueError('No semantic component')

class SemanticLoadingTests(unittest.TestCase):
 def test_eager_load_ignores_ambient_meta_device(self):
  import torch
  source=semantic_component(Analyzer().model)
  m=SemanticRatingModel(source.model_dir)
  with torch.device('meta'):m._load()
  self.assertTrue(all(t.device.type=='cpu' for t in list(m._model.parameters())+list(m._model.buffers())))
  p=m.predict_proba(['剧情精彩，演员表现优秀'])
  self.assertTrue(np.isfinite(p).all());self.assertAlmostEqual(float(p.sum()),1,places=6)

 def test_concurrent_cold_predictions_and_saved_score_parity(self):
  import threading
  cases=['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀']
  barrier=threading.Barrier(3)
  def run(_):
   a=Analyzer();barrier.wait(timeout=20);return a.predict(cases)
  with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,range(3)))
  expected=json.loads((R/'data/reports/semantic_rebuild_selection.json').read_text(encoding='utf8'))['user_pair_after']
  for result in results:
   for actual,saved in zip(result,expected):self.assertAlmostEqual(actual['expected_rating'],saved['expected_rating'],places=5)
   self.assertGreater(result[1]['expected_rating'],result[0]['expected_rating'])

if __name__=='__main__':unittest.main()
