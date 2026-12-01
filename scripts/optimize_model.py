import sys,json,time,csv,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
import numpy as np,joblib
from sklearn.pipeline import Pipeline,FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error,f1_score
from src.features import PolarityFeatures,OrdinalLogistic
DEV=[('这部电影不好看','这部电影好看'),('不推荐这部电影','推荐这部电影'),('剧情一般，演技一般','剧情精彩，演技出色'),('剧情很差，演员表演很差','剧情很好，演员表演很好'),('没有感动到我','深深感动了我'),('剧情不错，但是演技太差','剧情不错，而且演技很好')]
HOLD=[('故事乏味，节奏拖沓','故事有趣，节奏紧凑'),('摄影粗糙，表演敷衍','摄影精良，表演精湛'),('演出让我非常失望','演出让我非常满意'),('既不精彩也不感人','既精彩也很感人'),('剧本不值得称赞','剧本值得称赞'),('镜头很美，但故事实在无聊','镜头很美，而且故事引人入胜'),('观感比较差，难以投入','观感很好，令人投入'),('全片都是漏洞，情节混乱','全片细腻流畅，情节动人')]
def load(name):
 p=R/'data/processed'/f'{name}.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 return [x['text'] for x in rows],np.array([int(x['user_rating']) for x in rows])
def evaluate(pipe,x,y):
 p=pipe.predict_proba(x);return {'mae':float(mean_absolute_error(y,p@np.arange(1,6))),'macro_f1':float(f1_score(y,p.argmax(1)+1,average='macro'))}
def pairs(pipe,data):
 result=[]
 for lo,hi in data:
  v=pipe.predict_proba([lo,hi])@np.arange(1,6);result.append({'lower':lo,'higher':hi,'lower_stars':float(v[0]),'higher_stars':float(v[1]),'correct_direction':bool(v[1]>v[0])})
 return result
xt,yt=load('train');xv,yv=load('validation');old=joblib.load(R/'models/20261129T142204Z_logreg_C2.joblib');oldpipe=old['pipeline'];base=evaluate(oldpipe,xv,yv);oldpairs=pairs(oldpipe,DEV);minimum=sum(x['correct_direction'] for x in oldpairs)
report={'previous_version':old['version'],'baseline_validation':base,'development_pairs_baseline':oldpairs,'candidates':[],'selection_rule':'Validation MAE improvement; development direction >= baseline; no test.csv loaded. Authored contrast cases are diagnostics, not natural test accuracy.'};best=None
for weight in [.5,1.,2.]:
 features=FeatureUnion([('char',TfidfVectorizer(analyzer='char',ngram_range=(1,5),max_features=80000,min_df=2,sublinear_tf=True)),('polarity',PolarityFeatures())],transformer_weights={'char':1.,'polarity':weight})
 a=features.fit_transform(xt,yt);b=features.transform(xv)
 for kind,clf in [('ordinal',OrdinalLogistic(C=2)),('multiclass',LogisticRegression(C=2,max_iter=400,tol=.001,random_state=20261103))]:
  clf.fit(a,yt);pipe=Pipeline([('features',features),('classifier',clf)]);v=evaluate(pipe,xv,yv);contrast=pairs(pipe,DEV);n=sum(x['correct_direction'] for x in contrast);entry={'kind':kind,'polarity_weight':weight,**v,'development_pairs_correct':n};report['candidates'].append(entry);print(entry,flush=True)
  if n>=minimum and v['mae']<base['mae'] and (best is None or v['mae']<best[0]):best=(v['mae'],pipe,entry,contrast)
if best is None:
 report['deployed']=False
else:
 _,pipe,entry,contrast=best;version=time.strftime('%Y%m%dT%H%M%S')+'_polarity_'+entry['kind'];metrics={**old['metrics'],'model_version':version,'selected_model':entry['kind']+'_char_polarity','evaluation_note':'Legacy test metrics below belong to previous model and are not new-model results. New model evaluated on validation + authored diagnostic holdout only.','new_validation':entry}
 # No inherited test numbers masquerade as new results.
 for k in ['five_star_mae','five_star_macro_f1','sentiment_macro_f1','classification_report','confusion_matrix','movie_mean_star_mae']:metrics.pop(k,None)
 metrics={k:metrics[k] for k in ['model_version','selected_model','new_validation','data_hashes','sklearn','python','evaluation_note']}
 bundle={'pipeline':pipe,'version':version,'data_version':old['data_version'],'metrics':metrics};joblib.dump(bundle,R/'models'/f'{version}.joblib');joblib.dump(bundle,R/'models/current.joblib');(R/'models/model_card.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8');report.update({'deployed':True,'new_version':version,'selected':entry,'development_pairs_new':contrast,'diagnostic_holdout_previous':pairs(oldpipe,HOLD),'diagnostic_holdout_new':pairs(pipe,HOLD)})
(R/'data/reports/optimization_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print('Deployed:',report['deployed'],flush=True)
