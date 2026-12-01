"""Make a review-only demo batch for the already evaluated old test movies."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,io,json
from src.core import Analyzer,Store,analyze_batch
with (R/'data/processed/test.csv').open(encoding='utf-8-sig',newline='') as f:source=list(csv.DictReader(f))
out=io.StringIO();fields=['work_id','work_name','text','source','comment_time'];w=csv.DictWriter(out,fieldnames=fields);w.writeheader()
for r in source:w.writerow({k:r[k] for k in fields})
content=out.getvalue().encode('utf-8-sig');(R/'examples/测试电影评论_4285条.csv').write_bytes(content)
a=Analyzer();bid,created=analyze_batch(a,Store(),content,'模型重建：美国队长3与钢铁侠1，冻结旧测试评论版本对照')
print('Demo batch',bid,'created',created,'model',a.version,flush=True)
