import sys,unittest,tempfile,io,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import bootstrap
from src.core import *
class CoreTests(unittest.TestCase):
 def test_movie_distribution_calibration_is_not_a_fixed_bonus(self):
  from src.movie_calibration import MoviePriorEstimator
  confusion=.8*np.eye(5)+.04*np.ones((5,5))
  estimator=MoviePriorEstimator(confusion,np.full(5,.2),strength=.00001)
  low=estimator.estimate(np.tile(confusion[:,0],(200,1)))
  high=estimator.estimate(np.tile(confusion[:,4],(200,1)))
  self.assertLess(low['expected_rating'],low['raw_expected_rating'])
  self.assertGreater(high['expected_rating'],high['raw_expected_rating'])
  self.assertTrue(1<=low['expected_rating']<=high['expected_rating']<=5)
  self.assertFalse(estimator.estimate(np.tile(confusion[:,4],(20,1)))['applied'])
 def test_stale_feature_module_recovers(self):
  from src import features
  from unittest.mock import patch
  # Reproduce a long-running process that imported features before deployment.
  with patch.object(features,'ProbabilityEnsemble',create=True):
   del features.ProbabilityEnsemble
   a=Analyzer()
   self.assertEqual(len(a.predict(['剧情精彩，值得推荐'])),1)
   self.assertTrue(hasattr(features,'ProbabilityEnsemble'))
 def test_emoji_boundaries(self):
  from src.presentation import score_band
  self.assertEqual([score_band(x)[0] for x in [0,19.99,20,40,60,80,100]],['😞','😞','🙁','😐','🙂','🤩','🤩'])
 def test_comparison_direction_flag(self):
  from src.presentation import comparison
  r={'text_index':60,'expected_rating':3.4,'model_version':'test'}
  self.assertTrue(comparison(r,{**r,'text_index':50,'expected_rating':3},'更积极')['direction_mismatch'])

 def test_score(self):
  r=score([.05,.05,.10,.50,.30]);self.assertAlmostEqual(r['expected_rating'],3.95);self.assertAlmostEqual(r['text_index'],73.75)
  for p in [[1,0,0,0,0],[0,0,0,0,1]]:self.assertIn(score(p)['text_index'],[0,100])
  with self.assertRaises(ValueError):score([1,1,1,1,1])
 def test_csv_cleaning(self):
  b='work_id,text\na,好看\na,好看\na,\nb,太差\n'.encode();rows,s=read_upload(b);self.assertEqual(len(rows),2);self.assertEqual(s['filtered']['duplicate'],1)
  with self.assertRaises(ValueError):read_upload(b'text\nhello')
 def test_store_failure_and_idempotency(self):
  with tempfile.TemporaryDirectory() as t:
   st=Store(Path(t)/'db.sqlite');a=Analyzer();raw='work_id,text\na,剧情很好看\na,演技不错\n'.encode()
   b,created=analyze_batch(a,st,raw);self.assertTrue(created);self.assertFalse(analyze_batch(a,st,raw)[1]);self.assertEqual(st.get(b)['summaries'][0]['n'],2)
   class Broken:
    version='broken'
    def predict(self,texts):raise RuntimeError('injected failure')
   with self.assertRaises(RuntimeError):analyze_batch(Broken(),st,raw)
   self.assertEqual(len(st.list()),1)
 def test_export(self):
  r=list(csv.DictReader(io.StringIO(export_csv([{'text':'=SUM(1,2)','score':1}],'batch').decode('utf-8-sig'))))[0];self.assertTrue(r['text'].startswith("'="));self.assertEqual(r['batch_id'],'batch')
 def test_user_reported_direction(self):
  a=Analyzer();low,high=a.predict(['剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀'])
  self.assertGreater(high['expected_rating'],low['expected_rating'])
 def test_negation_direction(self):
  a=Analyzer();low,high=a.predict(['不推荐这部电影','推荐这部电影'])
  self.assertGreater(high['expected_rating'],low['expected_rating'])
 def test_model_probabilities(self):
  a=Analyzer();rows=a.predict(['剧情精彩，很喜欢','剧情拖沓，浪费时间'])
  for r in rows:self.assertTrue(0<=r['text_index']<=100);self.assertAlmostEqual(sum(r[f'p{i}'] for i in range(1,6)),1)
  with self.assertRaises(ValueError):a.predict([' '])
if __name__=='__main__':unittest.main()
