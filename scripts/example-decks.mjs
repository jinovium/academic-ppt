/**
 * Recreate the local sample decks from one set of analytic curves.
 * Node from the bundled presentations runtime, RUNTIME_NODE_MODULES set.
 * node example-decks.mjs defense|proposal|talk WORKSPACE PRESENTATIONS_SKILL_DIR PYTHON
 * Writes a new build/ and out/ under a unique subdirectory, never the originals.
 */
import {fileURLToPath,pathToFileURL} from 'node:url';
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {createDefenseLayout, createTalkLayout, palette as c, pos, noLine} from './defense-layout.mjs';

const [scene,work,provider,pythonExecutable]=process.argv.slice(2);
if(!['defense','proposal','talk'].includes(scene)||!work||!provider||!pythonExecutable)
  throw Error('请指定场景 defense、proposal 或 talk，再给出输出目录、演示文稿技能目录和 Python 解释器路径。');
const skill=fileURLToPath(new URL('../',import.meta.url));
const tool=path.resolve(provider,'container_tools');
const {importRuntimeModule}=await import(pathToFileURL(path.join(tool,'runtime_helpers.mjs')));
const {PresentationFile,FileBlob}=await importRuntimeModule('@oai/artifact-tool');
await fs.mkdir(work,{recursive:true});
const workspaceDir=await fs.mkdtemp(path.join(path.resolve(work),scene+'-'));
for(const folder of ['build','out'])await fs.mkdir(path.join(workspaceDir,folder));
const proposal=scene==='proposal', talk=scene==='talk';
const meta={
  defense:{label:'学位答辩示例',title:'液面峰值的采样误差',sub:'简谐波与尖峰波的对照',chapters:['采样方案','误差分析','波形对照','主要结论'],total:6,tables:[2,3,5,6],charts:[2,3,4]},
  proposal:{label:'开题答辩示例',title:'液面峰值的采样方案研究',sub:'波峰宽度与采样误差的关系',chapters:['研究背景','研究内容','关键方法','前期基础','进度安排'],total:7,tables:[5,6,7],charts:[3,4,5,6]},
  talk:{label:'会议短讲示例',title:'波峰高度会低估多少？',sub:'等间隔采样的两个解析算例',total:4,tables:[],charts:[2,3,4]}
}[scene];
const {makeSpeakerNotesParagraphs,applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(tool+'/artifact_tool_utils.mjs'));
const slots=await import(pathToFileURL(tool+'/native_layout_slots.mjs'));
const coverPath=skill+'/assets/heu-cover.pptx', family='微软雅黑';
const p=await PresentationFile.importPptx(await FileBlob.load(coverPath));
const fontPolicy={basis:'reference',families:[family],referencePath:coverPath,referenceSha256:crypto.createHash("sha256").update(await fs.readFile(coverPath)).digest('hex')};
const cover=p.slides.items[0], coverTitle=meta.title;
const find=name=>cover.shapes.items.find(v=>v.name===name);
const title=find('文本框 14');
title.text.replace('学术报告题目',coverTitle);title.position=pos(70,286.56,1140,106.63);title.name='Title';
const sub=find('TextBox 10');sub.text.replace('哈尔滨工程大学',meta.sub);sub.name='Subtitle';
const left=find('TextBox 6');left.text=meta.label;left.position=pos(355,590,248,48);
const right=find('TextBox 7');right.text='解析算例，非实测数据';right.position=pos(606,590,360,48);
for(const box of [left,right])box.text.style={typeface:family,fontSize:'20pt',bold:true,alignment:'center',verticalAlignment:'middle',color:box===left?c.blue:c.gray,insets:0,wrap:'none'};
const chapters=meta.chapters;
const kit=talk?createTalkLayout(p,slots):createDefenseLayout(p,slots,chapters);
const {page,text,header,takeaway,footer,style,columns}=kit;
function notes(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
if(scene==='defense')notes(cover,['建议用时 12 秒。假设波形完全确定，只移动采样的起点，仪器读到的最高液面会相差多少？下面用两条解析曲线计算这项误差。'],['封面取自用户提供的《毕业论文哈工程专属PPT模板》第 1 页。内页数据为本例的解析构造。']);
const line=(fill,width=1,style='solid')=>({style,width,fill});
const r=x=>+x.toFixed(8);
const grid=(a,b,n)=>Array.from({length:n+1},(_,i)=>r(a+i*(b-a)/n));
const wave=(t,k=1)=>40*(Math.cos(Math.PI*(t-1))**k);
const err=(n,k=1)=>100*(1-Math.cos(Math.PI/n)**k);
const read=(n,k=1)=>40*(1-err(n,k)/100);
const val=(x,n=2)=>x.toFixed(n);
const pct=(n,k=1,d=2)=>val(err(n,k),d)+'%';
const point=(symbol,fill,size=9)=>({symbol,fill,size,line:line('#FFFFFF',1.15)});
const solid=(name,xx,fn,ink=c.blue,marks=false)=>({name,xValues:xx,values:xx.map(t=>r(fn(t))),smooth:false,line:line(ink,4),marker:marks?point('circle',ink,8):{symbol:'none'}});
const dots=(name,xx,k,ink=c.warm,sym='circle')=>({name,xValues:xx,values:xx.map(t=>r(wave(t,k))),smooth:false,line:{...noLine},marker:point(sym,ink,11)});
function xy(s,box,series,xx,yy,{legend=true,fs=18}={}){
  const base={typeface:family,fontSize:fs,fill:c.ink,bold:false};
  const ax=(v,y)=>({visible:true,min:v[0],max:v[1],majorUnit:v[2],position:y?'left':'bottom',
    title:{text:v[3],textStyle:{...base,bold:false}},textStyle:{...base},numberFormatCode:v[4]||'0',
    line:line('#8799A8',1.1),tickLabelPosition:'low',majorGridlines:y?line('#DBE4ED',1):null,minorGridlines:null});
  const ch=s.charts.add('scatter',{position:box,series,scatterOptions:{style:'lineWithMarkers',varyColors:false},
    hasLegend:legend,legend:{position:'top',overlay:false,textStyle:{...base},line:{...noLine}},
    xAxis:ax(xx,false),yAxis:ax(yy,true),chartFill:c.white,chartLine:{...noLine},plotAreaFill:c.white,plotAreaLine:{...noLine}});
  applyPresentationChartFont(ch,{fontFamily:family});return ch;
}
function table(s,box,widths,values,pt=17,hi=[]){
  const n=values.length,m=values[0].length;
  const tb=s.tables.add({...box,columnWidths:widths,rows:n,columns:m,values});
  tb.styleOptions={headerRow:false,firstColumn:false,lastColumn:false,totalRow:false,bandedRows:false,bandedColumns:false};
  tb.borders.assign(line('#CEDCE9',1));
  for(let i=0;i<n;i++){
    tb.rows[i].height=box.height/n;
    for(let j=0;j<m;j++){
      const cell=tb.getCell(i,j), accent=hi.includes(i+','+j);
      cell.fill=i===0?c.blue:accent?'#E2F1FF':i%2?'#F2F6FA':c.white;
      cell.margins={top:4,bottom:4,left:5,right:5};cell.anchor='center';
      cell.text.style=style(pt,i===0?c.white:accent?c.blue:c.ink,i===0||accent,'center',0);
    }
  }
  return tb;
}
function lead(s,txt){text(s,'试验条件',txt,pos(42,143,1196,42),17,{color:c.gray});}
function segment(s,top,label,body){
  text(s,'Panel heading',label,pos(42,top,166,50),18,{color:c.blue,bold:true});
  text(s,'研究说明',body,pos(210,top,1028,50),18);
}
const axisTime='时间 (s)',axisH='液面高度 (mm)';
const sourceA='解析构造。t 以秒计，θ = π(t − 1)，液面高度为 40 cos θ mm。以一个周期内离散样点的最大值估计正峰值，不插值。';
const sourceB='由最近样点与波峰的最大相位差 π/N 推得。最大相对低估为 1 − cos(π/N)，N 为每周期的等距样点数。';
const sourceC='两条构造曲线的液面高度分别为 40 cos θ 和 40(cos θ)⁹，单位 mm。θ = π(t − 1)，时间 t 以秒计。取 t = 0.1 + 0.2j，j 从 0 到 9。';
const diff=val(40-read(4),1);

const provenance=[];
if(proposal){
  const setupSource='拟议研究设计，用于开题版式演示。样点数、波形指数和 5% 限值均为本例选择。';
  const powerSource='解析示意。t 以秒计，θ = π(t − 1)。画出 40(cos θ)ᵏ mm 的峰顶，指数 k 为 1、3、9。各曲线以 1 s 为峰值时刻。';
  const phaseSource='解析示意。每周期 4 点，采样间隔 0.5 s。u 为起点相对对准波峰时的平移量，0 ≤ u ≤ 0.5 s。最近时间差为 min(u,0.5−u) 秒。';
  provenance.push(powerSource,phaseSource,powerSource,sourceB,phaseSource,sourceB);
  notes(cover,['建议用时 12 秒。这个开题关注一个测量问题。已知要记录液面的最高点，能否预先判断多长时间采一次才合适？'],['封面来自用户的哈工程模板。示例方案使用自拟解析波形。']);
  {
   const s=kit.agenda(['为什么同样的采样间隔会漏峰？','如何分开考察相位、波形和点数？','怎样检验最不利起点？','简谐波能给出什么基准？','如何复核结果并界定适用范围？'],'汇报提纲');
   notes(s,['建议用时 15 秒。先用两种波峰说明问题，再解释怎样分开三项因素。最后展示能复算的基准和下一步计划。'],['本次开题示例的研究问题和工作安排。']);
  }
  {
   const s=page(chapters[0],'同样的采样间隔，能同时捕捉宽峰和窄峰吗？');
   lead(s,'两条解析曲线的峰值均为 40 mm，周期均为 2 s。对余弦取九次方后，波峰明显变窄。');
   const a=solid('简谐波',grid(.5,1.5,100),t=>wave(t));
   const b=solid('尖峰波',grid(.5,1.5,100),t=>wave(t,9),c.warm); b.line=line(c.warm,3.6,'dashed');
   xy(s,pos(34,201,704,382),[a,b],[.5,1.5,.2,axisTime,'0.0'],[0,50,10,axisH],{fs:20});
   const x=772,w=466;
   for (const [i,lab,copy] of [[0,'测量对象','在一个完整周期内，取离散记录的最大值作为波峰高度估计。'],[1,'潜在偏差','采样时刻若错过峰顶，记录就会偏低。窄峰附近的高度变化尤其快。']]){
      const y=213+i*192;
      text(s,'Panel heading',lab,pos(x,y,w,44),18,{bold:true,color:c.blue,fill:c.tint,inset:{top:0,bottom:0,left:14,right:10}});
      text(s,'问题说明',copy,pos(x,y+51,w,113),17);
   }
   takeaway(s,'在给定的误差范围内，每个周期至少要采多少点？');
   footer(s,'解析示意　横轴为时间，纵轴为相对静水面的高度。两条曲线仅用来界定问题。');
   notes(s,['建议用时 35 秒。请先看左图的两条线。峰顶一样高，但离开峰顶后，橙色虚线下降得更快。','如果仪器开始记录的时刻不受控制，怎样选采样间隔，才能把误差限制在可接受的范围内？'],[powerSource,'本图仅显示 k = 1、9。']);
  }
  {
   const s=page(chapters[1],'分别考察采样起点、波峰宽度和每周期点数');
   lead(s,'拟固定周期和峰值，依次改变一个因素，用峰值的相对低估衡量采样误差。');
   const panels=columns([1,1,1],203,46,22);
   const plan=[['采样起点','固定每周期 4 点','样点离波峰最远有多久？'],['波峰宽度','比较三种解析波形','哪种波峰更容易漏测？'],['每周期点数','逐点增加采样密度','每周期至少要采多少点？']];
   panels.forEach(({left,width},i)=>{
      header(s,plan[i][0],panels[i]);
      text(s,'控制条件',plan[i][1],pos(left,259,width,41),16,{align:'center',color:c.gray});
      text(s,'子问题',plan[i][2],pos(left,538,width,43),16,{bold:true,align:'center',color:c.ink});
   });
   const fig=i=>pos(panels[i].left,306,panels[i].width,224);
   xy(s,fig(0),[solid('最近样点与波峰的时间差',grid(0,.5,20),u=>Math.min(u,.5-u))],[0,.5,.1,'起点平移 (s)','0.0'],[0,.3,.1,'时间差 (s)','0.0'],{legend:true,fs:18});
   const curves=[1,3,9].map((k,j)=>{
     const color=[c.blue,'#007992',c.warm][j];
     const series=solid('k = '+k,grid(.5,1.5,80),t=>wave(t,k),color);
     series.line=line(color,3.2,['solid','dashed','dotted'][j]);
     return series;
   });
   xy(s,fig(1),curves,[.5,1.5,.5,axisTime,'0.0'],[0,50,25,'高度 (mm)'],{legend:true,fs:18});
   xy(s,fig(2),[solid('简谐波的最大相对低估',grid(4,16,12),n=>err(n),c.blue,true)],[4,16,4,'点数 N'],[0,30,10,'低估 (%)'],{legend:true,fs:18});
   takeaway(s,'先找出最不利的采样起点，再比较不同波形达到 5% 误差限值所需的最少点数。');
   footer(s,'方案示意　左、右为简谐波的几何关系和解析上界。中图的 k 是余弦的幂指数，k 增大时波峰变窄。');
   notes(s,['建议用时 42 秒。第一幅图说明起点变化后，离波峰最近的样点有多远。第二幅图显示计划比较的三个峰形。最后一幅是用来检验程序的解析基准。','这三幅图解释变量选择，尚未进行实测。'],[phaseSource,powerSource,sourceB,setupSource]);
  }
  {
   const s=page(chapters[2],'用最不利起点检验采样方案');
   lead(s,'以简谐波每周期采 4 点为例，在一个采样间隔内移动起点，记录最近样点与波峰的时间差。');
   const cols=columns([55,45],206,45,28);
   header(s,'拟开展的对照试验',cols[0]);
   header(s,'简谐波的几何基准',cols[1]);
   const w=cols[0].width;
   const workflow=table(s,pos(cols[0].left,264,w,285),[141,279,w-420],[
      ['步骤','改变的条件','核查指标'],
      ['移动起点','在一个间隔内平移','最大时间差'],
      ['改变波形','指数取 1、3、9','峰值低估'],
      ['加密采样','每周期点数逐一递增','达标点数'],
      ['交叉核查','解析值与采样值对比','两者偏差']
   ],15.5);
   for(let j=0;j<3;j++){
     const cell=workflow.getCell(0,j); cell.fill='#DAEAF8';cell.text.style=style(15.5,c.blue,true,'center');
   }
   xy(s,pos(cols[1].left,264,cols[1].width,304),[
      solid('时间差',grid(0,.5,40),u=>Math.min(u,.5-u)),
      {name:'最大时间差',xValues:[.25],values:[.25],line:{...noLine},marker:point('circle',c.warm,12)}],
      [0,.5,.125,'起点平移 (s)','0.###'],[0,.3,.1,'最近样点的时间差 (s)','0.0'],{legend:false});
   takeaway(s,'采样间隔为 0.5 s 时，最大时间差是 0.25 s。离散检验必须包括波峰落在两点正中的情形。');
   footer(s,'研究设计　达标要求是所有起点的相对低估均不超过 5%。右图的橙点标出最大时间差。');
   notes(s,['建议用时 42 秒。起点刚好对准波峰时，时间差为零。向右平移到半个间隔时，两侧样点到峰顶的距离相等。','离散验证如果没有包含这个中点，可能低估最坏情况。拟先用解析结果核查这一点。'],[phaseSource,setupSource]);
  }
  {
   const s=page(chapters[3],'简谐波的解析上界可用于核查采样程序');
   lead(s,'若最近样点偏离波峰半个采样间隔，相位偏差就是 π/N。此时相对低估达到上界 1 − cos(π/N)。');
   const ref=solid('5% 限值',[4,16],()=>5,c.warm);ref.line=line(c.warm,3,'dashed');
   xy(s,pos(36,205,733,370),[solid('简谐波上界',grid(4,16,12),n=>err(n),c.blue,true),ref],[4,16,2,'每周期采样点数 N'],[0,30,5,'最大低估比例 (%)']);
   table(s,pos(798,216,440,158),[170,270],[['点数 N','最大低估比例'],['9',pct(9)],['10',pct(10)]],16,['2,0','2,1']);
   text(s,'Panel heading','下一步核查',pos(798,402,440,46),18,{color:c.blue,bold:true});
   text(s,'验证判据','将离散取样结果与这两个已知值逐项比较，再检验尖峰波。',pos(798,462,440,94),17);
   takeaway(s,'目前能确定简谐波的最小采样点数为 10。尖峰波需要单独求解，真实液面仍需独立验证。');
   footer(s,'解析基准　假设无噪声、等间隔、不插值。5% 为示例设定的允许误差。');
   notes(s,['建议用时 36 秒。前期能提供的依据是一条可以复算的解析曲线。九点和十点在百分之五限值的两侧，适合检验临界值。','这一页只讨论简谐波，不据此声称对尖峰和真实液面测量都有效。'],[sourceB,setupSource]);
  }
  {
   const s=page(chapters[4],'从简谐波基准出发，分四个阶段检验采样方案');
   lead(s,'拟先复算解析基准，再做波形对照。实测检验取决于能否获得时间分辨率足够的独立记录。');
   const plan=table(s,pos(42,208,1196,339),[266,142,142,142,142,362],[
     ['拟开展的工作','阶段一','阶段二','阶段三','阶段四','阶段成果'],
     ['核对简谐波基准','●','','','','临界点数复算表'],
     ['检验采样起点','●','●','','','最大误差与对应起点'],
     ['比较不同峰宽','','●','●','','各波形的最小达标点数'],
     ['复核临界工况','','','●','●','临界点相邻工况对照'],
     ['汇总误差和限制','','','','●','采样建议与适用范围']
   ],16);
   for(let i=1;i<6;i++)for(let j=1;j<=4;j++){
     const cell=plan.getCell(i,j);
     cell.text.style=style(16,c.blue,true,'center');
   }
   takeaway(s,'若拿不到独立记录，结论将限定在构造波形内，真实液面的采样要求留待验证。');
   footer(s,'拟定计划　圆点表示开展工作的阶段。阶段只表示先后关系，不代表实际日期或已经完成的进度。');
   notes(s,['建议用时 28 秒。先完成能复算的基准，再改变波形。对于临界工况，要同时保留刚达标和刚未达标的相邻点数。','最后归纳哪些波形适用，哪些条件还需要实测。请各位老师指正。'],[setupSource,'阶段划分为示例安排，没有使用任何个人的实际进度或项目日程。']);
  }
}else if(talk){
  const other='解析推导。若高度为 40(cos θ)ᵏ mm，k 为正奇数，峰值最大相对低估为 1 − (cos(π/N))ᵏ。N 逐个取整数，对照示例限值 0.05。';
  provenance.push(sourceA,sourceC,sourceC,other);
  const fewest=k=>Math.ceil(Math.PI/Math.acos(Math.pow(.95,1/k)));
  const limit=fewest(9);
  notes(cover,['建议用时 10 秒。同一台仪器，采样间隔完全一样，为什么一次读到四十毫米，另一次只能读到二十八毫米？'],['哈工程封面取自用户提供的原模板。报告使用构造波形演示读图与比较。']);
  {
   const s=page('采样起点晚了 0.25 s，读数就少了 '+diff+' mm');
   text(s,'采样条件','同一条简谐波，周期 2 s。两组都每隔 0.5 s 记录一次，取一个周期内的最大值。',pos(48,107,1184,53),19);
   xy(s,pos(42,179,1185,409),[solid('连续液面',grid(0,2,100),t=>wave(t)),
      dots('从 0 s 开始，峰值 40.00 mm',[0,.5,1,1.5],1,'#007992','diamond'),
      dots('从 0.25 s 开始，峰值 28.28 mm',[.25,.75,1.25,1.75],1)],
      [0,2,.25,axisTime,'0.00'],[-50,50,25,axisH],{fs:22});
   text(s,'读图判断','橙色样点落在峰顶两侧。采样间隔不变，峰值却低估了 '+pct(4,1,1)+'。',pos(48,598,1184,60),20,{bold:true});
   footer(s,'解析算例　液面高度为 40 cos θ mm。时间 t 以秒计，θ = π(t − 1)。');
   notes(s,['建议用时 32 秒。看蓝线的最高点。菱形采到了四十毫米，橙色的两个圆点刚好避开峰顶。','即使每秒记录的次数相同，起点也会改变结果。如果把每周期四点加密到十点，误差能不能控制到百分之五以内？'],[sourceA,'两组起始时刻分别为 0 s 和 0.25 s，后者的最高读数为 40 cos(π/4) mm。']);
  }
  {
   const s=page('每周期采 10 点，波峰变窄后误差从 4.9% 升至 36.3%');
   text(s,'比较条件','两种波形都在 1 s 达到 40 mm，最近的采样时刻都是 0.9 s 和 1.1 s。',pos(48,107,1184,53),19);
   const cols=columns([1,1],176,51,30);
   for(let i=0;i<2;i++){
     const k=i?9:1, a=cols[i];
     text(s,'Panel heading',i?'尖峰波　40 (cos θ)⁹':'简谐波　40 cos θ',a,19,{bold:true,align:'center'});
     xy(s,pos(a.left,234,a.width,330),[solid('连续液面',grid(.5,1.5,100),t=>wave(t,k)),
        dots('样点',[.5,.7,.9,1.1,1.3,1.5],k)],[.5,1.5,.2,axisTime,'0.0'],[0,50,10,axisH],{legend:false,fs:20});
     text(s,'实读峰值','最大读数 '+val(read(10,k))+' mm',pos(a.left,567,a.width,64),21,{color:c.blue,bold:true,align:'center'});
   }
   footer(s,'解析算例　蓝线为连续液面，橙点为离散样点。两图仅显示相同的半周期。时间 t 以秒计，θ = π(t − 1)。');
   notes(s,['建议用时 38 秒。两张图的坐标轴一致。十点在左边刚好够，在右边却会漏掉十四毫米以上。','两组采样时刻完全一样，只是右边的波峰更窄。因此要问的是，对这条更窄的波，每周期究竟需要多少点？'],[sourceC]);
  }
  {
   const s=page('要把低估控制在 5% 内，尖峰波每周期至少采 30 点');
   const nset=grid(8,36,28);
   const s1=solid('简谐波',nset,n=>err(n),c.blue,true);
   const s9=solid('尖峰波',nset,n=>err(n,9),'#007992');s9.line=line('#007992',4,'dashed');
   const threshold=solid('5% 限值',[8,36],()=>5,c.warm);threshold.line=line(c.warm,3,'dashed');
   xy(s,pos(38,135,784,451),[s1,s9,threshold],[8,36,2,'每周期采样点数 N'],[0,60,10,'最大低估比例 (%)'],{fs:20});
   const x=855,w=371;
   text(s,'Panel heading','每周期最少采样点数',pos(x,151,w,54),19,{color:c.ink,bold:true});
   text(s,'简谐波点数','简谐波　'+fewest(1)+' 点',pos(x,230,w,74),27,{bold:true,color:c.blue});
   text(s,'尖峰波点数','尖峰波　'+limit+' 点',pos(x,322,w,74),27,{bold:true,color:'#007992'});
   text(s,'临界值核查','尖峰波每周期采 '+(limit-1)+' 点，最大低估为 '+pct(limit-1,9)+'。增加到 '+limit+' 点后降至 '+pct(limit,9)+'。',pos(x,416,w,147),17);
   text(s,'建议','测量未知波形时，先加密采样，再改变起点，检查峰值读数是否稳定。',pos(48,593,1184,64),20,{bold:true});
   footer(s,'解析上界　仅适用于这两条无噪声构造波形、等间隔采样和不插值取最大值的情形。');
   notes(s,['建议用时 32 秒。橙色虚线是百分之五。看两条曲线什么时候第一次降到线下，同样的要求，简谐波要十点，尖峰波要三十点。','实际波形如果未知，应当用更密集的参考记录检查起点变化带来的误差。这里不把这两个数当成真实液面的通用标准。'],[other,'演示判据为 5%。对两条解析波形分别求最小整数，取上整后的结果为 10 和 '+limit+'。']);
  }
}else{
  provenance.push(sourceA,sourceB,sourceC,sourceC);
  {
   const s=page(chapters[0],'采样起点推迟 0.25 s，读到的峰值降低 '+diff+' mm');
   lead(s,'简谐波的周期为 2 s，峰值为 40 mm。两组都每隔 0.5 s 采一次，每周期取 4 个点。');
   xy(s,pos(35,202,714,373),[solid('简谐波',grid(0,2,100),t=>wave(t)),dots('从 0 s 开始',[0,0.5,1,1.5],1,'#007992','diamond'),dots('从 0.25 s 开始',[.25,.75,1.25,1.75],1)],[0,2,.5,axisTime,'0.0'],[-50,50,25,axisH]);
   table(s,pos(779,216,459,174),[136,165,158],[['起点 (s)','峰值 (mm)','低估比例'],['0','40.00','0.00%'],['0.25',val(read(4)),pct(4)]],15,['2,1','2,2']);
   text(s,'Panel heading','最近的采样点在哪里？',pos(779,408,459,45),18,{color:c.blue,bold:true});
   text(s,'读图说明','第一组在 1 s 采到波峰。第二组最近的两个样点在 0.75 s 和 1.25 s，各偏离波峰 0.25 s。',pos(779,458,459,112),17);
   takeaway(s,'波峰落在相邻两点正中时，这组采样读数比实际峰值低 '+pct(4,1,1)+'。');
   footer(s,'解析算例　曲线表示连续液面高度，符号表示离散样点。两组均取一个完整周期内的最大读数。');
   notes(s,['建议用时 38 秒。蓝线是一条周期为两秒的简谐波。先看菱形，第三个点正好落在波峰。','再看橙色圆点。起点晚了四分之一秒，两个点从波峰两边错过，只读到 28.28 毫米。','问题是，若无法保证起点，至少要采多少点？'],[sourceA,'第一组在 0、0.5、1、1.5 s 采样，第二组整体延后 0.25 s。低估比例以 40 mm 为分母。']);
  }
  {
   const s=page(chapters[1],'简谐波每周期至少采 10 点，才能保证低估不超过 5%');
   lead(s,'固定每周期的采样点数 N，让采样起点在一个采样间隔内移动，取低估比例的最大值。');
   const ref=solid('5% 限值',[4,16],()=>5,c.warm);ref.line=line(c.warm,3,'dashed');
   xy(s,pos(35,200,738,379),[solid('最大低估比例',grid(4,16,12),n=>err(n),c.blue,true),ref],[4,16,2,'每周期采样点数 N'],[0,30,5,'最大低估比例 (%)']);
   table(s,pos(798,216,440,214),[114,166,160],[['点数 N','最大低估','是否达标'],...([8,9,10].map(n=>[String(n),pct(n),err(n)<=5?'是':'否']))],15.5,['3,0','3,1','3,2']);
   text(s,'Panel heading','误差上界',pos(798,444,440,44),18,{color:c.blue,bold:true});
   text(s,'解析结果','1 − cos(π/N)',pos(798,492,440,67),27,{bold:true});
   takeaway(s,'每周期采 9 点时，最不利起点仍会低估 '+pct(9)+'。增加到 10 点后，上界降至 '+pct(10)+'。');
   footer(s,'解析算例　仅考虑等间隔采样引起的误差。离散样点直接取最大值，推导见第 6 页。');
   notes(s,['建议用时 38 秒。看横轴，每周期多取一个点，能错过波峰的时间就短一点。橙线是本例设定的百分之五限值。','重点看九点和十点。九点有可能达标，但无法对所有起点作保证。十点时曲线首次降到限值下。','下一步保持采样时刻不动，只改变波峰的形状。'],[sourceB,'5% 是本例的演示判据，不代表仪器规范或通用精度要求。']);
  }

  {
   const s=page(chapters[2],'每周期都采 10 点，尖峰波的峰值仍低估 '+pct(10,9,1));
   lead(s,'两条波形的周期和峰值相同。采样点都避开了 1 s 的波峰，最近的两个样点分别在 0.9 s 和 1.1 s。');
   const cols=columns([1,1],203,46,30);
   for(let i=0;i<2;i++){
      const k=i?9:1, slot=cols[i];
      header(s,i?'尖峰波　40 (cos θ)⁹':'简谐波　40 cos θ',slot);
      xy(s,pos(slot.left,259,slot.width,268),
        [solid('液面高度',grid(.5,1.5,100),t=>wave(t,k)),dots('采样点',[.5,.7,.9,1.1,1.3,1.5],k)],
        [.5,1.5,.2,axisTime,'0.0'],[0,50,10,axisH],{legend:false,fs:18});
      text(s,'峰值读数','采样峰值 '+val(read(10,k))+' mm　　低估 '+pct(10,k),pos(slot.left,532,slot.width,51),17.5,{bold:true,align:'center',color:c.ink});
   }
   takeaway(s,'右图的波峰更窄，样点偏离峰顶 0.1 s 就会漏掉 14.54 mm。简谐波的 10 点判据在这里失效。');
   footer(s,'解析算例　图中仅显示波峰附近的半个周期。蓝线为波形，橙点为样点。时间 t 以秒计，θ = π(t − 1)。');
   notes(s,['建议用时 44 秒。两幅图的坐标范围完全一样，橙色圆点的横坐标也一样。先比较左右蓝线顶部的宽度，再看两对最高的圆点。','右侧把余弦取九次方，峰顶变窄，离开峰顶同样的十分之一秒，读数就从左图的 38.04 毫米变成了右图的 25.46 毫米。','这是一个人为构造的反例，只用来检验十点判据能否跨波形使用。'],[sourceC,'峰值低估以同一真实峰值 40 mm 为分母，采样点按整个周期取最大值，图上只显示半周期。']);
  }
  {
   const s=page(chapters[3],'采样间隔要结合波峰宽度和允许误差来定');
   lead(s,'在相同的 40 mm 峰值下，比较两种波形在最不利采样起点的读数。');
   table(s,pos(42,207,1196,222),[255,197,252,235,257],[
    ['波形','每周期点数','采样峰值 (mm)','低估量 (mm)','相对低估'],
    ...[[1,4],[1,10],[9,10]].map(([k,n])=>[k===1?'简谐波':'尖峰波',String(n),val(read(n,k)),val(40-read(n,k)),pct(n,k)])],17,['2,4','3,4']);
   segment(s,455,'简谐波','每周期取 10 点即可满足 5% 限值。取 9 点时，最不利起点会超限。');
   segment(s,520,'尖峰波','每周期取 10 点时仍可能低估 '+pct(10,9)+'，需要更密的采样才能满足同一限值。');
   takeaway(s,'对于未知波形，建议先加密采样并改变采样起点，再检验峰值读数是否稳定。');
   footer(s,'解析算例　均匀采样、无噪声、不插值。表中数值由两条构造波形计算，未验证真实液面测量精度。');
   notes(s,['建议用时 25 秒。纵向对照最后一列。前两行只改变点数，后两行只改变波形。简谐波的保证来自已知函数。','如果测量对象的波形未知，我会先用更密的记录改变起点做对照，检查读数的稳定性。谢谢各位老师。','第 6 页供追问时调用。'],[sourceA,sourceC,'表格用未舍入值计算绝对和相对低估，再分别保留两位小数。']);
  }
  {
   const s=page('简谐波的误差上界','为什么每周期采 9 点还不够？',{backup:true});
   lead(s,'假设信号是周期为 T、振幅为 A 的无噪声简谐波。一个周期内均匀采 N 点，直接取最大读数。');
   const panels=columns([6,4],210,48,30);
   header(s,'最不利的采样相位',panels[0]);
   header(s,'满足 5% 限值的最小整数',panels[1]);
   const data=[
     ['时间偏差','最近的样点离波峰至多 T/(2N)。'],
     ['相位偏差','角频率为 2π/T，相位差至多 π/N。'],
     ['采样峰值','最不利时，采样峰值为 A cos(π/N)。'],
     ['相对低估','以 A 为分母，上界为 1 − cos(π/N)。']
   ];
   data.forEach(([name,content],i)=>{
     const y=281+72*i;
     text(s,'推导步骤',name,pos(51,y,135,54),17,{bold:true,color:c.blue});
     text(s,'关系式',content,pos(193,y,546,54),17);
   });
   const x=panels[1].left,w=panels[1].width;
   text(s,'误差判据','1 − cos(π/N) ≤ 0.05',pos(x,277,w,58),21,{align:'center'});
   text(s,'求解点数','N ≥ π / arccos(0.95) ≈ 9.893',pos(x,345,w,62),19,{bold:true,color:c.blue,align:'center'});
   table(s,pos(x,435,w,121),[w/2,w/2],[['N = 9','N = 10'],[pct(9),pct(10)]],17,['1,1']);
   takeaway(s,'9 点在某些起点可以达标。要对所有采样起点都满足 5% 限值，最小整数是 10。');
   footer(s,'解析推导　对应第 3 页。若改变波形、峰值估计方法或噪声假设，须重新计算误差。');
   notes(s,['建议用时 42 秒。第 3 页的备份。把相邻的两个样点放在波峰两侧。让波峰正好落在中点，就取到了最不利的位置。','余弦在零到 π 上单调递减，因此最大相位偏差给出最小的峰值读数。对限值取反余弦，再向上取整。'],[sourceB,'π/arccos(0.95) 约为 9.892897，按整数向上取整得到 10。']);
  }
}
const candidatePath=path.join(workspaceDir,'build','candidate.pptx'), out=scene+'.pptx', finalPath=path.join(workspaceDir,'out',out);
await (await PresentationFile.exportPptx(p)).save(candidatePath);
const chartparts=JSON.parse(execFileSync(pythonExecutable,['-c',String.raw`import json,sys,zipfile,re; print(json.dumps(sorted(x for x in zipfile.ZipFile(sys.argv[1]).namelist() if re.search(r"/charts/chart\d+[.]xml$",x))))`,candidatePath],{encoding:"utf8"}));
console.log("Draft chart parts",chartparts);
if(chartparts.length!==provenance.length)throw Error('检查原生图表数量');
const chartSources=Object.fromEntries(chartparts.map((part,i)=>[part,provenance[i]]));
// The built-in cover style validator flags every CJK title for manual review. Check the actual CJK runs too.
execFileSync(pythonExecutable,['-X','utf8','-c',"import zipfile, sys, xml.etree.ElementTree as E\ndef title(file):\n root=E.fromstring(zipfile.ZipFile(file).read(\"ppt/slides/slide1.xml\"))\n shape=next(sp for sp in root.findall('.//{*}sp') if sp.find('.//{*}cNvPr').get('id')=='15')\n runs=shape.findall('.//{*}r')\n style={(r.find('{*}rPr').get('sz'),r.find('{*}rPr').get('b'),r.find('.//{*}ea').get('typeface'),r.find('.//{*}schemeClr').get('val'),r.find('.//{*}lumMod').get('val')) for r in runs}\n return ''.join(r.findtext('{*}t') for r in runs),style\nsource=title(sys.argv[1])\nout=title(sys.argv[2])\nassert source[1]==out[1]=={('6000','1','微软雅黑','bg1','95000')},(source,out)\nassert out[0]==sys.argv[3],out\nprint('CJK title and style matched')",coverPath,candidatePath,coverTitle],{stdio:'inherit'});
const tableOwners=meta.tables;
const result=await finalizePresentation({
 workspaceDir,candidatePath,finalPath,pythonExecutable,
 integrityValidatorPath:path.join(tool,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(tool,'inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
 explicitTotalSlideCount:meta.total,sourceTemplatePath:coverPath,requiredNativeTableOwnerSlides:tableOwners,
 requiredNativeChartOwnerSlides:meta.charts,materializeLiteralChartWorkbooks:true,chartSources,fontPolicy,verifyArtifactToolImport:true,
 receiptPath:path.join(workspaceDir,'build',out+'.validation.json')
});
console.log(JSON.stringify({workspaceDir,finalPath}));
