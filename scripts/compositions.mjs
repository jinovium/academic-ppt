/**
 * Nine distinct spatial composition skeletons on pure white (#FFFFFF).
 * Decoupled from headerProfile and typography: each composition returns concrete
 * named regions with distinct visual hierarchy, cross-column spans and reading order.
 */
import {rect,rows,columns} from './academic-layout.mjs';

const box=(l,t,w,h)=>rect(Math.round(l*10)/10,Math.round(t*10)/10,Math.round(w*10)/10,Math.round(h*10)/10);

export const compositionCatalog={
  'hero-figure':{name:'主图统领',reading:'大主图识现象 → 右侧窄栏查曲线与读数 → 底部通栏收束机理与边界'},
  'condition-matrix':{name:'多工况矩阵',reading:'顶行读共用条件 → 左全高矩阵横纵比对 → 右纵列查曲线、定量表与解释'},
  'temporal-linked':{name:'时序联动',reading:'顶行条件 → 上部通栏按时间轴横向读演化 → 下左对齐时间曲线 → 下右查表与分析'},
  'paired-comparison':{name:'双方案逐项对照',reading:'左右双轨按证据层逐级横向对照（分布 → 响应）→ 底部通栏汇总差异与代价'},
  'derivation-ladder':{name:'公式推导阶梯',reading:'自上而下按推导阶梯推进，每阶左读方程、右核物理含义或几何参数 → 底栏查假设'},
  'center-callout':{name:'中心示意展开',reading:'锚定居中系统/几何主图 → 沿引线分读左右编号局部模块 → 底栏核对全域定量口径'},
  'literature-matrix':{name:'文献证据矩阵',reading:'顶部明确核心问题 → 中部通栏主表按维度纵横比对 → 底部双栏归纳缺口与切入点'},
  'validation-stack':{name:'验证纵向对齐',reading:'上部基准对照与中部残差曲线共用横轴上下定位 → 右侧与下部查统计量及适用范围'},
  'roadmap-swimlane':{name:'技术路线泳道',reading:'横向按阶段推进、纵向分并行任务泳道追踪交汇依赖 → 右端核对交付物与判据'}
};

export function composeBody(kind,bodyArea,opts={}){
  if(!Object.hasOwn(compositionCatalog,kind))
    throw Error(`未知的正文构图类型 ${kind}，可选：${Object.keys(compositionCatalog).join(', ')}`);
  const b=Array.isArray(bodyArea)?rect(...bodyArea):bodyArea;
  const {left:x,top:y,width:w,height:h}=b;
  const g=opts.gap??16;
  switch(kind){
    case 'hero-figure':{
      const [upper,summary]=rows(b,[75,25],14);
      const [hero,rail]=columns(upper,[68,32],18);
      const [auxChart,readout]=rows(rail,[58,42],12);
      return {kind,...compositionCatalog[kind],zones:{hero,auxChart,readout,summary}};
    }
    case 'condition-matrix':{
      const condH=opts.conditionHeight??24;
      const condition=box(x,y,w,condH);
      const main=box(x,y+condH+8,w,h-condH-8);
      const [matrix,side]=columns(main,[61,39],g);
      const [chartA,chartB,table,analysis]=rows(side,[31,31,19,19],8);
      return {kind,...compositionCatalog[kind],zones:{condition,matrix,side,chartA,chartB,table,analysis}};
    }
    case 'temporal-linked':{
      const condH=opts.conditionHeight??24;
      const condition=box(x,y,w,condH);
      const rest=box(x,y+condH+8,w,h-condH-8);
      const [timeline,lower]=rows(rest,[45,55],12);
      const [curves,quant]=columns(lower,[54,46],g);
      const [curveTop,curveBot]=columns(curves,[1,1],10);
      const [table,analysis]=rows(quant,[52,48],10);
      return {kind,...compositionCatalog[kind],zones:{condition,timeline,curveTop,curveBot,table,analysis}};
    }
    case 'paired-comparison':{
      const [tiers,summaryTable]=rows(b,[68,32],14);
      const [tier1,tier2]=rows(tiers,[52,48],12);
      const [leftTop,rightTop]=columns(tier1,[1,1],24);
      const [leftMid,rightMid]=columns(tier2,[1,1],24);
      return {kind,...compositionCatalog[kind],spineX:x+w/2,zones:{leftTop,rightTop,leftMid,rightMid,summaryTable}};
    }
    default:
      return composeBodyMore(kind,b,g,opts);
  }
}

function composeBodyMore(kind,b,g,opts){
  const {left:x,top:y,width:w,height:h}=b;
  switch(kind){
    case 'derivation-ladder':{
      const [r1,r2,r3,assump]=rows(b,[29,29,29,13],10);
      const splitRung=r=>{
        const [step,eq,note]=columns(r,[7,43,50],14);
        return {row:r,step,eq,note};
      };
      return {kind,...compositionCatalog[kind],
        zones:{rung1:splitRung(r1),rung2:splitRung(r2),rung3:splitRung(r3),assumptions:assump}};
    }
    case 'center-callout':{
      const [arena,datum]=rows(b,[85,15],12);
      const [leftCol,center,rightCol]=columns(arena,[26,48,26],16);
      const [leftTop,leftBot]=rows(leftCol,[1,1],16);
      const [rightTop,rightBot]=rows(rightCol,[1,1],16);
      return {kind,...compositionCatalog[kind],
        zones:{center,leftTop,leftBot,rightTop,rightBot,datum}};
    }
    case 'literature-matrix':{
      const [question,matrix,lower]=rows(b,[11,68,21],12);
      const [gap,entry]=columns(lower,[1,1],24);
      return {kind,...compositionCatalog[kind],spineX:x+w/2,zones:{question,matrix,gap,entry}};
    }
    case 'validation-stack':{
      const [upper,statsTable]=rows(b,[72,28],12);
      const [stack,diag]=columns(upper,[66,34],18);
      const [refChart,resChart]=rows(stack,[53,47],8);
      return {kind,...compositionCatalog[kind],zones:{refChart,resChart,diag,statsTable}};
    }
    case 'roadmap-swimlane':{
      const [stageHead,lanesArea,footer]=rows(b,[9,79,12],8);
      const colWeights=[14,18,18,18,18,14];
      const headCols=columns(stageHead,colWeights,10);
      const laneRows=rows(lanesArea,[1,1,1],10).map(r=>{
        const cs=columns(r,colWeights,10);
        return {row:r,label:cs[0],stages:cs.slice(1,5),deliverable:cs[5]};
      });
      return {kind,...compositionCatalog[kind],
        zones:{stageHead,headCols,lanes:laneRows,footer}};
    }
    default:
      throw Error(`未实现的构图类型 ${kind}`);
  }
}
