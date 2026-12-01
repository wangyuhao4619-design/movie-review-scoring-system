import sys,csv
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
from src.core import Analyzer,Store,analyze_batch
with (R/'data/processed/validation.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
# One held-out movie, 80 real comments. Training data is not used as a flattering demo.
wid=rows[0]['work_id'];selected=[r for r in rows if r['work_id']==wid][:80]
with (R/'examples/reviews_demo.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['work_id','work_name','text','source','comment_time']);w.writeheader();w.writerows({k:r[k] for k in w.fieldnames} for r in selected)
bid,created=analyze_batch(Analyzer(),Store(),(R/'examples/reviews_demo.csv').read_bytes(),'DMSC验证集演示：80条原始评论，历史数据，非当前口碑');print('Demo batch',bid,created)
