import bootstrap
import json
import logging
from pathlib import Path
import streamlit as st
import pandas as pd
from src.presentation import score_band,comparison
from src.core import Analyzer,Store,analyze_batch,export_csv
st.set_page_config(page_title='影评口碑实验室',page_icon='🎬',layout='wide')
st.markdown("""<style>
.stApp {background:linear-gradient(140deg,#f3f7fa 0%,#ffffff 60%,#effaf7 100%);color:#183044}
[data-testid="stSidebar"] {background:#102b3b}
[data-testid="stSidebar"] * {color:#e2eef4}
h1,h2,h3 {letter-spacing:-.025em}
[data-testid="stMetric"] {background:white;padding:20px;border:1px solid #dae7ec;border-radius:14px}
.stButton button[kind="primary"] {background:#087f75;border-color:#087f75;border-radius:10px}
.score-hero {padding:26px 30px;background:#102b3b;color:#fff;border-radius:18px;margin:14px 0 22px}
.score-hero .value {font-size:52px;font-weight:750;line-height:1.25}
.score-hero .label {color:#b8d7df;font-size:15px}
.band-guide {padding:12px 0;color:#526d7a;font-size:14px}
</style>""",unsafe_allow_html=True)
st.caption('CINEMA SENTIMENT LAB  /  工程实践成果')
st.title('让每一句影评，都有迹可循')
st.caption('根据中文评论预测用户评价，汇总采样文本口碑。作品指数不代表作品绝对质量。')
@st.cache_resource
def analyzer(stamp):return Analyzer()
path=Path('models/current.joblib')
if not path.exists():st.info('模型尚未就绪，请先运行训练脚本。');st.stop()
try:a=analyzer(path.stat().st_mtime_ns)
except Exception as e:st.error(str(e));st.stop()
store=Store();st.sidebar.markdown('**当前模型**');st.sidebar.caption(a.version)
page=st.sidebar.radio('功能',['单条评论分析','改写对比实验室','批量分析','作品口碑与历史','实验结果'])
def show_score(r):
 emoji,label=score_band(r['text_index'])
 score_title='作品校准评分（10分制）' if r.get('movie_calibration') else '预测评分（10分制）'
 st.markdown(f'<div class="score-hero"><div class="label">{score_title} · {label}</div><div class="value">{emoji} {2*r["expected_rating"]:.2f}<span style="font-size:20px"> / 10</span></div><div class="label">预测星级 {r["expected_rating"]:.2f} / 5 · 文本口碑指数 {r["text_index"]:.1f} / 100 · 情感倾向 {r["sentiment"]}</div></div>',unsafe_allow_html=True)
 if r.get('movie_calibration'):st.caption(f"单条预测直接平均：{2*r['raw_expected_rating']:.2f}／10；作品评分根据整批评论的预测分布校准，单条评论结果保留原值。校准假设可能不适用于所有电影。")
 st.progress(min(1.,max(0.,r['text_index']/100)))
 st.caption('😞 0–<20　🙁 20–<40　😐 40–<60　🙂 60–<80　🤩 80–100。分段仅用于阅读，不改变预测。')
 st.caption('10分制评分＝星级×2；口碑指数＝(星级−1)×25。口碑指数60对应6.8／10，两个刻度不能直接乘除10。')

if page=='单条评论分析':
 st.subheader('读懂这条评论的评价倾向')
 text=st.text_area('输入中文影视短评',placeholder='剧情足够真诚，演员表现力优秀。',height=150,max_chars=5000)
 if 'semantic' in a.version:st.caption('中文语义模型使用最多128个词元；超长评论保留首尾窗口，长文细节可能未全部覆盖。')
 if st.button('分析评论',type='primary'):
  try:st.session_state['single_result']=a.predict([text])[0]
  except Exception as e:
   st.session_state.pop('single_result',None);logging.getLogger(__name__).exception('Single-review inference failed');st.error(str(e))
 r=st.session_state.get('single_result')
 if r and r['model_version']==a.version:
  show_score(r)
  left,right=st.columns([1.7,1])
  with left:
   st.write('五星预测分布');st.bar_chart(pd.DataFrame({'概率':[r[f'p{i}'] for i in range(1,6)]},index=['1星','2星','3星','4星','5星']))
  with right:
   st.write('如何理解结果');st.write('指数来自五星概率的期望值。接近分段边界的评论，细小改写可能改变显示档位。');st.caption('结果对应最近一次提交的文本，未提交的编辑不会改变结果。模型可能误判反讽和复杂语境。')
  st.caption('模型版本：'+r['model_version'])
elif page=='改写对比实验室':
 st.subheader('一次改写，评价发生了什么变化？')
 st.write('并排分析两段评论，核对模型是否响应你的表达变化。它是模型行为诊断工具，不是作品质量鉴定。')
 c1,c2=st.columns(2)
 with c1:before=st.text_area('修改前',value='剧情足够真诚，但演员表现力欠佳',height=150,max_chars=5000)
 with c2:after=st.text_area('修改后',value='剧情足够真诚，演员表现力优秀',height=150,max_chars=5000)
 expectation=st.selectbox('你希望改写传达的评价方向',['更积极','更消极','不预设方向'])
 if st.button('比较两条评论',type='primary'):
  try:
   first,second=a.predict([before,after]);st.session_state['comparison_result']=comparison(first,second,expectation)
  except Exception as e:st.session_state.pop('comparison_result',None);st.error(str(e))
 result=st.session_state.get('comparison_result')
 if result and result['model_version']==a.version:
  c1,c2=st.columns(2)
  with c1:st.caption('修改前');show_score(result['before'])
  with c2:st.caption('修改后');show_score(result['after'])
  c1,c2=st.columns(2);c1.metric('指数变化',f"{result['delta_index']:+.2f} 分");c2.metric('预测星级变化',f"{result['delta_stars']:+.2f} 星")
  if result['direction_mismatch']:st.warning('预测变化与你选择的方向相反，建议作为误判案例复核；系统不会强行改分来满足预期。')
  else:st.info('本次预测'+result['direction']+'。方向一致只能说明这个样例，不代表模型在所有改写上都可靠。')
  chart=pd.DataFrame({'修改前':[result['before'][f'p{i}'] for i in range(1,6)],'修改后':[result['after'][f'p{i}'] for i in range(1,6)]},index=['1星','2星','3星','4星','5星']);st.bar_chart(chart)
  st.download_button('下载本次对比记录',json.dumps(result,ensure_ascii=False,indent=2).encode('utf8'),'comparison.json','application/json')
elif page=='批量分析':
 st.write('上传UTF-8 CSV，必填列 work_id、text，可选 work_name、source、comment_time。上限10MB、10000行。')
 demo=Path('examples/reviews_demo.csv');st.download_button('下载导入示例',demo.read_bytes(),'reviews_demo.csv','text/csv')
 upload=st.file_uploader('选择评论文件',type=['csv']);note=st.text_input('批次来源及采样说明',placeholder='例如：DMSC本地实验样本，不代表当前平台口碑')
 if upload:
  try:st.dataframe(pd.read_csv(upload,encoding='utf-8-sig',nrows=5),hide_index=True)
  except Exception:st.warning('预览失败，提交后将进行严格字段校验。')
  if st.button('开始批量分析',type='primary'):
   bar=st.progress(0)
   try:
    bid,created=analyze_batch(a,store,upload.getvalue(),note,bar.progress);st.success(f"{'已完成' if created else '该文件及模型已分析，返回已有批次'}：{bid}");st.session_state['batch']=bid
   except Exception as e:st.error(f'未发布本次批次：{e}')
else:
 if page=='作品口碑与历史':
  batches=store.list()
  if not batches:st.info('暂无已完成批次，请先导入CSV。')
  else:
   ids=[x[0] for x in batches];bid=st.selectbox('选择批次',ids,index=ids.index(st.session_state['batch']) if st.session_state.get('batch') in ids else 0);data=store.get(bid);st.caption('模型：'+data['model_version']);st.json(data['stats']);table=pd.DataFrame(data['summaries']);st.dataframe(table,hide_index=True,width='stretch')
   if any(not x['sample_sufficient'] for x in data['summaries']):st.warning('部分作品少于30条有效评论，样本不足，不宜排名。')
   selected=st.selectbox('查看作品',list(table.work_id),format_func=lambda w:table.loc[table.work_id==w,'work_name'].iloc[0]);part=[r for r in data['rows'] if r['work_id']==selected];s=next(x for x in data['summaries'] if x['work_id']==selected);show_score({**s,'sentiment':max([('负面',s['negative']),('中性',s['neutral']),('正面',s['positive'])],key=lambda x:x[1])[0]});st.bar_chart(pd.DataFrame({'评论数':[s['negative'],s['neutral'],s['positive']]},index=['负面','中性','正面']));st.dataframe(pd.DataFrame(part)[['text','expected_rating','sentiment']],hide_index=True)
   st.download_button('导出逐条结果',export_csv(data['rows'],bid),f'{bid}_reviews.csv','text/csv');st.download_button('导出作品汇总',export_csv([{**r,'model_version':data['model_version']} for r in data['summaries']],bid),f'{bid}_movies.csv','text/csv')
 else:
  m=json.loads(Path('models/model_card.json').read_text(encoding='utf8'))
  if 'new_validation' in m:
   st.subheader('优化模型：验证集结果')
   v=m['new_validation'];c=st.columns(2);c[0].metric('验证集五星MAE',f"{v['mae']:.3f} 星");c[1].metric('验证集五星Macro-F1',f"{v['macro_f1']:.3f}")
   report_file='semantic_rebuild_training.json' if m['selected_model']=='semantic_roberta_tiny' else 'calibrated_ensemble_optimization.json' if m['selected_model']=='char_polarity_calibrated_ordinal_ensemble' else 'optimization_report.json'
   report=json.loads((Path('data/reports')/report_file).read_text(encoding='utf8'))
   if m['selected_model']=='semantic_roberta_tiny':
    st.caption(f"训练：{report['train_rows']:,}条／{report['train_movies']}部；验证：{report['validation_rows']:,}条／{report['validation_movies']}部。旧版验证指标使用的数据范围不同，请按同一范围比较。")
    selection=Path('data/reports/semantic_rebuild_selection.json')
    if selection.exists():
     chosen=json.loads(selection.read_text(encoding='utf8'))
     if chosen['model_version']==a.version:
      st.write('语义模型与统计特征的组合比较');st.dataframe(pd.DataFrame(chosen['review_candidates']),hide_index=True)
      if chosen.get('aggregation_calibration'):st.write('作品分布校准验证');st.dataframe(pd.DataFrame(chosen['movie_calibration_trials']),hide_index=True)
    with st.expander('查看中文模型微调过程'):st.dataframe(pd.DataFrame(report['epochs']),hide_index=True)
   else:st.dataframe(pd.DataFrame(report.get('candidates',[])),hide_index=True)
   if 'diagnostic_holdout_new' in report:
    st.write('人工构造的诊断句对（未作为训练样本，不代表真实影评测试准确率）')
    st.dataframe(pd.DataFrame(report['diagnostic_holdout_new']),hide_index=True)
   if 'pair_predictions' in report:
    st.caption('七组已知诊断句用于回归检查，全部方向正确；不作为未见数据泛化指标。')
   st.info('参数与组合权重使用训练集及验证集确定。下方旧测试集对照已被查看多次，需要新增独立电影检验泛化。')
  else:
   c=st.columns(3);c[0].metric('五星MAE',f"{m['five_star_mae']:.3f} 星");c[1].metric('五星Macro-F1',f"{m['five_star_macro_f1']:.3f}");c[2].metric('情感Macro-F1',f"{m['sentiment_macro_f1']:.3f}")
   st.dataframe(pd.DataFrame(m['validation_comparison']),hide_index=True)
   st.dataframe(pd.DataFrame(m['confusion_matrix'],index=range(1,6),columns=range(1,6)))
  evaluation=Path('data/reports/frozen_test_evaluation.json')
  if evaluation.exists():
   ev=json.loads(evaluation.read_text(encoding='utf8'))
   if ev['model_version']==a.version:
    st.subheader('测试电影：预测与实际样本评分')
    table=pd.DataFrame([{'电影':r['work_name'],'评论数':r['n'],'实际均分（10分制）':r['actual_ten_point'],'预测均分（10分制）':r['predicted_ten_point'],'偏差（预测减实际）':r['signed_error_ten_point']} for r in ev['movies']])
    st.dataframe(table,hide_index=True)
    st.caption(f"实际均分来自相同测试评论的用户星级，五星均分乘2，不是当前平台官方评分。单条测试MAE：{ev['review_star_mae']:.4f}星。")
  independent=Path('data/reports/semantic_independent_test.json')
  if independent.exists():
   it=json.loads(independent.read_text(encoding='utf8'))
   if it['model_version']==a.version:
    st.subheader('新电影独立测试')
    st.dataframe(pd.DataFrame(it['movie_comparison']),hide_index=True)
    st.caption('新电影未参与训练和验证选参；下表在模型选择完成后评估。标签来自用户星级，并非当前平台官方总评分。')
   st.caption(f"单条MAE：{it['previous_model']['mae']:.4f} → {it['new_model']['mae']:.4f}星；五星Macro-F1：{it['previous_model']['macro_f1']:.4f} → {it['new_model']['macro_f1']:.4f}。")
   worsened=[r['电影'] for r in it['movie_comparison'] if abs(r['新模型偏差'])>abs(r['新模型单条均值（10分制）']-r['实际样本均分（10分制）'])]
   if worsened:st.caption('本次作品校准增加了部分电影的误差：'+'、'.join(worsened)+'。原始均值保留作对照；本版本未根据这些测试结果重新选参。')
  st.warning('电影覆盖仍有限，人工复核尚未完成。概率和评分不能保证理解所有反讽、否定及混合评价。');st.json(m)
