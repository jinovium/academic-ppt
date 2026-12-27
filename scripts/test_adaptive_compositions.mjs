/**
 * node scripts/test_adaptive_compositions.mjs
 * Exercise stored plans and compare the two geometry engines, including
 * skipped panels, derived tables/grids, and invalid authoring inputs.
 */
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {DEFAULT_HEADER_PROFILE,composeBody,compositionCatalog,createDesign} from './visual-design.mjs';

const body=[24,88,1232,590];
const bottomRegions={
  'hero-figure':['summary'],'center-callout':['datum'],'derivation-ladder':['assumptions'],
  'roadmap-swimlane':['footer'],'paired-comparison':['summaryTable'],'literature-matrix':['gap','entry']
};
const examples=[
  ...Object.keys(compositionCatalog).map(kind=>[kind,{}]),
  ...Object.keys(compositionCatalog).map(kind=>[kind,{bottom:false,rowGap:7}]),
  ['hero-figure',{bottom:false,rail:[]}],
  ['literature-matrix',{bottom:false,rowWeights:[10,63,27],tableWeights:[2,3,5]}],
  ['roadmap-swimlane',{bottom:false,rowWeights:[1,9],lanes:2,stages:3}],
  ['derivation-ladder',{bottom:false,steps:2,stepWeights:[2,1],rowGap:5}],
  ['paired-comparison',{bottom:true,tiers:1,tableWeights:[1,2]}],
  ['temporal-linked',{bottom:false,curves:2,curveNotesShare:.27,rowGap:6,quantItems:['table']}],
  ['temporal-linked',{curves:1,curveNotesShare:.24,conditionHeight:0,quantItems:[]}],
  ['temporal-linked',{curves:2,curveNotesShare:.9,rowGap:0,quantItems:[]}],
  ['temporal-linked',{curves:1,curveNotesShare:0}],
  ['temporal-linked',{curves:0,curveNotesShare:.2,quantItems:[]}],
  ['hero-figure',{rail:[],upperShare:.63}],
  ['hero-figure',{heroShare:1}],
  ['hero-figure',{heroShare:.7,rail:['readout'],rowGap:0,colGap:20}],
  ['condition-matrix',{conditionHeight:0,gridRows:2,gridCols:3,gridGap:5,
    sideItems:['table','analysis'],matrixShare:.72,sideWeights:[2,3],tableWeights:[3,2,1]}],
  ['condition-matrix',{conditionHeight:0,sideItems:[]}],
  ['temporal-linked',{conditionHeight:0,gridRows:1,gridCols:6,curves:1,
    quantItems:['analysis'],curvesShare:.64,timelineShare:.4,gap:8}],
  ['temporal-linked',{curves:1,quantItems:[]}],
  ['temporal-linked',{curves:0,quantItems:[],conditionHeight:0}],
  ['temporal-linked',{curves:0,quantWeights:[7,3]}],
  ['paired-comparison',{tiers:3,tierWeights:[2,3,2],summary:false}],
  ['paired-comparison',{tiers:1,upperShare:.61,tableWeights:[2,1,1,1]}],
  ['derivation-ladder',{steps:2,rungWeights:[1,7,4],stepWeights:[4,3],ladderShare:.78}],
  ['center-callout',{leftCount:1,rightCount:1,centerShare:.26,arenaShare:.89}],
  ['center-callout',{leftCount:0,rightCount:3,rightWeights:[2,2,1]}],
  ['center-callout',{leftCount:0,rightCount:0}],
  ['literature-matrix',{rowWeights:[8,66,20],gapShare:.64,tableWeights:[1,2,4,3]}],
  ['validation-stack',{residual:false,diag:false,stats:false}],
  ['validation-stack',{stackShare:.8,refShare:.74,upperShare:.75,tableWeights:[1,2,3]}],
  ['roadmap-swimlane',{lanes:2,stages:5,columnWeights:[2,1,1,2,1,1,2],laneWeights:[1,2]}]
];
const invalid=[
  ['hero-figure',{bottom:0}],['paired-comparison',{bottom:'false'}],
  ['temporal-linked',{curveNotesShare:-.1}],['temporal-linked',{curveNotesShare:.91}],
  ['temporal-linked',{curveNotesShare:'0.2'}],['roadmap-swimlane',{bottom:false,rowWeights:[1]}],
  ['hero-figure',{upperShare:1}],['hero-figure',{rail:['unknown']}],
  ['hero-figure',{rail:['auxChart','auxChart']}],['hero-figure',{railWeights:[3]}],
  ['condition-matrix',{conditionHeight:600}],['condition-matrix',{sideItems:[],tableWeights:[1]}],
  ['condition-matrix',{sideWeights:[2,1]}],['condition-matrix',{gridRows:3}],
  ['temporal-linked',{gridRows:2,gridCols:6,gridGap:900}],
  ['temporal-linked',{curves:3}],['temporal-linked',{curves:-1}],
  ['temporal-linked',{tableWeights:[1,0]}],['paired-comparison',{tiers:1.2}],
  ['derivation-ladder',{steps:0}],['center-callout',{centerShare:-.3}],
  ['literature-matrix',{rowGap:400}],['validation-stack',{diag:'yes'}],
  ['roadmap-swimlane',{stages:3,columnWeights:[1,1,1]}],['roadmap-swimlane',{gap:-2}]
];

const py=spawnSync(process.env.PYTHON||'python',['-B','-X','utf8','-c',`
import json,sys
from compositions_py import compose_body
area,cases=json.load(sys.stdin)
out=[]
for kind,opts in cases:
    try:
        out.append(compose_body(kind,area,options=opts))
    except ValueError:
        out.append(None)
# Legacy positional gap affects the major column split, not the minor rows.
m=compose_body("condition-matrix",area,21,35)["zones"]
assert m["condition"][3]==35 and m["side"][0]-m["matrix"][0]-m["matrix"][2]>20.9
print(json.dumps(out))
`],{cwd:fileURLToPath(new URL('.',import.meta.url)),encoding:'utf8',
  input:JSON.stringify([body,[...examples,...invalid]])});
if(py.error)throw py.error;
assert.equal(py.status,0,py.stderr);
const expected=JSON.parse(py.stdout);

function normalized(v){
  if(Array.isArray(v))return v.map(normalized);
  if(v&&typeof v==='object'){
    if(typeof v.width==='number')return [v.left,v.top,v.width,v.height];
    return Object.fromEntries(Object.entries(v).map(([k,item])=>[k,normalized(item)]));
  }
  return v;
}
function same(a,b,key){
  // Python rounds coordinates to 0.1 px at each split. JS preserves floats.
  if(typeof a==='number')assert.ok(Math.abs(a-b)<.25,key+' '+a+' vs '+b);
  else if(a&&typeof a==='object'){
    assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort(),key);
    for(const k in a)same(a[k],b[k],key+'.'+k);
  }else assert.equal(a,b,key);
}
function disjointWithin(parts,[x,y,w,h]){
  const leaves=[];
  function visit(group){
    if(Array.isArray(group)&&typeof group[0]==='number')leaves.push(group);
    else for(const [k,v] of Object.entries(group))if(!['side','row','stageHead'].includes(k))visit(v);
  }
  visit(parts);
  assert.ok(leaves.length>0);
  for(const [i,[l,t,a,b]] of leaves.entries()){
    assert.ok(a>0&&b>0&&l>=x-.15&&t>=y-.15&&l+a<=x+w+.15&&t+b<=y+h+.15);
    for(const [u,v,c,d] of leaves.slice(0,i)){
      assert.ok(Math.min(l+a,u+c)-Math.max(l,u)<.15||Math.min(t+b,v+d)-Math.max(t,v)<.15);
    }
  }
}
for(const [i,[kind,options]] of examples.entries()){
  const actual=normalized(composeBody(kind,body,options));
  assert.ok(expected[i],kind);
  same(actual,expected[i],kind);
  for(const p of [actual,expected[i]]){
    const z=p.zones;
    disjointWithin(z,body);
    if(p.grid)disjointWithin(p.grid,z.matrix??z.timeline);
    if(p.tableCols)disjointWithin(p.tableCols,z.table??z.summaryTable??z.statsTable??z.matrix);
    function near(a,b){assert.ok(Math.abs(a-b)<=.2,kind+' '+a+' vs '+b);}
    for(const key of bottomRegions[kind]??[]){
      if(options.bottom===false)assert.ok(!Object.hasOwn(z,key));
      else if(options.summary!==false)assert.ok(z[key]);
    }
    if(options.bottom===false){
      const last={
        'hero-figure':z.hero,'condition-matrix':z.matrix,'temporal-linked':z.curveBotNotes??z.curveBot,
        'paired-comparison':z.leftMid,'derivation-ladder':(z.rung3??z.rung2)?.row,'center-callout':z.center,
        'literature-matrix':z.matrix,'validation-stack':z.statsTable,'roadmap-swimlane':z.lanes?.at(-1).row
      }[kind];
      near(last[1]+last[3],body[1]+body[3]);
      if(kind==='condition-matrix')assert.ok(z.condition&&z.table&&z.analysis);
      if(kind==='temporal-linked')assert.ok(z.condition&&z.table);
      if(kind==='validation-stack')assert.ok(z.statsTable&&z.diag);
      if(kind==='literature-matrix'&&options.rowWeights)near(z.matrix[3],(body[3]-12)*.90);
      if(kind==='roadmap-swimlane'&&options.rowWeights)near(z.stageHead[3],(body[3]-8)*.1);
    }
    if(kind==='temporal-linked'){
      for(const key of ['curveTop','curveBot']){
        const curve=z[key],notes=z[key+'Notes'];
        if(!curve||!options.curveNotesShare){assert.ok(!notes);continue;}
        near(curve[0],notes[0]);near(curve[2],notes[2]);
        near(notes[1]-curve[1]-curve[3],options.rowGap??options.gap??8);
        near(notes[3],(notes[3]+curve[3])*options.curveNotesShare);
        near(notes[1]+notes[3],body[1]+body[3]);
      }
    }
    if(options.heroShare&&options.rail?.length){
      near(z.hero[2],(body[2]-options.colGap)*options.heroShare);
      near(z.readout[3],z.hero[3]);
      near(z.summary[1],z.hero[1]+z.hero[3]);
    }
    if(options.gridRows&&z.matrix){
      near(z.matrix[2],(body[2]-16)*options.matrixShare);
      near(z.table[3],(body[3]-8)*.4);
      assert.ok(!z.chartA&&!z.chartB);
    }
    if(options.timelineShare){
      near(z.timeline[3],(body[3]-options.gap)*options.timelineShare);
      near(z.curveTop[2],(body[2]-options.gap)*options.curvesShare);
      assert.ok(!z.table);
    }
    if(options.rungWeights)near(z.rung1.eq[2],(body[2]-28)*7/12);
    if(options.centerShare){
      near(z.center[2],(body[2]-32)*options.centerShare);
      near(z.leftTop[3],z.center[3]);
      near(z.rightTop[3],z.center[3]);
      assert.ok(!z.leftBot&&!z.rightBot);
    }
    if(options.tableWeights){
      const panel=z.table??z.summaryTable??z.statsTable??z.matrix;
      near(p.tableCols[0][2],panel[2]*options.tableWeights[0]/options.tableWeights.reduce((a,b)=>a+b));
    }
    if(options.conditionHeight===0)assert.ok(!z.condition);
    if(options.gridRows)assert.equal(p.grid.length,options.gridRows);
    if(options.gridCols)assert.equal(p.grid[0].length,options.gridCols);
    if(options.tableWeights)assert.equal(p.tableCols.length,options.tableWeights.length);
    if(options.tiers)assert.equal(z.tiers.length,options.tiers);
    if(options.steps)assert.ok(z.rung2&&!z.rung3);
    if(options.stages)assert.equal(z.lanes[options.lanes-1].stages.length,options.stages);
    if(options.curves===1)assert.ok(z.curveTop&&!z.curveBot);
    if(options.curves===0)assert.ok(!z.curveTop&&!z.curveBot);
    if(options.rail?.length===0||options.heroShare===1)assert.equal(z.hero[2],body[2]);
    if(options.sideItems?.length===0)assert.deepEqual(z.matrix,body);
    if(options.residual===false)assert.deepEqual(z.refChart,body);
  }
}
for(const [i,[kind,opts]] of invalid.entries()){
  assert.throws(()=>composeBody(kind,body,opts),kind);
  assert.equal(expected[examples.length+i],null,kind);
}

// Exercise page() on its actual layout/slot interface before adding a slide.
const layouts=[],slides=[],images=[];
const p={
  masters:{add:()=>({id:1})},
  layouts:{add(){
    const l={id:layouts.length,setParentLayoutId(){},background:{},decorations:[],
      shapes:{add(item){l.decorations.push(item);}},
      images:{add(i){images.push(i);}}};
    layouts.push(l);
    return l;
  }},
  slides:{add({layoutId}){const s={layoutId,texts:[]};slides.push(s);return s;}}
};
const slots={defineLayoutSlot:(_,cfg)=>cfg,fillLayoutSlot:(s,_,t)=>s.texts.push(t),addSlideNumber(){}};
const design=createDesign(p,slots,'journal');
const plan={title:'等时观测',chapter:'计算结果',kind:'temporal-linked',area:[24,123,1232,555],
  options:{curves:1,quantItems:[],gridRows:1,gridCols:6}};
const first=design.page({plan});
assert.equal(first.header.id,DEFAULT_HEADER_PROFILE);
assert.deepEqual(first.s.texts,[plan.title,plan.chapter]);
assert.equal(images.length,1);
assert.ok(images[0].blob.byteLength>0);
assert.equal(layouts[0].background.fill,'#FFFFFF');
assert.deepEqual(normalized(first.body),body);
assert.deepEqual(normalized(first.compositionArea),plan.area);
assert.equal(first.skeleton.zones.timeline.top,plan.area[1]);
assert.equal(first.skeleton.zones.curveTop.width,body[2]);
assert.equal(first.skeleton.grid[0].length,6);
for(const {position:r} of layouts[0].decorations){
  assert.ok(r.top+r.height<=body[1]||r.top>=body[1]+body[3],'formal layout decoration entered the body');
}
const hero=design.page({plan,composition:'hero-figure',compositionOpts:{rail:[]}});
assert.deepEqual(normalized(hero.skeleton.zones.hero),plan.area);
assert.ok(!hero.skeleton.zones.summary);
const paired={...plan,kind:'paired-comparison',options:{tiers:1}};
assert.ok(!design.page({plan:paired}).skeleton.zones.summaryTable);
assert.ok(design.page({plan:{...paired,table:{rows:[['方案','响应'],['甲','1']]}}}).skeleton.zones.summaryTable);
assert.ok(design.page({plan:{...paired,options:{bottom:true}}}).skeleton.zones.summaryTable);
assert.ok(design.page({title:'旧版',composition:'paired-comparison'}).skeleton.zones.summaryTable);
const beforeErrors=slides.length;
assert.throws(()=>design.page({plan:{...plan,area:[0,0,1200,600]}}));
assert.throws(()=>design.page({plan:{...plan,options:{curves:5}}}));
assert.throws(()=>design.page({plan,frame:{paper:'#fffff0'}}));
assert.throws(()=>createDesign(p,slots,'night').page({plan}));
assert.equal(slides.length,beforeErrors);
console.log('ADAPTIVE_COMPOSITIONS_OK: '+examples.length+' cross-engine layouts, '+invalid.length+' invalid options, plan/legacy page calls.');
