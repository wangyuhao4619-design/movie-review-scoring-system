from pathlib import Path
import csv,json,hashlib
from collections import Counter
from PIL import Image,ImageOps,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'assets/posters';sources={x['name']:x for x in json.loads((O/'poster_sources.json').read_text(encoding='utf8'))}
sources.update({x['name']:x for x in json.loads((O/'current_poster_sources.json').read_text(encoding='utf8'))})
groups={};manifest=json.loads((R/'data/rebuild/manifest.json').read_text(encoding='utf8'))
for split in ['train','validation','new_test','test_reused']:
 p=R/f'data/rebuild/{split}.csv';assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['splits'][split]['sha256']
 with p.open(encoding='utf-8-sig',newline='') as f:counts=Counter(r['work_name'] for r in csv.DictReader(f))
 assert dict(counts)==manifest['splits'][split]['movies']
 groups[split]=[{'name':name,'count':n,**{'file':sources[name]['file'],'source_page':sources[name]['source_page'],'image_url':sources[name]['image_url']}} for name,n in sorted(counts.items())]
(O/'current_split_posters.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2),encoding='utf8')
with (O/'各集合电影评论条数.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['集合','电影','评论条数'])
 for split,items in groups.items():
  for item in items:w.writerow([split,item['name'],item['count']])
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
for split,items in groups.items():
 out=Image.new('RGB',(1800,((len(items)+8)//9)*350),'#f5f8fa');d=ImageDraw.Draw(out)
 for i,item in enumerate(items):
  im=Image.open(item['file']).convert('RGB');im.thumbnail((178,275));x=(i%9)*200+10;y=(i//9)*350;out.paste(im,(x+(178-im.width)//2,y));d.text((x,y+280),item['name'],font=font,fill='#102b3b');d.text((x,y+311),str(item['count'])+'条',font=font,fill='#087f75')
 out.save(O/f'当前_{split}_海报核对.jpg')
print('Verified all split counts and posters',sum(len(v) for v in groups.values()))
