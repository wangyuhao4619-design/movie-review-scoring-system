import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from 'file:///C:/Users/王宇豪/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const R='D:/桌面/影视评论',B=R+'/.build/three_round_review',O=R+'/三轮更新独立汇报';
const S='C:/Users/王宇豪/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import('file:///'+S+'/container_tools/native_layout_slots.mjs');
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import('file:///'+S+'/container_tools/artifact_tool_utils.mjs');
await fs.mkdir(B+'/renders',{recursive:true});await fs.mkdir(O,{recursive:true});
const p=Presentation.create({slideSize:{width:1280,height:720}}),font='Microsoft YaHei';
const master=p.masters.add('Body master');addSlideNumber(master,{position:{left:1150,top:677,width:70,height:24},style:{fontSize:'11pt',typeface:font,color:'#708597'}});
const layout=p.layouts.add('Four step review');layout.setParentLayoutId(master.id);
const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:65,top:45,width:1150,height:72},style:{fontSize:'32pt',typeface:font,color:'#102B3B',bold:true}});
const subtitle=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:70,top:128,width:1130,height:64},style:{fontSize:'20pt',typeface:font,color:'#087F75'}});
function text(s,t,x,y,w,h,size=22,bold=false,color='#183044',name='Body'){const q=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});q.text=t;q.text.style={fontSize:size+'pt',typeface:font,color,bold};return q;}
const script=[];
function page(round,stage,lead,cue,source){const s=p.slides.add({layoutId:layout.id});s.background.fill='#F5F8FA';fillLayoutSlot(s,title,`第${round}次更新：${stage}`);fillLayoutSlot(s,subtitle,lead);s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:[source]});script.push({title:`第${round}次更新：${stage}`,cue});return s;}
function points(s,items){items.forEach((v,i)=>{text(s,String(i+1).padStart(2,'0'),75,236+i*116,65,55,24,true,'#087F75');text(s,v,160,232+i*116,1035,95,23);});}
function table(s,rows,widths,top=235,height=260){const t=s.tables.add({rows:rows.length,columns:rows[0].length,left:70,top,width:1140,height,columnWidths:widths,values:rows});t.borders.assign({fill:'#D5E3E9',width:1});rows.forEach((r,i)=>r.forEach((_,j)=>{const c=t.getCell(i,j);c.fill=i===0?'#102B3B':i%2?'#FFFFFF':'#EAF3F4';c.text.style={fontSize:'18pt',typeface:font,color:i===0?'#FFFFFF':'#183044',bold:i===0||j===0,alignment:j===0?'left':'right'};}));return t;}
const cover=p.slides.add();cover.background.fill='#102B3B';text(cover,'影视评论评分系统',75,155,1120,80,42,true,'#FFFFFF','Title');text(cover,'三轮模型更新复盘',78,260,1100,75,32,true,'#5ED7C3','Subtitle');text(cover,'发现问题　可能原因　更新方法　更新结果',80,390,1120,70,23,false,'#D4E3EA');text(cover,'2026年12月1日',80,590,1060,40,17,false,'#D4E3EA');cover.speakerNotes.text=makeSpeakerNotesParagraphs({cues:['本次只汇报三轮模型更新。每轮都按同样四步展开，重点说明为什么改、改了什么以及真实效果。前两轮使用初始数据，第三轮扩充数据后重训，比较数字时会明确各自范围。'],sources:['本项目三轮训练与评估记录，data/reports。']});
let s=page('一','发现问题','评价变好，预测分数反而下降','用户把“演员表现力欠佳”改成“优秀”，但初版口碑指数从50.43降到48.03。我们希望改善演员评价后评分提高，因此这对输入暴露了方向错误。表中为0至100口碑指数，不能与10分制混用。','data/reports/optimization_report.json，user_reported_pair_unseen_during_fit_and_selection.previous');
table(s,[['输入评论','初版口碑指数'],['剧情足够真诚，但演员表现力欠佳','50.43'],['剧情足够真诚，演员表现力优秀','48.03']],[890,250],245,240);text(s,'期望：评价改善后分数提高；实际：下降约2.39个指数点',75,540,1120,80,23,true,'#087F75');
s=page('一','可能原因','局部文本特征不足以稳定表达语义变化','初版主要依靠字符片段统计关联，面对转折、否定和评价词变化时可能失稳。用户星级标签与文字倾向也未必一致。这些是结合结构和错误样例提出的诊断，没有消融实验来确认各因素贡献。','scripts/train_baseline.py；data/reports/data_quality_report.json');
points(s,['原特征仅覆盖2至4字片段，词表上限30,000维','转折、否定和程度变化没有单独的语言特征','用户星级存在主观差异，相似评论也可能对应不同标签']);
s=page('一','更新方法','扩大字符覆盖，加入可学习的语言线索','我们把字符范围扩到一至五字、八万维，加入六个极性特征，包括局部否定和程度表达。比较普通分类和有序模型后，验证集选中了增强逻辑回归。没有为用户这句话硬编码加分。','scripts/optimize_model.py；src/features.py；data/reports/optimization_report.json');
points(s,['字符范围扩为1至5字，词表上限提高到80,000维','增加6个极性特征，考虑局部否定、程度与分句线索','比较有序评分与普通分类，以验证集和已知方向检查选型']);
s=page('一','更新结果','给定倒挂样例已修复，整体改善幅度较小','第一轮更新后，欠佳评论指数56.34，优秀评论65.66，方向恢复正确。同一原验证集上，MAE从0.7616降到0.7522星，Macro-F1从0.3584到0.3687。已知样例只能证明回归修复，不代表所有改写都单调。','data/reports/optimization_report.json；baseline_validation、selected、user_reported_pair_unseen_during_fit_and_selection');
table(s,[['指标','更新前','更新后'],['欠佳评论指数','50.43','56.34'],['优秀评论指数','48.03','65.66'],['原验证集MAE（星）','0.7616','0.7522'],['原验证集Macro-F1','0.3584','0.3687']],[620,260,260],220,330);text(s,'已知样例属于回归检查，不能当成未见影评的准确率',75,590,1110,50,20);
s=page('二','发现问题','单条方向修复后，两部电影的均分仍明显偏低','随后我们检查整部电影的评论汇总，发现美国队长3实际样本均分7.66，第一轮模型预测6.92；钢铁侠1实际7.94，预测7.06。单条例子方向正确，不等于电影整体评分准确。实际分来自相同评论的用户星级均值。','data/reports/test_evaluations/20261129T224721_polarity_multiclass.json');
table(s,[['电影','实际样本均分','第一次更新预测'],['美国队长3','7.66','6.92'],['钢铁侠1','7.94','7.06']],[500,320,320],245,240);text(s,'统一采用10分制；实际值不是当前平台全站官方评分',75,550,1120,60,21);
s=page('二','可能原因','预测向训练集平均水平收缩，跨电影分布存在差异','训练集均分约3.27星，而两部测试电影分别3.83和3.97星。模型遇到未训练电影时容易给出接近中间的分布。验证集同时出现低估与高估，所以统一加分不能解决问题。原因是统计诊断，不能当成已证明的因果结论。','data/reports/bias_diagnosis.json；版本化测试记录');
points(s,['训练集均分约3.27星，两部测试电影约3.83与3.97星','不熟悉的电影表达容易得到更接近中间水平的预测','验证集中既有低估也有高估，不能给所有评论固定加分']);
s=page('二','更新方法','尝试有序评分与按电影分组的概率校准','第二轮尝试降低预测偏差。增加有序岭回归分支，利用训练电影五折折外预测学习概率修正，再在原验证集选择组合权重。最终约60%原模型、15%有序分支、25%校准分支。没有用目标电影真实评分指定输出。','scripts/calibrate_grouped.py；scripts/optimize_calibrated_ensemble.py；data/reports/calibrated_ensemble_optimization.json');
points(s,['加入有序岭回归，学习超过各星级的累积概率','训练电影做五折折外预测，据此学习概率修正关系','验证选择约60%原模型、15%有序分支、25%校准分支']);
s=page('二','更新结果','均分仅小幅提高，验证F1略有下降','第二轮后美国队长3从6.92到6.94，钢铁侠1从7.06到7.09。原验证集MAE略降，但F1略降，低估仍明显。这一结果促使第三轮转向扩充数据和重新训练。旧测试已查看，只能作为版本对照。','data/reports/calibrated_ensemble_optimization.json；data/reports/test_evaluations/20261130T102907_calibrated_ordinal_ensemble.json');
table(s,[['同一范围对比','更新前','更新后'],['美国队长3（10分制）','6.92','6.94'],['钢铁侠1（10分制）','7.06','7.09'],['原验证集MAE（星）','0.7522','0.7505'],['原验证集Macro-F1','0.3687','0.3659']],[620,260,260],220,330);text(s,'结论：收益有限，尚未解决电影评分偏低',75,590,1120,50,23,true,'#087F75');
s=page('三','发现问题','继续微调旧模型的收益不足，需要重建方案','第二轮后，两部电影仍低估约0.71和0.85分。用户看到网页60多的指数也容易和7.94分直接比较，因此同时存在模型偏差和显示口径问题。指数60实际对应6.8分，不能直接乘除十。','第二轮版本化测试记录；src/core.py评分公式');
points(s,['第二轮后，两部电影仍分别低估约0.71和0.85分','原模型主要依靠局部片段，跨电影预测能力仍有限','百分口碑指数与10分制并列不清楚，容易造成误读']);
s=page('三','可能原因','电影覆盖和语义能力都可能限制评分','旧训练集只有十部电影，局部片段模型对新题材表达覆盖有限。主观星级与评论文字之间仍存在差异。单条概率平均还可能积累系统偏差。这些诊断支持扩充和重训，但不能保证复杂模型必然更好。','data/reports/data_quality_report.json；data/reports/bias_diagnosis.json；模型重建记录_2026-11-30.md');
points(s,['旧训练集只覆盖10部电影，题材和表达范围有限','局部字符关联难以充分利用整句语义','单条预测分布的偏差，可能在电影均分中持续累积']);
s=page('三','更新方法','扩充数据，重训两个分支，再验证作品校准','第三轮训练扩为46990条十八部电影。RoBERTa Tiny微调六轮，验证选择第五轮，统计分支也重新拟合。验证选中75%重训统计分支和25%语义分支。额外2474条未用于微调的评论用于作品分布校准，至少一百条才应用，保留原始均值。验证集扩为五部，新增三部独立测试。','data/rebuild/manifest.json；semantic_rebuild_training.json；semantic_rebuild_selection.json；src/movie_calibration.py');
points(s,['数据：46,990条训练评论、18部电影，另设5部验证与3部新测试','训练：重训统计分支＋中文RoBERTa Tiny微调，验证选择75%＋25%组合','汇总：额外2,474条评论学习作品分布校准，主显示改为10分制']);
s=page('三','更新结果','旧测试偏差明显降低，独立测试仍有退步项','美国队长3作品评分由6.94提高到7.32，钢铁侠1由7.09提高到7.66。两部平均绝对误差从0.78降到0.31分。这里新评分经过作品校准，原始单条平均分别7.07和7.28。新增三部独立测试的单条MAE改善，但F1下降，变形金刚4校准后5.51，实际6.26。不能把旧测试改善当成全面泛化。第三轮验证数据范围扩大，不应直接与第二轮原验证MAE比较。','data/reports/frozen_test_evaluation.json；semantic_independent_test.json；semantic_rebuild_selection.json');
table(s,[['旧测试电影','实际均分','重建前','重建后作品评分'],['美国队长3','7.66','6.94','7.32'],['钢铁侠1','7.94','7.09','7.66']],[400,240,230,270],225,220);
text(s,'旧两部平均绝对误差：0.78分降至0.31分',75,470,1120,50,24,true,'#087F75');
text(s,'新独立测试：单条MAE 0.7349降至0.7092星，F1 0.4186降至0.4042',75,535,1120,50,19);
text(s,'未改善案例：《变形金刚4》作品评分5.51，实际6.26，校准误差增加',75,595,1120,55,19);
await fs.writeFile(O+'/三轮更新讲稿.md','# 三轮模型更新独立汇报讲稿\n\n封面后每轮四页，按发现问题、可能原因、更新方法、更新结果展开。\n'+script.map((x,i)=>`\n## 第${i+2}页 ${x.title}\n\n${x.cue}\n`).join(''));
await(await PresentationFile.exportPptx(p)).save(B+'/candidate.pptx');
for(let i=0;i<p.slides.items.length;i++){const a=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(B+`/renders/${i+1}.png`,new Uint8Array(await a.arrayBuffer()));}
console.log(await finalizePresentation({workspaceDir:R,candidatePath:B+'/candidate.pptx',finalPath:O+'/三轮模型更新_独立汇报.pptx',pythonExecutable:'C:/Users/王宇豪/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:S+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:S+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000',...[2,5,6,9,13].flatMap(n=>['--require-native-table-slide',String(n)])],requestedContentSlideCount:12,requiredNativeTableOwnerSlides:[2,5,6,9,13],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:B+'/validation.json'}));
