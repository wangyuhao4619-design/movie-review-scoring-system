"""Recover complete CSV records from the already received ZIP prefix; no network."""
import struct,zlib,io,csv,hashlib,json,random
from pathlib import Path
from collections import defaultdict,Counter
R=Path(__file__).resolve().parents[1];raw=R/'data/raw';p=raw/'dmsc_kaggle.zip.part'
with p.open('rb') as f:
 hdr=f.read(30);sig,ver,flags,method,tm,dt,crc,cs,us,nl,el=struct.unpack('<IHHHHHIIIHH',hdr)
 assert sig==0x04034b50 and method==8
 name=f.read(nl).decode('utf8');f.read(el);assert name.endswith('DMSC.csv')
 dec=zlib.decompressobj(-15);out=io.BytesIO()
 while chunk:=f.read(1024*1024):out.write(dec.decompress(chunk))
# Incomplete ZIP has no central-directory/CRC verification. Validate retained row shape and discard final record.
out.seek(0);reader=csv.DictReader(io.TextIOWrapper(out,encoding='utf-8-sig',errors='ignore',newline=''))
cols=reader.fieldnames;assert {'Comment','Star','Movie_Name_CN'}.issubset(cols)
rng=random.Random(20261103);pools=defaultdict(list);counts=Counter();bad=0;previous=None;rowidx=0
for row in reader:
 if previous is not None:
  r=previous;wid=r.get('Movie_Name_CN','');counts[wid]+=1
  if None in r or any(r.get(k) is None for k in cols):bad+=1
  else:
   r.pop('Username',None);r['source_row_index']=rowidx-1
   a=pools[wid]
   if len(a)<3500:a.append(r)
   else:
    j=rng.randrange(counts[wid])
    if j<3500:a[j]=r
 previous=row;rowidx+=1
partial_movie=previous.get('Movie_Name_CN','') if previous else None
pools.pop(partial_movie,None)
rows=sorted([r for a in pools.values() for r in a],key=lambda r:r['source_row_index']);dest=raw/'dmsc_source_subset.csv';fields=[k for k in cols if k!='Username']+['source_row_index']
with dest.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
manifest={'dataset':'DMSC','original_source_page':'https://www.kaggle.com/datasets/utmhikari/doubanmovieshortcomments','download_url':'https://www.kaggle.com/api/v1/datasets/download/utmhikari/doubanmovieshortcomments','original_license_as_listed':'CC0: Public Domain','raw_subset_filename':dest.name,'raw_subset_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'received_archive_prefix_bytes':p.stat().st_size,'zip_member':name,'complete_source_records_observed':sum(counts.values()),'source_movies_observed':dict(counts),'source_total_rows_reported_by_mirror':2125056,'raw_sample_rows':len(rows),'sampling':'ZIP download prefix, discard last potentially incomplete record, validate row shape, reservoir up to 3500 rows per observed movie. Not a uniform sample of the whole source.','seed':20261103,'limitations':['Partial original archive; ZIP central directory and CRC not available, so archive integrity is not verified.','The original ordering limits covered movies and may bias coverage of the last movie.','UTF-8 incomplete tail ignored; final CSV record discarded.','User-star labels are unverified weak supervision; no manual review yet.'],'excluded_partial_last_movie':partial_movie,'retained_complete_movies':len(pools),'bad_shape_rows':bad,'privacy':'Username omitted from retained source subset.'}
(raw/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(manifest,ensure_ascii=False,indent=2))
