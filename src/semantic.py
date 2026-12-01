"""Locally fine-tuned Chinese Transformer rating model; no movie-name input."""
from pathlib import Path
import threading
import numpy as np
from sklearn.base import BaseEstimator,ClassifierMixin

_MODEL_INITIALIZATION_LOCK=threading.RLock()

def encode_reviews(tokenizer,texts,max_length=128):
 """Keep head and tail of long reviews, using the same policy in train/serve."""
 import torch
 raw=tokenizer(list(texts),add_special_tokens=False,truncation=False,
               return_attention_mask=False,return_token_type_ids=False)['input_ids']
 ids=np.zeros((len(raw),max_length),dtype=np.int64)
 masks=np.zeros_like(ids)
 for i,seq in enumerate(raw):
  if len(seq)>max_length-2:
   tail=(max_length-2)//4;seq=seq[:max_length-2-tail]+seq[-tail:]
  seq=[tokenizer.cls_token_id]+seq+[tokenizer.sep_token_id]
  ids[i,:len(seq)]=seq;masks[i,:len(seq)]=1
 return {'input_ids':torch.from_numpy(ids),'attention_mask':torch.from_numpy(masks)}

class SemanticRatingModel(ClassifierMixin,BaseEstimator):
 def __init__(self,model_dir,max_length=128,batch_size=64,temperature=1.0):
  self.model_dir=model_dir;self.max_length=max_length;self.batch_size=batch_size;self.temperature=temperature
  self.classes_=np.arange(1,6)
 def fit(self,X,y=None):raise RuntimeError('Train using scripts/train_semantic.py, then load the saved model.')
 def __sklearn_is_fitted__(self):return True
 def __getstate__(self):
  return {k:v for k,v in self.__dict__.items() if k not in ['_model','_tokenizer','_lock']}
 def _load(self):
  def ready():
   model=getattr(self,'_model',None)
   return model is not None and all(t.device.type=='cpu' for t in list(model.parameters())+list(model.buffers()))
  if ready():return
  # Publish only a fully materialized model. Transformers' low-memory loading
  # uses meta tensors/global initialization contexts; avoid that path in the
  # long-running, multi-session Streamlit process.
  with _MODEL_INITIALIZATION_LOCK:
   if ready():return
   import torch
   from transformers import BertConfig,BertForSequenceClassification,BertTokenizerFast
   from safetensors.torch import load_file
   root=Path(__file__).resolve().parents[1];directory=Path(self.model_dir)
   if not directory.is_absolute():directory=root/directory
   torch.set_num_threads(8)
   tokenizer=BertTokenizerFast.from_pretrained(str(directory),local_files_only=True)
   config=BertConfig.from_json_file(str(directory/'config.json'))
   with torch.device('cpu'):
    model=BertForSequenceClassification(config)
    state=load_file(str(directory/'model.safetensors'),device='cpu')
    model.load_state_dict(state,strict=True)
   if any(t.device.type!='cpu' for t in list(model.parameters())+list(model.buffers())):
    raise RuntimeError('Model weights were not fully materialized on CPU.')
   model.eval()
   self._lock=threading.RLock();self._tokenizer=tokenizer;self._model=model
 def predict_proba(self,X):
  import torch
  self._load();result=[]
  with self._lock,torch.inference_mode(),torch.device('cpu'):
   for start in range(0,len(X),self.batch_size):
    batch=encode_reviews(self._tokenizer,X[start:start+self.batch_size],self.max_length)
    length=int(batch['attention_mask'].sum(1).max())
    batch={k:v[:,:length] for k,v in batch.items()}
    result.append(torch.softmax(self._model(**batch).logits/self.temperature,dim=-1).cpu().numpy())
  return np.concatenate(result,axis=0).astype(float) if result else np.empty((0,5))
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(1)]
