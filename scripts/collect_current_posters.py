"""Fetch actual film posters and retain per-image source metadata."""
from pathlib import Path
import urllib.request,json,time
R=Path(__file__).resolve().parents[1];O=R/'assets/posters';O.mkdir(exist_ok=True)
titles={'湄公河行动':'Operation_Mekong','后会无期':'The_Continent_(film)','寻龙诀':'Mojin:_The_Lost_Legend','长城':'The_Great_Wall_(2016_film)','左耳':'The_Left_Ear','小时代3':'Tiny_Times_3','釜山行':'Train_to_Busan','疯狂动物城':'Zootopia','七月与安生':'Soul_Mate_(2016_film)','复仇者联盟':'The_Avengers_(2012_film)','小时代1':'Tiny_Times','美人鱼':'The_Mermaid_(2016_film)','变形金刚4':'Transformers:_Age_of_Extinction','你的名字':'Your_Name'}
dest=O/'current_poster_sources.json';sources=json.loads(dest.read_text(encoding='utf8')) if dest.exists() else []
existing={v['name'] for v in sources}
for name,title in titles.items():
 if name in existing:continue
 try:
  url='https://en.wikipedia.org/api/rest_v1/page/summary/'+urllib.parse.quote(title,safe='')
  req=urllib.request.Request(url,headers={'User-Agent':'MovieReviewCourseProject/2.0 (educational presentation)'})
  with urllib.request.urlopen(req,timeout=20) as f:d=json.load(f)
  image=d.get('originalimage',d.get('thumbnail',{})).get('source')
  if not image:raise ValueError('No poster image in summary')
  path=O/(name+'_current'+Path(urllib.parse.urlparse(image).path).suffix)
  with urllib.request.urlopen(urllib.request.Request(image,headers={'User-Agent':'MovieReviewCourseProject/2.0'}),timeout=25) as f:path.write_bytes(f.read())
  sources.append({'name':name,'source_page':d['content_urls']['desktop']['page'],'image_url':image,'file':str(path),'description':d.get('description'),'title':d.get('title')})
  print('POSTER',name,path.stat().st_size,flush=True)
 except Exception as e:print('FAILED',name,str(e),flush=True)
 dest.write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf8');time.sleep(.5)
