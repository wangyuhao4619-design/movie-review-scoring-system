"""Presentation-only bands; no modification to model probabilities."""
import math
BANDS=[(20,'😞','明显偏低'),(40,'🙁','偏低'),(60,'😐','评价居中'),(80,'🙂','偏高'),(101,'🤩','明显偏高')]
def score_band(value):
 value=float(value)
 if not math.isfinite(value) or not 0<=value<=100:raise ValueError('指数必须介于0与100')
 for ceiling,emoji,label in BANDS:
  if value<ceiling:return emoji,label

def comparison(before,after,expectation):
 delta=after['text_index']-before['text_index'];direction='上升' if delta>.01 else '下降' if delta<-.01 else '基本不变'
 mismatch=(expectation=='更积极' and delta<-.01) or (expectation=='更消极' and delta>.01)
 return {'before':before,'after':after,'delta_index':delta,'delta_stars':after['expected_rating']-before['expected_rating'],'direction':direction,'expectation':expectation,'direction_mismatch':mismatch,'model_version':before['model_version']}
