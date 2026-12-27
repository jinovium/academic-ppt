/**
 * Nine distinct spatial composition skeletons on pure white (#FFFFFF).
 * Decoupled from headerProfile and typography: each composition returns concrete
 * named regions with distinct visual hierarchy, cross-column spans and reading order.
 */
import {rect,rows,columns} from './academic-layout.mjs';

const box=(l,t,w,h)=>rect(Math.round(l*10)/10,Math.round(t*10)/10,Math.round(w*10)/10,Math.round(h*10)/10);

export const compositionCatalog={
  'hero-figure':{name:'主图统领',reading:'大主图识现象 → 右侧窄栏查曲线与读数 → 对照机理分析与边界'},
  'condition-matrix':{name:'多工况矩阵',reading:'顶行读共用条件 → 左全高矩阵横纵比对 → 右纵列查曲线、定量表与解释'},
  'temporal-linked':{name:'时序联动',reading:'顶行条件 → 上部通栏按时间轴横向读演化 → 下左对齐时间曲线 → 下右查表与分析'},
  'paired-comparison':{name:'双方案逐项对照',reading:'左右双轨按证据层逐级横向对照（分布 → 响应）→ 逐项核查差异与代价'},
  'derivation-ladder':{name:'公式推导阶梯',reading:'自上而下按推导阶梯推进，每阶左读方程、右核物理含义或几何参数 → 核对各步假设'},
  'center-callout':{name:'中心示意展开',reading:'锚定居中系统/几何主图 → 沿引线分读左右编号局部模块 → 对照全域定量口径'},
  'literature-matrix':{name:'文献证据矩阵',reading:'顶部明确核心问题 → 中部通栏主表按维度纵横比对 → 对照缺口与切入点'},
  'validation-stack':{name:'验证纵向对齐',reading:'上部基准对照与中部残差曲线共用横轴上下定位 → 右侧与下部查统计量及适用范围'},
  'roadmap-swimlane':{name:'技术路线泳道',reading:'横向按阶段推进、纵向分并行任务泳道追踪交汇依赖 → 右端核对交付物与判据'}
};

function number(v, key){
  if(!Number.isFinite(v)||v<0)throw Error(key+' 须为非负有限数');
  return v;
}
function valid(b){
  for(const v of [b.left,b.top,b.width,b.height])number(v,'区域坐标');
  if(Math.min(b.width,b.height)<.1)throw Error('分区没有可用空间，请调整比例或拆页');
  return b;
}

/**
 * Ratios apply to the available span after gutters. Omit optional data by
 * passing an empty list or a false flag. bottom:false reclaims the legacy
 * summary band without dropping conditions, side panels or validation stats.
 * curveNotesShare reserves space under each existing temporal response curve.
 * Derived grid and tableCols describe
 * subdivisions of an existing region; they are not additional panels.
 */
export function composeBody(kind,bodyArea,opts={}){
  if(typeof kind!=='string'||!Object.hasOwn(compositionCatalog,kind))
    throw Error('未知的正文构图类型 '+kind);
  if(!opts||Array.isArray(opts)||typeof opts!=='object')throw Error('opts 须为对象');
  if(Array.isArray(bodyArea)&&bodyArea.length!==4)throw Error('请给出左、上、宽、高四个量');
  let b=valid(Array.isArray(bodyArea)?rect(...bodyArea):bodyArea);
  const {left:x,top:y,width:w,height:h}=b;
  const z={}, result={kind,...compositionCatalog[kind],zones:z};
  const has=key=>Object.hasOwn(opts,key);
  const read=(key,fallback)=>has(key)?opts[key]:fallback;
  const adaptive=Object.keys(opts).length>0;
  for(const k of ['gap','rowGap','colGap','gridGap'])if(has(k))number(opts[k],k);
  const count=(key,def,min=1,max=1000)=>{
    const n=read(key,def);
    if(!Number.isInteger(n)||n<min||n>max)throw Error(key+' 须为 '+min+' 到 '+max+' 之间的整数');
    return n;
  };
  const flag=key=>{
    const on=read(key,true);
    if(typeof on!=='boolean')throw Error(key+' 须为布尔值');
    return on;
  };
  const share=(key,def,full=false)=>{
    const v=number(read(key,def),key);
    if(v===0||v>1||(!full&&v===1))throw Error(key+' 比例超界');
    return v*100;
  };
  const ratio=(key,def)=>{const v=share(key,def);return [v,100-v];};
  const weights=(key,defaults)=>{
    const ws=read(key,defaults);
    if(!Array.isArray(ws)||ws.length!==defaults.length||!ws.every(v=>Number.isFinite(v)&&v>0))
      throw Error(key+' 需要 '+defaults.length+' 个正权重');
    return ws;
  };
  const items=(key,defaults)=>{
    const names=read(key,Object.keys(defaults));
    if(!Array.isArray(names)||names.some(k=>typeof k!=='string'||!Object.hasOwn(defaults,k))||
       new Set(names).size!==names.length)throw Error(key+' 须为互异分区名列表');
    return names;
  };
  const rg=def=>opts.rowGap??opts.gap??def;
  const cg=def=>opts.colGap??opts.gap??def;
  const rs=(area,ws,g)=>rows(area,ws,rg(g)).map(valid);
  const cs=(area,ws,g)=>columns(area,ws,cg(g)).map(valid);
  const ones=n=>Array(n).fill(1);
  const fill=(area,keys,defaults,key,gap)=>{
    const regions=rs(area,weights(key,keys.map(k=>defaults[k])),gap);
    keys.forEach((k,i)=>{z[k]=regions[i];});
  };

  const bottom=flag('bottom');
  // Two explicit weights or the old three are valid without a footer.
  // Transfer the old footer weight to the evidence band, preserving the header.
  const bands=(defaults,gutter)=>{
    if(!bottom&&Array.isArray(opts.rowWeights)&&opts.rowWeights.length===2)
      return rs(b,weights('rowWeights',defaults.slice(0,2)),gutter);
    const ws=weights('rowWeights',defaults);
    return rs(b,bottom?ws:[ws[0],ws[1]+ws[2]],gutter);
  };

  if(['condition-matrix','temporal-linked'].includes(kind)){
    const ch=number(read('conditionHeight',24),'conditionHeight');
    if(ch){
      z.condition=valid(box(x,y,w,ch));
      b=valid(box(x,y+ch+rg(8),w,h-ch-rg(8)));
    }
  }
  switch(kind){
    case 'hero-figure':{
      const [upper,summary]=bottom?rs(b,ratio('upperShare',.75),14):[b];
      const defaults={auxChart:58,readout:42}, rail=items('rail',defaults);
      const pct=share('heroShare',.68,true);
      if(rail.length&&pct<100){
        const [hero,right]=cs(upper,[pct,100-pct],18);
        z.hero=hero;
        fill(right,rail,defaults,'railWeights',12);
        if(rail.length===1)result.reading='定位主图 → 核查右侧辅助证据 → 结合相邻分析核查边界';
      }else{
        z.hero=upper;
        result.reading='通栏主图识别现象 → 结合相邻分析核查边界';
      }
      if(summary)z.summary=summary;
      else result.reading=rail.length&&pct<100?'定位主图 → 核查右侧辅助证据':'通栏主图识别现象';
      break;
    }
    case 'condition-matrix':{
      const defaults={chartA:31,chartB:31,table:19,analysis:19};
      const side=items('sideItems',defaults);
      if(side.length){
        [z.matrix,z.side]=cs(b,ratio('matrixShare',.61),16);
        fill(z.side,side,defaults,'sideWeights',8);
      }else z.matrix=b;
      if(adaptive)result.reading='按行列因素交叉比较'+(side.length?' → 对照右侧证据':'');
      break;
    }
    case 'temporal-linked':{
      const n=count('curves',2,0,2);
      const notes=number(read('curveNotesShare',0),'curveNotesShare');
      if(notes>.9)throw Error('curveNotesShare 比例须在 0 到 0.9 之间');
      const defaults={table:52,analysis:48},quant=items('quantItems',defaults);
      if(n||quant.length){
        const [timeline,lower]=rs(b,ratio('timelineShare',.45),12);
        z.timeline=timeline;
        const [charts,data]=n&&quant.length?cs(lower,ratio('curvesShare',.54),16):[lower,lower];
        if(n)cs(charts,ones(n),10).forEach((pane,i)=>{
          const key=i?'curveBot':'curveTop';
          if(notes)[z[key],z[key+'Notes']]=rs(pane,[1-notes,notes],8);
          else z[key]=pane;
        });
        if(quant.length)fill(data,quant,defaults,'quantWeights',10);
      }else z.timeline=b;
      if(adaptive)result.reading='沿真实时刻读演化'+(n?' → 对应响应曲线':'')+(quant.length?' → 核查下方定量解释':'');
      break;
    }
    case 'paired-comparison':{
      const n=count('tiers',2);
      let tiers=b,summary;
      if(flag('summary')&&bottom)[tiers,summary]=rs(b,ratio('upperShare',.68),14);
      const tierRows=rs(tiers,weights('tierWeights',n===2?[52,48]:ones(n)),12);
      const pairs=tierRows.map(r=>{const [left,right]=cs(r,[1,1],24);return {left,right};});
      if(has('tiers'))z.tiers=pairs;
      else pairs.forEach(({left,right},i)=>{
        const suffix=i?'Mid':'Top';
        z['left'+suffix]=left;z['right'+suffix]=right;
      });
      if(summary)z.summaryTable=summary;
      result.spineX=x+w/2;
      if(adaptive)result.reading='同一层左右对照 → 自上向下核查各项证据';
      break;
    }
    case 'derivation-ladder':{
      const n=count('steps',3);
      let heights=weights('stepWeights',ones(n));
      if(bottom){
        const pct=share('ladderShare',.87),total=heights.reduce((a,b)=>a+b,0);
        heights=[...heights.map(v=>pct*v/total),100-pct];
      }
      const levels=rs(b,heights,10);
      const assumptions=bottom?levels.pop():null;
      levels.forEach((row,i)=>{
        const [step,eq,note]=cs(row,weights('rungWeights',[7,43,50]),14);
        z['rung'+(i+1)]={row,step,eq,note};
      });
      if(assumptions)z.assumptions=assumptions;
      else result.reading='自上而下推导 → 逐步对照方程、物理含义和参数';
      break;
    }
    case 'center-callout':{
      const [arena,datum]=bottom?rs(b,ratio('arenaShare',.85),12):[b];
      const left=count('leftCount',2,0),right=count('rightCount',2,0);
      const pct=share('centerShare',.48);
      const edge=(100-pct)/Math.max(1,Number(!!left)+Number(!!right));
      const parts=cs(arena,[...(left?[edge]:[]),pct,...(right?[edge]:[])],16);
      z.center=parts[left?1:0];
      for(const [side,n,col] of [['left',left,parts[0]],['right',right,parts.at(-1)]]){
        if(n)rs(col,weights(side+'Weights',ones(n)),16).forEach((area,i)=>{
          z[side+(['Top','Bot'][i]??(i+1))]=area;
        });
      }
      if(datum)z.datum=datum;
      if(!bottom||!left||!right)result.reading='定位几何主图 → 核对测点与边界';
      break;
    }
    case 'literature-matrix':{
      const [question,matrix,low]=bands([11,68,21],12);
      z.question=question;z.matrix=matrix;
      if(low){
        [z.gap,z.entry]=cs(low,ratio('gapShare',.5),24);
        result.spineX=(z.gap.left+z.gap.width+z.entry.left)/2;
      }else result.reading='核对核心问题 → 按相同维度比对各行证据';
      break;
    }
    case 'validation-stack':{
      let upper=b,stats,diag;
      if(flag('stats'))[upper,stats]=rs(b,ratio('upperShare',.72),12);
      let stack=upper;
      if(flag('diag'))[stack,diag]=cs(upper,ratio('stackShare',.66),18);
      if(flag('residual'))[z.refChart,z.resChart]=rs(stack,ratio('refShare',.53),8);
      else z.refChart=stack;
      if(diag)z.diag=diag;
      if(stats)z.statsTable=stats;
      if(adaptive)result.reading='对照基准与计算结果'+(z.resChart?' → 同轴定位残差':'')+(z.statsTable?' → 核查统计量':'');
      break;
    }
    case 'roadmap-swimlane':{
      const stages=count('stages',4),lanes=count('lanes',3);
      const [stageHead,arena,footer]=bands([9,79,12],8);
      const cw=weights('columnWeights',[14,...Array(stages).fill(72/stages),14]);
      z.stageHead=stageHead;z.headCols=cs(stageHead,cw,10);
      z.lanes=rs(arena,weights('laneWeights',ones(lanes)),10).map(row=>{
        const parts=cs(row,cw,10);
        return {row,label:parts[0],stages:parts.slice(1,-1),deliverable:parts.at(-1)};
      });
      if(footer)z.footer=footer;
      break;
    }
  }
  if(has('gridRows')||has('gridCols')){
    const grid=z.matrix??z.timeline;
    const nr=count('gridRows'),nc=count('gridCols'),gutter=opts.gridGap??6;
    if(!grid||nr*nc>10000)throw Error('请为矩阵或时序页指定可用的图组行列数');
    result.grid=rows(grid,ones(nr),gutter).map(r=>columns(r,ones(nc),gutter).map(valid));
  }
  if(has('tableWeights')){
    const area=z.table??z.statsTable??z.summaryTable??(kind==='literature-matrix'?z.matrix:null);
    if(!area||!Array.isArray(opts.tableWeights))throw Error('需要表格分区和列宽权重数组');
    result.tableCols=columns(area,opts.tableWeights,0).map(valid);
  }
  return result;
}
