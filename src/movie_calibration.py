"""Regularized label-distribution estimation for a batch of movie reviews.

Inspired by BBSE (Lipton et al., ICML 2018). Requires approximate stability
of class-conditional prediction distributions; this assumption is not assured.
"""
import numpy as np

class MoviePriorEstimator:
 def __init__(self,confusion,prior,strength=.001,blend=1.,minimum=100):
  self.confusion=np.asarray(confusion,dtype=float);self.prior=np.asarray(prior,dtype=float)
  self.strength=strength;self.blend=blend;self.minimum=minimum
 def estimate(self,probabilities):
  from scipy.optimize import minimize
  p=np.asarray(probabilities,dtype=float);raw=float((p@np.arange(1,6)).mean())
  if len(p)<self.minimum:return {'applied':False,'expected_rating':raw,'reason':'insufficient_sample'}
  mean=p.mean(0);a=self.confusion;prior=self.prior;lam=self.strength
  def objective(q):return float(np.sum((a@q-mean)**2)+lam*np.sum((q-prior)**2))
  def gradient(q):return 2*a.T@(a@q-mean)+2*lam*(q-prior)
  opt=minimize(objective,prior,jac=gradient,method='SLSQP',bounds=[(0,1)]*5,constraints={'type':'eq','fun':lambda q:q.sum()-1,'jac':lambda q:np.ones(5)},options={'ftol':1e-12,'maxiter':150})
  if not opt.success:return {'applied':False,'expected_rating':raw,'reason':'estimation_failed'}
  q=opt.x;rating=(1-self.blend)*raw+self.blend*float(q@np.arange(1,6))
  return {'applied':True,'expected_rating':rating,'raw_expected_rating':raw,'estimated_star_distribution':q.tolist(),'prediction_distribution_residual':float(np.linalg.norm(a@q-mean)),'method':'regularized_soft_label_shift'}
