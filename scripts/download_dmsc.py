"""Download the public DMSC release without executing downloaded content."""
import urllib.request,json,hashlib,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];raw=ROOT/'data/raw';raw.mkdir(parents=True,exist_ok=True)
base='https://www.kaggle.com/api/v1/datasets/'
url=base+'download/utmhikari/doubanmovieshortcomments'
for name,u in [('kaggle_files.json',base+'list/utmhikari/doubanmovieshortcomments')]:
 with urllib.request.urlopen(u,timeout=60) as r:(raw/name).write_bytes(r.read())
path=raw/'dmsc_kaggle.zip'
if not path.exists():
 req=urllib.request.Request(url,headers={'User-Agent':'MovieReviewResearch/1.0'})
 with urllib.request.urlopen(req,timeout=60) as response, path.with_suffix('.zip.part').open('wb') as out:
  sha=hashlib.sha256();total=0;t=time.monotonic()
  while chunk:=response.read(1024*1024):
   total+=len(chunk)
   if total>250*1024*1024:raise RuntimeError('Archive exceeds 250 MiB bound')
   out.write(chunk);sha.update(chunk)
   if total%(10*1024*1024)<1024*1024:print(f'Downloaded {total//1024//1024} MiB',flush=True)
 path.with_suffix('.zip.part').replace(path)
else:total=path.stat().st_size;sha=hashlib.sha256(path.read_bytes())
import zipfile
with zipfile.ZipFile(path) as z:
 entries=[{'name':x.filename,'bytes':x.file_size} for x in z.infolist()]
 if not any(x['name'].endswith('DMSC.csv') for x in entries):raise RuntimeError('Expected DMSC.csv not present')
manifest={'dataset':'DMSC (Douban Movie Short Comments)','publisher':'utmhikari','source_page':'https://www.kaggle.com/datasets/utmhikari/doubanmovieshortcomments','download_url':url,'downloaded_at_utc':datetime.now(timezone.utc).isoformat(),'license_as_listed_by_publisher':'CC0: Public Domain','license_evidence_url':'https://www.kaggle.com/utmhikari/doubanmovieshortcomments/metadata','archive_bytes':total,'archive_sha256':sha.hexdigest(),'entries':entries}
(raw/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
