"""Fine-tune a pretrained Chinese encoder; no test files read during selection."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import csv,json,time,random,hashlib,os,shutil
os.environ['TOKENIZERS_PARALLELISM']='false'
import numpy as np,torch,joblib
from transformers import BertForSequenceClassification,BertTokenizerFast,get_linear_schedule_with_warmup
from sklearn.metrics import mean_absolute_error,f1_score,log_loss
from src.semantic import encode_reviews,SemanticRatingModel
from src.core import normalize

SEED=20261130;EPOCHS=6;BATCH=64;LENGTH=128
random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED);torch.set_num_threads(8)
def load(split):
 p=R/f'data/rebuild/{split}.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 return [normalize(r['text']) for r in rows],np.array([int(r['user_rating']) for r in rows]),np.array([r['work_id'] for r in rows])
def measures(p,y,g):
 e=p@np.arange(1,6)
 return {'mae':float(mean_absolute_error(y,e)),'movie_mae':float(np.mean([abs(e[g==m].mean()-y[g==m].mean()) for m in set(g)])),'macro_f1':float(f1_score(y,p.argmax(1)+1,average='macro')),'bias':float((e-y).mean()),'log_loss':float(log_loss(y,p,labels=[1,2,3,4,5]))}

def main():
 started=time.monotonic();xt,yt,gt=load('train');xv,yv,gv=load('validation')
 source=R/'models/pretrained_chinese_tiny';out=R/'models/semantic_rebuild';out.mkdir(exist_ok=True)
 tok=BertTokenizerFast(vocab_file=str(source/'vocab.txt'),do_lower_case=True)
 model=BertForSequenceClassification.from_pretrained(str(source),num_labels=5,local_files_only=True)
 encoded=encode_reviews(tok,xt,LENGTH);ve=encode_reviews(tok,xv,LENGTH)
 targets=torch.from_numpy(yt-1).long()
 dataset=torch.utils.data.TensorDataset(encoded['input_ids'],encoded['attention_mask'],targets)
 # Equal movie contribution, natural star distribution within each movie.
 groups,counts=np.unique(gt,return_counts=True);sizes=dict(zip(groups,counts))
 weights=torch.tensor([1/sizes[g] for g in gt],dtype=torch.double)
 gen=torch.Generator().manual_seed(SEED)
 sampler=torch.utils.data.WeightedRandomSampler(weights,len(yt),replacement=True,generator=gen)
 loader=torch.utils.data.DataLoader(dataset,batch_size=BATCH,sampler=sampler,num_workers=0)
 opt=torch.optim.AdamW([{'params':model.bert.parameters(),'lr':2e-4},{'params':model.classifier.parameters(),'lr':5e-4}],weight_decay=.01)
 total=EPOCHS*len(loader);scheduler=get_linear_schedule_with_warmup(opt,num_warmup_steps=int(total*.05),num_training_steps=total)
 known=[('剧情足够真诚，但演员表现力欠佳','剧情足够真诚，演员表现力优秀'),('不推荐这部电影','推荐这部电影'),('这部电影不好看','这部电影好看')]
 pe=encode_reviews(tok,[normalize(t) for pair in known for t in pair],LENGTH)
 def infer(e):
  ps=[];model.eval()
  with torch.inference_mode():
   for j in range(0,len(e['input_ids']),128):
    b={k:v[j:j+128] for k,v in e.items()};length=int(b['attention_mask'].sum(1).max());b={k:v[:,:length] for k,v in b.items()}
    ps.append(torch.softmax(model(**b).logits,dim=-1).cpu().numpy())
  return np.concatenate(ps)
 old=joblib.load(R/'models/current.joblib')
 baseline=measures(old['pipeline'].predict_proba(xv),yv,gv)
 report={'seed':SEED,'architecture':'Chinese pretrained RoBERTa Tiny (BERT encoder) fine-tuned for five stars','source':json.loads((source/'source_manifest.json').read_text(encoding='utf8')),'train_rows':len(yt),'train_movies':len(set(gt)),'validation_rows':len(yv),'validation_movies':len(set(gv)),'baseline_version':old['version'],'baseline_validation_expanded':baseline,'hyperparameters':{'epochs_max':EPOCHS,'batch_size':BATCH,'max_tokens':LENGTH,'encoder_lr':2e-4,'head_lr':5e-4,'loss':'CrossEntropy + 0.25 * squared error of expected stars','sampling':'Equal expected contribution per training movie, natural within-movie labels','long_text':'First 95 and last 31 content tokens when over 126, plus CLS/SEP'},'protocol':'No test files read. Checkpoint selected on expanded validation MAE + 0.25 movie MAE, subject to 3 known direction checks. Diagnostics are regression checks, not independent accuracy.','epochs':[]}
 best=None
 for epoch in range(EPOCHS):
  model.train();running=0.;es=time.monotonic()
  for step,(ids,mask,y) in enumerate(loader):
   length=int(mask.sum(1).max());opt.zero_grad(set_to_none=True)
   logits=model(input_ids=ids[:,:length],attention_mask=mask[:,:length]).logits
   probs=torch.softmax(logits,dim=-1);expected=probs@torch.arange(1,6,dtype=torch.float32)
   loss=torch.nn.functional.cross_entropy(logits,y)+.25*torch.nn.functional.mse_loss(expected,y.float()+1)
   loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step();scheduler.step();running+=loss.item()
   if (step+1)%150==0:print(json.dumps({'epoch':epoch+1,'batch':step+1,'batches':len(loader),'loss':running/(step+1),'seconds':round(time.monotonic()-es)}),flush=True)
  p=infer(ve);metrics=measures(p,yv,gv);pairs=(infer(pe)@np.arange(1,6)).reshape(-1,2);correct=int(np.sum(pairs[:,1]>pairs[:,0]));entry={'epoch':epoch+1,**metrics,'known_directions':correct,'pair_stars':pairs.tolist(),'elapsed_seconds':time.monotonic()-started};report['epochs'].append(entry)
  value=metrics['mae']+.25*metrics['movie_mae'];print('VALIDATION',json.dumps(entry),flush=True)
  # Keep a fallback checkpoint even if not all diagnostic directions are met.
  eligible=correct==len(known)
  if best is None or (eligible and not best[2]) or (eligible==best[2] and value<best[0]):
   best=(value,epoch+1,eligible);model.save_pretrained(str(out),safe_serialization=True);tok.save_pretrained(str(out));report['selected']=entry
  (R/'data/reports/semantic_rebuild_training.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
  if best and epoch+1-best[1]>=2 and epoch>=3:break
 manifest=json.loads((R/'data/rebuild/manifest.json').read_text(encoding='utf8'))
 version=time.strftime('%Y%m%dT%H%M%S')+'_semantic_roberta_tiny'
 immutable=R/'models/semantic_versions'/version;shutil.copytree(out,immutable)
 card={'model_version':version,'selected_model':'semantic_roberta_tiny','new_validation':report['selected'],'data_hashes':{**{s:d['sha256'] for s,d in manifest['splits'].items()},'test':old['metrics']['data_hashes']['test']},'pretrained_source':report['source']['source_page'],'pretrained_revision':report['source']['revision'],'data_version':manifest['splits']['train']['sha256'][:12],'evaluation_note':report['protocol'],'weight_sha256':hashlib.sha256((immutable/'model.safetensors').read_bytes()).hexdigest()}
 bundle={'pipeline':SemanticRatingModel('models/semantic_versions/'+version,max_length=LENGTH),'version':version,'data_version':card['data_version'],'metrics':card}
 joblib.dump(bundle,R/f'models/{version}.joblib');report['candidate_version']=version;report['deployed']=False;report['elapsed_seconds']=time.monotonic()-started
 (R/'data/reports/semantic_rebuild_training.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('TRAINING COMPLETE',version,'selected epoch',best[1],flush=True)

if __name__=='__main__':main()
