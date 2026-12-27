/**
 * Content-led academic art direction for editable PowerPoint.
 * Adaptive plans use formal headers and pure white paper. Legacy callers may supply a custom frame.
 * Physical colour maps, comparison series and scientific data live with the content.
 * Frame coordinates are for 1280 × 720. Pass an explicit frame for another canvas.
 */
import {readFileSync} from 'node:fs';
import {HEU,rect,rows,columns} from './academic-layout.mjs';
import {
  HEADER_SPEC,headerProfiles,DEFAULT_HEADER_PROFILE,LOGO_PATH,HeaderFitError,
  headerProfile,resolveHeader,assertNoHeaderCollision
} from './header-profiles.mjs';
import {compositionCatalog,composeBody} from './compositions.mjs';
export {
  HEADER_SPEC,headerProfiles,DEFAULT_HEADER_PROFILE,LOGO_PATH,HeaderFitError,
  headerProfile,resolveHeader,assertNoHeaderCollision,compositionCatalog,composeBody
};

const none={style:'solid',width:0,fill:'none'};
const role=(font,pt,ink,bold=false)=>({font,pt,ink,bold});
const slot=(box,role,align='left',opts={})=>({box,role,align,...opts});
const blue=HEU.palette.primary;

// Default academic body directions share pure #FFFFFF paper and vary typography,
// reading order, alignment, table rules and chart styling. Legacy dark/warm aliases
// ('night', 'feature') remain opt-in only for reproducing older manuscripts.
export const directions={
  journal:{
    name:'期刊图版',paper:'#FFFFFF',rule:'#8999A8',accent:blue,
    roles:{
      title:role('华文中宋',26,'#121F2A',true),section:role('黑体',15,blue),
      prose:role('宋体',16.5,'#14222E'),label:role('黑体',16,'#121F2A'),
      caption:role('宋体',15,'#182839'),number:role('Times New Roman',16,'#162637'),
      tag:role('宋体',13,'#46596C'),folio:role('Times New Roman',15,blue,true),
      head:role('黑体',14.5,'#152739'),cell:role('宋体',15,'#152739'),
      formula:role('Cambria Math',19,'#121E29'),tick:role('Times New Roman',14,'#142435')
    },
    frame:{
      title:slot([172,8,936,51],'title','center'),section:slot([30,14,138,38],'section'),
      notice:slot([30,680,466,33],'tag'),page:slot([1168,680,82,33],'folio','right'),
      rules:[[30,64,1250,64,1.7,'#162B3E'],[30,68,1250,68,.7,'#162B3E'],[30,677,1250,677,.8,'#6E8291']],
      areas:{body:[30,79,1220,587]}
    },
    table:{header:'#FFFFFF',border:'three',rule:'#142536',accent:blue},
    chart:{grid:null,axis:'#374B61',axisWidth:1.3,lineWidth:2.6}
  },
  analytic:{
    name:'分析图解',paper:'#FFFFFF',rule:'#CBD6E2',accent:blue,
    roles:{
      title:role('微软雅黑',22,'#12202E',true),section:role('微软雅黑',13,blue,true),
      prose:role('微软雅黑',15.5,'#1C2E40'),label:role('微软雅黑',15,blue,true),
      caption:role('等线',14.5,'#2C4054'),number:role('Bahnschrift',15,'#142536'),
      tag:role('等线',12.5,'#55687A'),folio:role('Bahnschrift',14.5,blue,true),
      head:role('微软雅黑',14,blue,true),cell:role('等线',14.5,'#1C2E40'),
      formula:role('Cambria Math',18.5,'#12202E'),tick:role('Bahnschrift',13,'#2C4054')
    },
    frame:{
      title:slot([30,35,1004,39],'title'),section:slot([41,12,620,22],'section'),
      notice:slot([30,687,560,26],'tag'),page:slot([1180,687,72,26],'folio','right'),
      rules:[[30,80,1252,80,1.2,'#CBD5DF'],[30,80,102,80,2.2,blue],[30,684,1252,684,.75,'#D8E0E8']],
      areas:{visual:[30,92,690,586],argument:[742,92,510,586],body:[30,92,1222,586]}
    },
    table:{header:'#FFFFFF',border:'open',rule:'#004EA2',accent:'#B84C08'},
    chart:{grid:'#E4ECF3',axis:'#52677B',axisWidth:1.1,lineWidth:2.8}
  },
  editorial:{
    name:'专题要点',paper:'#FFFFFF',rule:'#C8D4E0',accent:'#B84C08',
    roles:{
      title:role('微软雅黑',22,'#12202E',true),section:role('微软雅黑',13,blue,true),
      prose:role('等线',15.5,'#1E2F40'),label:role('微软雅黑',15,blue,true),
      caption:role('等线',14.5,'#32465A'),number:role('Georgia',15,'#162A3E'),
      tag:role('等线',12.5,'#55687A'),folio:role('Georgia',14.5,blue,true),
      head:role('微软雅黑',14,'#162A3E',true),cell:role('等线',14.5,'#1E2F40'),
      formula:role('Cambria Math',18.5,'#153352'),tick:role('Georgia',13,'#32465A')
    },
    frame:{
      title:slot([30,35,1004,39],'title'),section:slot([41,12,620,22],'section'),
      notice:slot([30,687,560,26],'tag'),page:slot([1180,687,72,26],'folio','right'),
      rules:[[30,80,1252,80,1.2,'#CBD5DF'],[30,80,102,80,2.2,blue],[346,96,346,672,1.1,'#D2DCE6'],[30,684,1252,684,.75,'#D8E0E8']],
      areas:{aside:[30,96,298,578],body:[364,96,888,578]}
    },
    table:{header:'#FFFFFF',border:'three',rule:'#263C52',accent:'#B84C08'},
    chart:{grid:'#E6EDF4',style:'dotted',axis:'#54697C',axisWidth:1.1,lineWidth:2.6}
  },
  night:{
    name:'暗场图解',paper:'#071B32',rule:'#365169',accent:'#8FDDF6',
    roles:{
      title:role('微软雅黑',27,'#FFFFFF',true),section:role('等线',15,'#8FDDF6',true),
      prose:role('等线',16.5,'#F0F6FC'),label:role('微软雅黑',15.5,'#F5FAFF',true),
      caption:role('等线',15,'#D7E6F1'),number:role('Bahnschrift',15,'#F4F9FF'),
      tag:role('等线',13,'#BDD3E7'),folio:role('Bahnschrift',15,'#8FDDF6'),
      head:role('等线',15,'#CBE6FF',true),cell:role('等线',15,'#F3F9FF'),
      formula:role('Cambria Math',19,'#D0F4FF'),tick:role('Bahnschrift',13.5,'#DEEDFD')
    },
    frame:{
      title:slot([744,42,508,103],'title'),section:slot([745,10,382,32],'section'),
      notice:slot([742,677,433,31],'tag'),page:slot([1183,9,68,33],'folio','right'),
      areas:{visual:[24,18,688,680],argument:[744,156,508,512]}
    },
    table:{header:'#113758',stripe:'#0C2845',border:'tint',rule:'#27455F',accent:'#A0E6F6'},
    chart:{grid:'#294963',axis:'#7E9EB7',axisWidth:1,lineWidth:3.7}
  },
  feature:{
    name:'专题编辑',paper:'#FAF6ED',rule:'#BDB196',accent:'#98401D',
    roles:{
      title:role('微软雅黑',28,'#FFFFFF',true),section:role('等线',16,'#E1F1FF',true),
      prose:role('等线',16.5,'#292E32'),label:role('微软雅黑',16,'#123E6C',true),
      caption:role('等线',15,'#243649'),number:role('Georgia',15,'#1C354D'),
      tag:role('等线',13,'#E1F1FF'),folio:role('Georgia',16,'#F4EADC',true),
      head:role('微软雅黑',14,'#123E6C',true),cell:role('等线',15,'#172C38'),
      formula:role('Cambria Math',19,'#153D65'),tick:role('Georgia',13.5,'#273949')
    },
    frame:{
      fields:[[0,0,312,720,blue]],
      title:slot([23,70,274,142],'title'),section:slot([24,18,214,37],'section'),
      notice:slot([22,657,276,45],'tag'),page:slot([250,18,40,37],'folio','right'),
      areas:{aside:[24,224,264,410],body:[338,22,916,676]}
    },
    table:{header:'#EDDDC5',stripe:'#F4EDDF',border:'open',rule:'#B69F78',accent:'#98401D'},
    chart:{grid:'#C7B99D',style:'dotted',axis:'#62747D',axisWidth:1.2,lineWidth:3.1}
  }
};

const nonempty=(s,tag)=>{if(typeof s!=='string'||!s.trim())throw Error(tag+'不能为空');return s};
function merge(a={},b={}){
  const out={...a};
  for(const [k,v] of Object.entries(b)){
    if(v===undefined) continue;
    if(v===null)delete out[k];
    else if(Array.isArray(v))out[k]=structuredClone(v);
    else out[k]=v&&typeof v==='object'?merge(out[k],v):v;
  }
  return out;
}
// Default pure-white body directions (legacy 'night'/'feature' remain explicit opt-in only).
export const DEFAULT_PAPER='#FFFFFF';
export const defaultDirections=['journal','analytic','editorial'];
export const bodyDesigns=Object.fromEntries(Object.entries(directions).map(([k,v])=>[
  k,{name:v.name,paper:v.paper,rule:v.rule,accent:v.accent,tone:k==='night'?'dark':'light',
     roles:v.roles,table:v.table,chart:v.chart}
]));

export function design(base,patch={}){
  const spec=typeof base==='string'
    ?(Object.hasOwn(directions,base)?directions[base]:(Object.hasOwn(bodyDesigns,base)?bodyDesigns[base]:null))
    :base;
  if(!spec)throw Error('传入自定义设计，或明确选用起点');
  const v=merge(merge({},spec),patch);
  nonempty(v.name,'风格名称');nonempty(v.paper,'页面底色');
  if(!v.roles?.prose||!v.roles?.title)throw Error('须定义正文和题名的字体层次');
  if(v.header!==undefined&&v.header!==null)v.header=headerProfile(v.header);
  return v;
}

// Opt in for plain prose only. Do not rewrite equations, identifiers or quotations.
export function keepUnits(value,units=['mm²','mm','kN','kPa','m/s','ms']){
  if(!Array.isArray(units)||!units.length||units.some(s=>typeof s!=='string'||!s.trim()))throw Error('请给出单位名称');
  const names=[...units].sort((a,b)=>b.length-a.length).map(s=>s.replace(/[.*+?^$()|[\]{}\\]/g,'\\$&'));
  return value.replace(new RegExp('(\\d) (?=(?:'+names.join('|')+')(?![A-Za-z0-9²³/]))','gu'),'$1\u00a0');
}

export function createDesign(p,slots,input,{width=1280,height=720,logoImage=null}={}){
  if(![width,height].every(x=>Number.isFinite(x)&&x>0))throw Error('画布尺寸须为有限正数');
  const spec=design(input);
  const master=p.masters.add(spec.name);
  const layouts=new Map();
  let schoolLogo;
  const line=(fill,width=1,style='solid')=>({fill,width,style});
  function box(b){
    const r=Array.isArray(b)?rect(...b):b;
    if(!r||![r.left,r.top,r.width,r.height].every(Number.isFinite)||
       Math.min(r.left,r.top)<0||Math.min(r.width,r.height)<=0||
       r.left+r.width>width+.01||r.top+r.height>height+.01)throw Error('画布外或无效分区 '+JSON.stringify(b));
    return r;
  }
  function style(key='prose',opts={}){
    if(!spec.roles[key])throw Error('未定义的文字角色 '+key);
    const t={...spec.roles[key],...opts};
    if(!t.font||!t.ink||!Number.isFinite(t.pt)||t.pt<=0)throw Error('请给出有效字体、字号和字色 '+key);
    const pad=t.pad??0;
    return {typeface:t.font,fontSize:t.pt+'pt',bold:!!t.bold,italic:!!t.italic,color:t.ink,
      insets:typeof pad==='number'?{top:0,bottom:0,left:pad,right:pad}:pad,alignment:t.align??'left',
      verticalAlignment:t.vertical??'middle',autoFit:'none',wrap:'square',
      ...(t.leading===undefined?{}:{lineSpacing:t.leading})};
  }
  function text(scope,name,value,b,key='prose',opts={}){
    nonempty(value,name);
    const shape=scope.shapes.add({name,geometry:'textbox',position:box(b),fill:opts.fill??'none',line:{...none}});
    shape.text=value;shape.text.style=style(key,opts);
    for(const mark of opts.emphasis??[]){
      const i=value.indexOf(mark.word);
      if(i<0||!mark.word)throw Error('强调片段不在原文中 '+mark.word);
      const r=shape.text.getRange(i,mark.word.length);r.fill=mark.ink??spec.accent;r.bold=mark.bold??true;
    }
    return shape;
  }
  function rule(scope,x1,y1,x2,y2,weight=1,ink=spec.rule){
    if(!ink)throw Error('请给出分隔线色或设计中的 rule');
    if(![x1,y1,x2,y2,weight].every(Number.isFinite)||weight<=0||x1<0||x2>width||y1<0||y2>height||
       x2<x1||y2<y1||((x2===x1)===(y2===y1)))throw Error('分隔线须为有效平线或竖线');
    return scope.shapes.add({name:'版面分隔',geometry:'line',position:rect(x1,y1,x2-x1,y2-y1),
      line:line(ink,weight),fill:'none'});
  }
  function buildFormalFrame(hdr,change,hasFooter){
    const rules=[...(hdr.dashRule?[hdr.dashRule]:[]),...hdr.dividerRules,...(hdr.footerRule?[hdr.footerRule]:[])];
    const fields=[...(hdr.headerBand?[hdr.headerBand]:[]),...hdr.accentBlocks.map(b=>[...b,hdr.pal.accent])];
    const base={
      paper:change.paper??spec.paper,fields,rules,
      title:hdr.titleBox?{box:hdr.titleBox,role:'title',font:hdr.titleStyle.font,pt:hdr.titlePt,
        ink:hdr.pal.title,bold:hdr.titleStyle.bold,align:hdr.titleStyle.align,
        ...(hdr.titleLineSpacing?{leading:hdr.titleLineSpacing}:{})}:undefined,
      section:hdr.chapterBox?{box:hdr.chapterBox,role:'section',font:hdr.chapterStyle.font,
        pt:hdr.chapterPt??hdr.chapterStyle.pt,ink:hdr.pal.chapter,bold:hdr.chapterStyle.bold,align:hdr.chapterStyle.align,
        ...(hdr.chapterLineSpacing?{leading:hdr.chapterLineSpacing}:{})}:undefined,
      notice:hasFooter&&hdr.noticeBox?{box:hdr.noticeBox,role:'tag',ink:hdr.pal.footerText,align:'left'}:undefined,
      page:hasFooter&&hdr.pageBox?{box:hdr.pageBox,role:'folio',ink:hdr.pal.folio,align:'right'}:undefined,
      areas:{body:hdr.bodyArea}
    };
    const merged=merge(base,change);
    assertNoHeaderCollision(merged.areas,hdr);
    return merged;
  }
  // The frame carries recurring print features only. Page data stay native.
  function page({title,section,pageTitle,chapterLabel,titleKind='rubric',notice,header,headerVariant='auto',
      overflowPolicy='fallback',plan=null,composition=null,compositionOpts={},tone,hasFooter=true,frame:change={},name='正文',extra={},logo=logoImage}){
    // The authoring plan carries the selected relationship. Explicit arguments
    // override it, without leaking geometry options from a different layout.
    if(plan!==null){
      if(!plan||typeof plan!=='object'||!Object.hasOwn(compositionCatalog,plan.kind))
        throw Error('页面计划须指定有效的正文构图 kind');
      if(plan.options!==undefined&&(!plan.options||Array.isArray(plan.options)||typeof plan.options!=='object'))
        throw Error('页面计划 options 须为对象');
      if(header===null||tone==='dark'||spec.tone==='dark'||spec.paper.toUpperCase()!==DEFAULT_PAPER||
        (change.paper??DEFAULT_PAPER).toUpperCase()!==DEFAULT_PAPER||
        change.fields?.some(field=>field[4]?.toUpperCase()!==DEFAULT_PAPER))
        throw Error('自适应页面须保留正式页眉与纯白正文背景');
      logo??=(schoolLogo??=readFileSync(LOGO_PATH));
    }
    const realTitle=pageTitle??title??plan?.title, realSection=chapterLabel??section??plan?.chapter;
    const activeHeader=header===null?null:(header??spec.header??(plan?DEFAULT_HEADER_PROFILE:null));
    let resolved=null, f=null;
    if(activeHeader){
      const resolvedTone=tone??spec.tone??(spec.paper?.toUpperCase()==='#071B32'?'dark':'light');
      resolved=resolveHeader(activeHeader,{chapterLabel:realSection??'',pageTitle:realTitle??'',
        tone:resolvedTone,variant:headerVariant,hasFooter,overflowPolicy,canvas:{width,height}});
      f=buildFormalFrame(resolved,change,hasFooter);
    } else {
      f=merge(merge({},spec.frame),change);
    }
    if(['title','section','notice','areas','page','rules','fields','paper'].some(k=>Object.hasOwn(extra,k)))
      throw Error('额外占位符名称与版式字段重复');
    const fields={title:realTitle,section:realSection,notice,...extra};
    if(realTitle!==undefined&&realTitle!==null)nonempty(realTitle,'题名');
    const used=Object.keys(fields)
      .filter(k=>fields[k]!==undefined&&fields[k]!==null&&fields[k]!=='');
    if(used.some(k=>!f[k]?.box))throw Error('缺少对应的文字位置 '+used.filter(k=>!f[k]?.box).join(','));
    const areas=Object.fromEntries(Object.entries(f.areas??{}).map(([k,b])=>[k,box(b)]));
    // plan.area may reserve a separate common condition line. Keep the full
    // header-safe body for that line, and subdivide only the remaining area.
    const compositionArea=plan?.area?box(plan.area):areas.body;
    if(plan?.area){
      const a=compositionArea,b=areas.body;
      if(!b||a.left<b.left-.01||a.top<b.top-.01||
          a.left+a.width>b.left+b.width+.01||a.top+a.height>b.top+b.height+.01)
        throw Error('计划区域超出页眉下正文范围，请按实际页眉更新计划');
    }
    // New plans do not reserve a recurring summary. A requested comparison
    // table still owns its bottom row. The school folio is outside the body.
    const compose=(kind,opts={})=>{
      if(!plan)return composeBody(kind,compositionArea,opts);
      const hasTable=kind===plan.kind&&!!plan.table;
      const comparison=kind==='paired-comparison'&&(opts.summary??(hasTable||!!opts.tableWeights));
      const belowHero=kind==='hero-figure'&&hasTable&&
        (opts.heroShare===1||!(opts.rail??['auxChart','readout']).includes('readout'));
      const defaults={bottom:comparison||belowHero};
      if(plan.area)defaults.conditionHeight=0;
      return composeBody(kind,compositionArea,{...defaults,...opts});
    };
    const kind=composition??plan?.kind;
    const options=plan&&kind===plan.kind?{...plan.options,...compositionOpts}:compositionOpts;
    const skeleton=kind?compose(kind,options):null;
    const titleName=titleKind==='claim'?'结论标题/页题':'Title';
    const key=JSON.stringify([name,f,used,titleName,resolved?.logoPlate??null,!!logo]);
    if(!layouts.has(key)){
      const layout=p.layouts.add(spec.name+' · '+name+' '+(layouts.size+1));
      layout.setParentLayoutId(master.id);layout.background.fill=f.paper??spec.paper;
      // These are structural background regions on the layout, never fake figures.
      for(const [x,y,w,h,fill] of f.fields??[])layout.shapes.add({name:'背景分区',geometry:'rect',
        position:box([x,y,w,h]),fill,line:{...none}});
      if(resolved?.logoPlate){
        const [lx,ly,lw,lh,lfill,lbd]=resolved.logoPlate;
        layout.shapes.add({name:'页眉/校标底板',geometry:'roundRect',position:box([lx,ly,lw,lh]),
          fill:lfill,line:lbd?line(lbd,0.8):{...none}});
      }
      if(resolved&&logo&&layout.images?.add)
        layout.images.add({name:'页眉/校标',blob:logo,position:box(resolved.logoBox)});
      for(const a of f.rules??[])rule(layout,...a);
      const refs=new Map();
      used.forEach((k,i)=>{
        const info=f[k];
        refs.set(k,slots.defineLayoutSlot(layout,{name:k==='title'?titleName:(k==='section'?'页眉/章节':k),
          type:k==='title'?'title':'body',index:i,position:box(info.box),style:style(info.role,info)}));
      });
      if(f.page)slots.addSlideNumber(layout,{position:box(f.page.box),style:style(f.page.role,f.page)});
      layouts.set(key,{layout,refs});
    }
    const {layout,refs}=layouts.get(key),s=p.slides.add({layoutId:layout.id});
    for(const [k,slot] of refs)slots.fillLayoutSlot(s,slot,nonempty(fields[k],k));
    return {s,areas,body:areas.body,header:resolved,compositionArea,compose,skeleton};
  }
  function table(s,b,weights,data,options={}){
    const area=box(b), cfg={rule:spec.rule,...spec.table,...options};
    const n=data.length,m=weights.length;
    if(!n||!m||data.some(a=>a.length!==m||a.some(v=>v==null||!String(v).trim())))
      throw Error('核对表格数据与缺测说明');
    const heights=rows(area,cfg.heights??data.map(()=>1),0,{width,height});
    if(heights.length!==n)throw Error('行数与数据不对应');
    const tb=s.tables.add({...area,rows:n,columns:m,columnWidths:columns(area,weights,0,{width,height}).map(v=>v.width),
      values:data.map(a=>a.map(String))});
    tb.styleOptions={headerRow:false,firstColumn:false,lastColumn:false,totalRow:false,bandedRows:false,bandedColumns:false};
    const edge=cfg.border==='tint'?line(cfg.rule,.7):{...none};
    tb.borders.assign(edge);
    for(let i=0;i<n;i++){
      tb.rows[i].height=heights[i].height;
      for(let j=0;j<m;j++){
        const v=tb.getCell(i,j), hi=cfg.mark?.includes(i+','+j),value=data[i][j];
        const key=i===0?'head':cfg.numeric?.includes(j)?'number':'cell';
        v.fill=i===0?(cfg.header??cfg.paper??spec.paper):(i%2===0&&cfg.stripe?cfg.stripe:cfg.paper??spec.paper);
        v.anchor='center';v.margins={top:0,bottom:0,left:cfg.margin??3,right:cfg.margin??3};
        v.text.style=style(key,{align:cfg.align?.[j]??'center',...(cfg.pt?{pt:cfg.pt}:{}),
            ...(hi?{bold:true,ink:cfg.accent??spec.accent}:{}),...cfg.cellStyle?.(i,j,value)});
      }
    }
    if(cfg.border==='three'||cfg.border==='open'){
      const {left:x,width:w,top:y,height:h}=area;
      if(cfg.border==='three')rule(s,x,y,x+w,y,1.55,cfg.rule);
      rule(s,x,y+heights[0].height,x+w,y+heights[0].height,.9,cfg.rule);
      rule(s,x,y+h,x+w,y+h,cfg.border==='three'?1.55:1,cfg.rule);
    }
    return tb;
  }
  // Keep series identity external. Styling axes never changes ranges, data or units.
  function axes(x,y,override={}){
    const c={...spec.chart,...override},t=spec.roles.tick;
    const axis=(limits,vertical)=>{
      const [min,max,majorUnit,format='0']=limits;
      if(![min,max,majorUnit].every(Number.isFinite)||max<=min||majorUnit<=0)throw Error('坐标范围错误');
      return {min,max,majorUnit,visible:true,position:vertical?'left':'bottom',tickLabelPosition:'low',
        textStyle:{typeface:t.font,fontSize:(c.tickPt??t.pt)+'pt',fill:t.ink,bold:!!t.bold},
        numberFormatCode:format,line:line(c.axis,c.axisWidth),minorGridlines:null,
        majorGridlines:vertical&&c.grid?line(c.grid,.95,c.style):null};
    };
    return {xAxis:axis(x,false),yAxis:axis(y,true),hasLegend:c.legend??false,chartFill:c.paper??spec.paper,
      plotAreaFill:c.plot??c.paper??spec.paper,chartLine:{...none},plotAreaLine:{...none}};
  }
  const compose=(kind,bodyArea,opts={})=>composeBody(kind,box(bodyArea),opts);
  return {spec,master,page,text,style,rule,table,axes,box,compose};
}
