from pathlib import Path
R=Path(__file__).resolve().parents[1]
s=(R/'scripts/build_three_round_review.mjs').read_text(encoding='utf8')
header=s[:s.index('let s=page(')].replace("B=R+'/.build/three_round_review'","B=R+'/.build/compact_review'")
body=r'''
function section(s,t,x){text(s,t,x,214,525,48,23,true,'#102B3B','Panel heading');}
function para(s,t,x,y,h=90){text(s,t,x,y,525,h,20);}
function smalltable(s,rows,top=268){const t=s.tables.add({rows:rows.length,columns:rows[0].length,left:655,top,width:555,height:rows.length===3?210:300,columnWidths:rows[0].length===4?[210,115,115,115]:[295,130,130],values:rows});t.borders.assign({fill:'#D5E3E9',width:1});rows.forEach((row,r)=>row.forEach((_,c)=>{const q=t.getCell(r,c);q.fill=r===0?'#102B3B':r%2?'#FFFFFF':'#EAF3F4';q.text.style={fontSize:'17pt',typeface:font,color:r===0?'#FFFFFF':'#183044',bold:r===0||c===0,alignment:c?'right':'left'};}));}
let s=page('一','评分倒挂：问题与原因','改好评论却降低分数，先检查语义方向',
'用户给出的两条评论仅把演员评价由欠佳改为优秀，但初版指数从50.43降到48.03。可能与字符覆盖范围、缺少单独的语言线索和标签主观差异有关。这些是诊断假设，未用消融确认因果。',
'data/reports/optimization_report.json；scripts/train_baseline.py');
section(s,'发现了什么问题',75);section(s,'可能是什么原因',655);
para(s,'原评论：剧情足够真诚，但演员表现力欠佳',75,285);text(s,'初版口碑指数 50.43',75,375,525,55,25,true,'#087F75');
para(s,'改好后：剧情足够真诚，演员表现力优秀',75,450);text(s,'初版口碑指数 48.03',75,540,525,55,25,true,'#087F75');
para(s,'只使用2至4字片段、30,000维特征，局部表达覆盖有限',655,285,100);para(s,'未单独表示局部否定、程度和分句变化',655,410);para(s,'用户星级与文字倾向存在差异',655,525);
s=page('一','评分倒挂：方法与结果','已修复给定样例，整体验证指标小幅改善',
'字符特征扩为一至五字、八万维，加入六个极性线索。比较有序模型与普通分类后，原验证集选中增强逻辑回归。用户欠佳评论指数56.34、优秀评论65.66。原验证MAE改善、F1提高，但已知样例是回归检查，不能代表所有改写。',
'data/reports/optimization_report.json，baseline_validation、selected、用户句对记录');
section(s,'采取了哪些更新方法',75);section(s,'更新后的结果',655);
para(s,'字符范围扩至1至5字，词表上限提高到80,000维',75,285);para(s,'增加6个极性特征，考虑局部否定、程度与分句',75,395);para(s,'验证集比较候选模型，保留已知语义方向检查',75,505);
smalltable(s,[['对比项','更新前','更新后'],['欠佳评论指数','50.43','56.34'],['优秀评论指数','48.03','65.66'],['验证MAE（星）','0.7616','0.7522'],['验证Macro-F1','0.3584','0.3687']]);
text(s,'结论：倒挂样例修复，不能据此声称所有改写都保持单调',75,625,1110,40,17);
s=page('二','电影低估：问题与原因','单条方向正确，仍不能保证整部电影均分准确',
'第一轮模型在美国队长3上预测6.92分，实际样本均分7.66；钢铁侠1预测7.06，实际7.94。训练均分约3.27星，而两部测试分别3.83和3.97星。向中间收缩和跨电影分布变化是可能原因，验证中也有高估，所以不能统一加分。',
'data/reports/bias_diagnosis.json；test_evaluations/20261129T224721_polarity_multiclass.json');
section(s,'发现了什么问题',75);section(s,'可能是什么原因',655);
text(s,'美国队长3',75,285,525,50,25,true);para(s,'实际7.66分，第一轮预测6.92分',75,350);text(s,'钢铁侠1',75,455,525,50,25,true);para(s,'实际7.94分，第一轮预测7.06分',75,520);
para(s,'训练集均分约3.27星，两部测试电影约3.83与3.97星',655,285,105);para(s,'陌生电影的预测容易向训练集平均水平收缩',655,410);para(s,'验证中同时存在低估和高估',655,525);
s=page('二','电影低估：方法与结果','有序模型与分组校准的收益仍然有限',
'第二轮增加有序岭回归，用训练电影五折折外预测学习概率修正。原验证集选择约60%原模型、15%有序分支、25%校准分支。两部电影只提高约0.02和0.03分，MAE略降但F1下降，促使第三轮扩充与重训。',
'data/reports/calibrated_ensemble_optimization.json；第二轮版本化测试记录');
section(s,'采取了哪些更新方法',75);section(s,'更新后的结果',655);
para(s,'增加有序岭回归，估计超过各星级的概率',75,285);para(s,'按训练电影做五折折外预测，学习概率修正',75,395);para(s,'验证选择约60%原模型、15%有序分支、25%校准分支',75,505,110);
smalltable(s,[['对比项','更新前','更新后'],['美国队长3／10','6.92','6.94'],['钢铁侠1／10','7.06','7.09'],['验证MAE（星）','0.7522','0.7505'],['验证Macro-F1','0.3687','0.3659']]);
text(s,'结论：低估仍明显，仅调原模型不足以解决问题',75,625,1110,40,17);
s=page('三','模型重建：问题与原因','前两轮效果有限，进一步检查数据与表达能力',
'第二轮后，两部电影仍低估0.71和0.85分，模型跨电影能力仍不足。旧训练只覆盖十部电影，局部字符特征难以利用整句语义，概率偏差还可能在作品均分中累积。同时网页百分指数和十分快速对比容易混淆，因此需要更清楚的展示。',
'data/reports/bias_diagnosis.json；第二轮评估记录；模型重建记录_2026-11-30.md');
section(s,'发现了什么问题',75);section(s,'可能是什么原因',655);
para(s,'第二轮后仍低估：美国队长3约0.71分，钢铁侠1约0.85分',75,285,110);para(s,'继续调整旧模型，改进幅度已经很小',75,420);para(s,'百分指数与10分制容易混读',75,535);
para(s,'旧训练集只覆盖10部电影，题材与表达范围有限',655,285,105);para(s,'局部字符关联难以充分利用整句语义',655,420);para(s,'单条预测偏差可能累积到作品均分',655,535);
s=page('三','模型重建：方法与结果','旧测试改善明显，新独立测试仍有退步项',
'第三轮使用46990条十八部电影微调与重训，验证选五部电影。最终75%重训统计分支加25%RoBERTa Tiny语义分支，并用2474条额外评论学习作品分布校准。两部旧测试平均绝对误差由0.78降为0.31分。校准后的作品分与原始单条均值分开，原始均值分别7.07和7.28。新增独立三部电影的单条MAE改善，F1下降，变形金刚4校准后5.51，实际6.26，存在退步。新旧验证范围不同，不混比其MAE。',
'data/rebuild/manifest.json；semantic_rebuild_selection.json；frozen_test_evaluation.json；semantic_independent_test.json');
section(s,'采取了哪些更新方法',75);section(s,'更新后的结果（10分制）',655);
para(s,'扩充到46,990条、18部训练电影，另设5部验证与3部新测试',75,280,100);para(s,'重训统计分支＋RoBERTa Tiny微调，采用75%＋25%组合',75,390,100);para(s,'额外2,474条评论学习作品校准，主显示改为10分制',75,500,100);
smalltable(s,[['旧测试电影','实际','重建前','重建后'],['美国队长3','7.66','6.94','7.32'],['钢铁侠1','7.94','7.09','7.66']]);
text(s,'两部平均绝对误差：0.78分降至0.31分',655,510,555,60,20,true,'#087F75');
text(s,'新独立测试：单条MAE 0.7349降至0.7092星，F1 0.4186降至0.4042',75,610,1135,35,17);
text(s,'未改善案例：变形金刚4校准后5.51分，实际6.26分',75,650,1135,35,17);
await fs.writeFile(O+'/三轮更新讲稿_精简版.md','# 三轮更新精简版讲稿\n\n封面加六页正文，每轮两页。\n'+script.map((x,i)=>`\n## 第${i+2}页 ${x.title}\n\n${x.cue}\n`).join(''));
await(await PresentationFile.exportPptx(p)).save(B+'/candidate.pptx');
for(let i=0;i<p.slides.items.length;i++){const a=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(B+`/renders/${i+1}.png`,new Uint8Array(await a.arrayBuffer()));}
console.log(await finalizePresentation({workspaceDir:R,candidatePath:B+'/candidate.pptx',finalPath:O+'/三轮模型更新_7页精简版.pptx',pythonExecutable:'C:/Users/王宇豪/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:S+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:S+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000',...[3,5,7].flatMap(n=>['--require-native-table-slide',String(n)])],requestedContentSlideCount:6,requiredNativeTableOwnerSlides:[3,5,7],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:B+'/validation.json'}));
'''
(R/'scripts/build_compact_review.mjs').write_text(header+body,encoding='utf8')
