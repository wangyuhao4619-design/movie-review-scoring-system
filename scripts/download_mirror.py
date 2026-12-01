import urllib.request,time,json,hashlib,zipfile
from pathlib import Path
from datetime import datetime,timezone
r=Path(__file__).resolve().parents[1]/'data/raw'
rev='8ec5cab010e5371fe1f8f5ff731286e15323fa75';url=f'https://huggingface.co/datasets/BerlinWang/DMSC/resolve/{rev}/DMSC.csv.zip'
p=r/'dmsc_mirror.zip';sha=hashlib.sha256();total=0
with urllib.request.urlopen(url,timeout=60) as resp,p.with_suffix('.zip.part').open('wb') as out:
 while chunk:=resp.read(1024*1024):
  total+=len(chunk)
  if total>200*1024*1024:raise RuntimeError('download exceeds bound')
  out.write(chunk);sha.update(chunk)
  if total%(20*1024*1024)<1024*1024:print('Mirror downloaded',total//1024//1024,'MiB',flush=True)
p.with_suffix('.zip.part').replace(p)
with zipfile.ZipFile(p) as z:entries=[{'name':x.filename,'bytes':x.file_size} for x in z.infolist()]
manifest={'dataset':'DMSC (Douban Movie Short Comments)','original_source_page':'https://www.kaggle.com/datasets/utmhikari/doubanmovieshortcomments','original_publisher_license_as_listed':'CC0: Public Domain','download_url':url,'mirror':'BerlinWang/DMSC','mirror_revision':rev,'mirror_license_as_listed':'apache-2.0','archive_filename':p.name,'archive_bytes':total,'archive_sha256':sha.hexdigest(),'downloaded_at_utc':datetime.now(timezone.utc).isoformat(),'entries':entries,'license_note':'Original Kaggle listing and mirror metadata differ. Both declarations are recorded; no independent rights audit has been performed.'}
(r/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(manifest,ensure_ascii=False,indent=2),flush=True)
