"""Interpretable polarity cues; learned weights, not post-hoc score overrides."""
import re
import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin,ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.linear_model import Ridge
from sklearn.isotonic import isotonic_regression
from sklearn.utils.validation import check_is_fitted
POS=['好看','精彩','出色','优秀','喜欢','推荐','值得','感动','惊喜','紧凑','自然','流畅','细腻','震撼','有趣','动人','精湛','满意','精良','很棒','完美','很好','不错','良心','惊艳','引人入胜','扣人心弦']
NEG=['难看','无聊','糟糕','失望','拖沓','生硬','尴尬','烂','浪费','差劲','很差','太差','乏味','粗糙','敷衍','混乱','空洞','漏洞','恶心','劣质','崩坏','不知所云']
LEX=sorted([(w,1) for w in POS]+[(w,-1) for w in NEG],key=lambda x:-len(x[0]))
PATTERN=re.compile('|'.join(re.escape(w) for w,_ in LEX));SIGN=dict(LEX)
class PolarityFeatures(BaseEstimator,TransformerMixin):
 def fit(self,X,y=None):return self
 def transform(self,X):
  out=[]
  for text in X:
   counts=np.zeros(6)
   clauses=re.split(r'[，。！？；,!?;]|但是|不过|然而|而且|但',text)
   for j,clause in enumerate(clauses):
    for m in PATTERN.finditer(clause):
     prefix=clause[max(0,m.start()-5):m.start()];sign=SIGN[m.group()];degree=1.0
     # Common lexical exception: 不错 is positive as a whole.
     negs=re.findall(r'不是|并非|没有|不|没|未|无',prefix)
     if len(negs)%2:sign*=-1;degree=.8
     if re.search(r'非常|特别|极其|太|十分|超级|很',prefix):degree*=1.4
     if re.search(r'有点|略|稍|不太',prefix):degree*=.6
     w=degree*(1.3 if j==len(clauses)-1 and len(clauses)>1 else 1)
     counts[0 if sign>0 else 1]+=w
     if negs:counts[2 if sign>0 else 3]+=w
   counts[4]=counts[0]-counts[1];counts[5]=(counts[0]-counts[1])/max(1,counts[0]+counts[1]);out.append(np.clip(counts,-8,8))
  return np.asarray(out)
class OrdinalLogistic(ClassifierMixin,BaseEstimator):
 def __init__(self,C=2):self.C=C
 def fit(self,X,y):
  self.classes_=np.arange(1,6);self.heads_=[]
  for k in range(1,5):
   clf=LogisticRegression(C=self.C,max_iter=400,tol=.001,random_state=20261103);clf.fit(X,np.asarray(y)>k);self.heads_.append(clf)
  return self
 def predict_proba(self,X):
  q=np.column_stack([c.predict_proba(X)[:,1] for c in self.heads_]);q=np.minimum.accumulate(q,axis=1)
  return np.column_stack([1-q[:,0],q[:,:-1]-q[:,1:],q[:,-1]])
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(1)]

class TemperatureClassifier(ClassifierMixin,BaseEstimator):
 """Fixed validation-selected temperature; probabilities stay normalized."""
 def __init__(self,estimator,temperature=1.0):
  self.estimator=estimator;self.temperature=temperature
 def fit(self,X,y=None):raise RuntimeError('This wrapper requires an already fitted estimator.')
 def __sklearn_is_fitted__(self):
  check_is_fitted(self.estimator);return True
 @property
 def classes_(self):return self.estimator.classes_
 def predict_proba(self,X):
  p=self.estimator.predict_proba(X)
  z=np.log(np.maximum(p,1e-12))/self.temperature;z-=z.max(axis=1,keepdims=True)
  q=np.exp(z);return q/q.sum(axis=1,keepdims=True)
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(axis=1)]

class LogProbabilityCalibrator(ClassifierMixin,BaseEstimator):
 """Multiclass calibration learned on predictions for held-out train movies."""
 def __init__(self,estimator,calibrator,weight=1.0):
  self.estimator=estimator;self.calibrator=calibrator;self.weight=weight
 def fit(self,X,y=None):raise RuntimeError('Fit base and calibrator separately using grouped out-of-fold data.')
 def __sklearn_is_fitted__(self):
  check_is_fitted(self.estimator);check_is_fitted(self.calibrator);return True
 @property
 def classes_(self):return self.estimator.classes_
 def predict_proba(self,X):
  p=self.estimator.predict_proba(X)
  q=self.calibrator.predict_proba(np.log(np.maximum(p,1e-9)))
  return (1-self.weight)*p+self.weight*q
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(axis=1)]

class OrdinalRidgeClassifier(ClassifierMixin,BaseEstimator):
 """Squared-loss estimates of four cumulative star probabilities."""
 def __init__(self,alpha=1.0):self.alpha=alpha
 def fit(self,X,y):
  self.classes_=np.arange(1,6)
  targets=np.asarray(y)[:,None]>np.arange(1,5)[None,:]
  self.regressor_=Ridge(alpha=self.alpha,solver='lsqr',tol=1e-5).fit(X,targets.astype(float))
  return self
 def predict_proba(self,X):
  q=np.clip(self.regressor_.predict(X),0,1)
  bad=np.any(q[:,1:]>q[:,:-1],axis=1)
  for i in np.flatnonzero(bad):q[i]=isotonic_regression(q[i],increasing=False)
  return np.column_stack([1-q[:,0],q[:,:-1]-q[:,1:],q[:,-1]])
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(axis=1)]

class ProbabilityEnsemble(ClassifierMixin,BaseEstimator):
 def __init__(self,first,second,weight=.5):self.first=first;self.second=second;self.weight=weight
 def fit(self,X,y=None):raise RuntimeError('Fit ensemble components separately before constructing the ensemble.')
 def __sklearn_is_fitted__(self):
  check_is_fitted(self.first);check_is_fitted(self.second);return True
 @property
 def classes_(self):return self.first.classes_
 def predict_proba(self,X):return (1-self.weight)*self.first.predict_proba(X)+self.weight*self.second.predict_proba(X)
 def predict(self,X):return self.classes_[self.predict_proba(X).argmax(axis=1)]
