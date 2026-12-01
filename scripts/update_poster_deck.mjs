import fs from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {PresentationFile,FileBlob} from 'file:///C:/Users/王宇豪/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const R='D:/桌面/影视评论',O=R+'/阶段汇报_2026-11-30',B=R+'/.build/poster_update';await fs.mkdir(B+'/renders',{recursive:true});await fs.mkdir(B+'/final',{recursive:true});
const source=O+'/影视评论系统_三次更新完整汇报.pptx';await fs.copyFile(source,B+'/source.pptx');
const p=await PresentationFile.importPptx(await FileBlob.load(source));const g=JSON.parse(await fs.readFile(R+'/assets/posters/current_split_posters.json','utf8'));
const title=s=>s.shapes.items.map(x=>String(x.text)).find(x=>x&&!/^\d+ \/ \d+$/.test(x))||'';
const removed=p.slides.items.filter(s=>title(s).includes('14部电影')&&title(s).includes('海报'));if(removed.length!==2)throw Error('Expected original two poster slides; found '+removed.length);
const old=p.slides.items.map(s=>s.id),insertAt=old.indexOf(removed[0].id);for(const s of removed)p.slides.delete(s.id);const remaining=p.slides.items.map(s=>s.id),added=[];
function txt(s,t,x,y,w,h,size=27,color='#183044',bold=false){const o=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});o.text=t;o.text.style={typeface:'Microsoft YaHei',fontSize:size,color,bold};return o;}
function make(t,lead,items){const s=p.slides.add();s.background.fill='#F5F8FA';txt(s,t,60,38,1160,75,41,'#102B3B',true);txt(s,lead,66,125,1140,64,26,'#087F75');added.push(s.id);s.speakerNotes.text=lead+'。\n'+items.map(x=>`${x.name}：${x.count}条评论。`).join('')+'\n本页条数来自实际data/rebuild冻结CSV，已核对文件SHA-256与manifest。海报为作品标识，不进入模型训练。\n逐图来源：\n'+items.map(x=>x.name+' '+x.source_page+'\n图片：'+x.image_url).join('\n');return s;}
async function poster(s,item,x,y,w,h){const b=await fs.readFile(item.file);s.images.add({dataUrl:'data:image/'+(item.file.endsWith('.png')?'png':'jpeg')+';base64,'+b.toString('base64'),position:{left:x,top:y,width:w,height:h},fit:'contain'});}
let s=make('当前数据：训练、验证与测试分开','28部电影；训练与验证用于建模，测试只用于评估',[]);
const vals=[['集合','电影数量','评论条数'],['训练集','18部','46,990'],['验证集','5部','7,137'],['新增独立测试','3部','2,080'],['旧测试复用对照','2部','4,285']];const t=s.tables.add({rows:5,columns:3,left:70,top:220,width:1140,height:330,columnWidths:[600,240,300],values:vals});t.borders.assign({fill:'#D4E2E9',width:1});vals.forEach((r,i)=>r.forEach((_,j)=>{const c=t.getCell(i,j);c.fill=i===0?'#102B3B':i%2?'#FFFFFF':'#EAF3F4';c.text.style={typeface:'Microsoft YaHei',fontSize:28,bold:i===0,color:i===0?'#FFFFFF':'#183044'};}));txt(s,'旧测试与新增测试分别报告，不合并成同一项“独立测试”指标。',70,585,1140,60,26);
s.speakerNotes.text='当前训练集是18部、46990条，验证集5部、7137条。测试部分分两类：新增3部、2080条是真正未参与本轮训练选型的独立测试；原2部、4285条只作历史版本对照。总计28部60492条，不包含额外2474条校准评论。接下来逐页展示每部电影海报及具体评论数。新增校准评论仍来自训练电影，不应误算为新的独立电影。';
for(let page=0;page<3;page++){
 const items=g.train.slice(page*6,page*6+6),n=items.reduce((a,x)=>a+x.count,0);s=make(`训练集海报与评论数（${page+1}/3）`,`训练集共18部、46,990条；本页6部、${n.toLocaleString('en-US')}条`,items);
 for(let i=0;i<items.length;i++){const x=65+(i%3)*390,y=205+Math.floor(i/3)*225;await poster(s,items[i],x,y,138,195);txt(s,items[i].name,x+150,y+38,225,65,28,'#102B3B',true);txt(s,items[i].count.toLocaleString('en-US')+'条',x+150,y+114,225,55,32,'#087F75');}
}
s=make('验证集海报与评论数','5部电影、7,137条评论；用于选择模型与参数',g.validation);
for(let i=0;i<g.validation.length;i++){let x=65+i*232,item=g.validation[i];await poster(s,item,x,225,205,285);txt(s,item.name,x,530,215,46,26,'#102B3B',true);txt(s,item.count.toLocaleString('en-US')+'条',x,585,210,45,30,'#087F75');}
const test=[...g.new_test,...g.test_reused];s=make('测试集海报与评论数','新增独立测试与旧测试复用对照分别列示',test);
for(let i=0;i<test.length;i++){let x=65+i*232,item=test[i];txt(s,i<3?'新增独立测试':'旧测试复用对照',x,204,220,35,22,'#087F75',true);await poster(s,item,x,245,205,270);txt(s,item.name,x,530,220,46,26,'#102B3B',true);txt(s,item.count.toLocaleString('en-US')+'条',x,583,220,46,30,'#087F75');}
txt(s,'新增：3部／2,080条；旧对照：2部／4,285条。',70,638,1140,35,23);
p.slides.reorder([...remaining.slice(0,insertAt),...added,...remaining.slice(insertAt)]);
const captions={};for(let i=0;i<p.slides.items.length;i++){const slide=p.slides.items[i];let f=slide.shapes.items.find(o=>/^\d+\s*\/\s*\d+$/.test(String(o.text)));if(f)f.text=`${i+1} / ${p.slides.items.length}`;else txt(slide,`${i+1} / ${p.slides.items.length}`,1130,679,100,22,15,'#6E8797');if(added.includes(slide.id)){const png=await p.export({slide,format:'png',scale:1});await fs.writeFile(B+`/renders/${i+1}.png`,new Uint8Array(await png.arrayBuffer()));captions[i+1]=title(slide);}}
let speech='# 影视评论系统三次更新逐页讲稿\n\n本稿对应'+p.slides.items.length+'页PPT。海报页已按当前三个集合更新，测试部分分开独立测试与旧对照。\n';
for(let i=0;i<p.slides.items.length;i++){const slide=p.slides.items[i];let note=slide.speakerNotes.text.split('逐图来源：')[0].split('海报逐图出处：')[0].replace(/https?:\/\/\S+/g,'').trim();speech+=`\n## 第${i+1}页 ${title(slide)}\n\n${note}\n`;}
await fs.writeFile(O+'/三次更新逐页汇报稿.md',speech);await fs.writeFile(B+'/poster_pages.json',JSON.stringify(captions));
await(await PresentationFile.exportPptx(p)).save(B+'/candidate.pptx');
const skill='C:/Users/王宇豪/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';const {finalizePresentation}=await import('file:///'+skill+'/container_tools/artifact_tool_utils.mjs');
console.log(await finalizePresentation({workspaceDir:R,candidatePath:B+'/candidate.pptx',finalPath:B+'/final/ready.pptx',pythonExecutable:'C:/Users/王宇豪/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],fontPolicy:{basis:'reference',families:['Microsoft YaHei'],referencePath:source,referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},verifyArtifactToolImport:true,receiptPath:B+'/validation.json'}));
await fs.copyFile(B+'/final/ready.pptx',source);console.log('Updated original deck; poster pages',JSON.stringify(captions));
