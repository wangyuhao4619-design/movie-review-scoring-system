import sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import bootstrap
from streamlit.testing.v1 import AppTest
at=AppTest.from_file(str(R/'app.py'),default_timeout=30).run();assert not at.exception,at.exception
at.text_area[0].input('剧情精彩，但结尾比较仓促').run();at.button[0].click().run();assert not at.exception,at.exception;assert not at.error,at.error;assert len(at.markdown)>0
assert at.session_state['single_result']['expected_rating']>=1
at.sidebar.radio[0].set_value('改写对比实验室').run();at.button[0].click().run();assert not at.exception,at.exception;assert not at.error,at.error;assert len(at.metric)==2
for name in ['批量分析','作品口碑与历史','实验结果']:
 at.sidebar.radio[0].set_value(name).run();assert not at.exception,(name,at.exception)
print('Streamlit all five pages and single inference passed')
