/**
 * Integration & boundary regression test for real JS visual-design.mjs + header-profiles.mjs.
 * Optionally emits verbatim JS createDesign() slide descriptors via --emit-spec <json>.
 */
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {
  design, createDesign, resolveHeader, HeaderFitError, assertNoHeaderCollision
} from './visual-design.mjs';

const STRESS_66 = '不同入水速度和纵倾角条件下二维楔形体壁面压力峰值及瞬态载荷的时空演化、离散误差、局部加密影响与实验基准之间的一致性对比及适用条件分析';
const CAL_LONG_47 = '固定移速（c = 30 mm/ms）平板解析压力场在幅值减半与纵向半宽加倍条件下测点峰值与整板法向合力响应对比';

function makeRecordingHost(){
  const layoutMap=new Map(), slides=[];
  const p={
    masters:{add:name=>({id:'m_'+name})},
    layouts:{add:name=>{
      const lo={id:'l_'+(layoutMap.size+1),name,background:{},shapesList:[],imagesList:[],slotsList:[],
        setParentLayoutId(){},
        shapes:{add(s){lo.shapesList.push(s);return s;}},
        images:{add(i){lo.imagesList.push(i);return i;}}};
      layoutMap.set(lo.id,lo);return lo;
    }},
    slides:{add({layoutId}){
      const s={layoutId,layout:layoutMap.get(layoutId),filled:[],shapesList:[],
        shapes:{add(sh){s.shapesList.push(sh);return sh;}}};
      slides.push(s);return s;
    }}
  };
  const slots={
    defineLayoutSlot(layout,cfg){layout.slotsList.push(cfg);return cfg;},
    addSlideNumber(layout,cfg){layout.pageSlot=cfg;},
    fillLayoutSlot(s,slot,text){s.filled.push({name:slot.name,position:slot.position,style:slot.style,text});}
  };
  return {p,slots,slides};
}

const CASES=[
  {tag:'S1_ref_short', reqHeader:'heu-reference', tone:'light', chapter:'研究综述', title:'研究背景与意义', expectId:'heu-reference', expectVar:'single', maxCh:1, maxTi:1},
  {tag:'S2_ref_longCh8', reqHeader:'heu-reference', tone:'light', chapter:'关键技术与创新点', title:'移动压力场控制方程、积分口径与边界假设', expectId:'heu-reference', expectVar:'single', maxCh:1, maxTi:1},
  {tag:'S3_ref_longCh11_longTi', reqHeader:'heu-reference', tone:'light', chapter:'已开展工作与可行性分析', title:CAL_LONG_47, expectId:'heu-reference', expectVar:'twoLine', maxCh:2, maxTi:2},
  {tag:'S4_ref_66_fallback', reqHeader:'heu-reference', tone:'light', chapter:'关键技术与创新点', title:STRESS_66, expectId:'formal-academic', expectVar:'twoLine', expectFb:'heu-reference', maxCh:1, maxTi:2},
  {tag:'S5_formal_longCh11_66', reqHeader:'formal-academic', tone:'light', chapter:'已开展工作与可行性分析', title:STRESS_66, expectId:'formal-academic', expectVar:'twoLine', maxCh:1, maxTi:2},
  {tag:'S6_formal_dark_66', reqHeader:'formal-academic', tone:'dark', chapter:'关键技术与创新点', title:STRESS_66, expectId:'formal-academic', expectVar:'twoLine', maxCh:1, maxTi:2},
];

// 1. Refuse silent 3-line overflow when overflowPolicy='error' or text exceeds even formal-academic 2-line max
assert.throws(
  ()=>resolveHeader('heu-reference',{chapterLabel:'关键技术与创新点',pageTitle:STRESS_66,overflowPolicy:'error'}),
  err=>err instanceof HeaderFitError && err.code==='HEADER_FIT_OVERFLOW'
);
assert.throws(
  ()=>resolveHeader('formal-academic',{chapterLabel:'已开展工作与可行性分析',pageTitle:STRESS_66+'并补充三维端效应与气垫可压缩性多尺度误差分解及全工况外推敏感性定量评估'}),
  err=>err instanceof HeaderFitError && err.code==='HEADER_FIT_OVERFLOW'
);

// 2. Run all 6 cases through real JS createDesign() + assertNoHeaderCollision()
const {p,slots,slides}=makeRecordingHost();
const emitted=[];
for(const c of CASES){
  const base=c.tone==='dark'?'night':'journal';
  const spec=design(base,{header:c.reqHeader,tone:c.tone});
  const kit=createDesign(p,slots,spec,{logoImage:{kind:'heu-logo-ref'}});
  const res=kit.page({
    chapterLabel:c.chapter,pageTitle:c.title,titleKind:'claim',
    notice:'JS 生产接口长章名/长题名回归测试（排版示例，非科研结果）'
  });
  const hdr=res.header;
  assert.equal(hdr.id,c.expectId,`${c.tag}: expected id ${c.expectId}, got ${hdr.id}`);
  assert.equal(hdr.variant,c.expectVar,`${c.tag}: expected variant ${c.expectVar}, got ${hdr.variant}`);
  assert.equal(hdr.fallbackFrom,c.expectFb??null,`${c.tag}: unexpected fallbackFrom`);
  assert.ok(hdr.fit.chapterLines>=1&&hdr.fit.chapterLines<=c.maxCh,`${c.tag}: chapterLines ${hdr.fit.chapterLines}`);
  assert.ok(hdr.fit.titleLines>=1&&hdr.fit.titleLines<=c.maxTi,`${c.tag}: titleLines ${hdr.fit.titleLines}`);
  assert.ok(hdr.fit.logoGapPx>=22,`${c.tag}: logoGap ${hdr.fit.logoGapPx}`);
  assert.ok(res.body.top>=hdr.dividerY+10,`${c.tag}: bodyTop ${res.body.top} vs divider ${hdr.dividerY}`);
  assertNoHeaderCollision(res.areas,hdr);

  const rec=slides[slides.length-1];
  emitted.push({
    tag:c.tag,reqHeader:c.reqHeader,tone:c.tone,chapter:c.chapter,title:c.title,
    paper:rec.layout.background.fill,
    layoutShapes:rec.layout.shapesList,
    layoutImages:rec.layout.imagesList,
    pageSlot:rec.layout.pageSlot,
    filledSlots:rec.filled,
    body:res.body,
    resolved:{
      id:hdr.id,name:hdr.name,variant:hdr.variant,tone:hdr.tone,
      chapterBox:hdr.chapterBox,chapterPt:hdr.chapterPt,chapterLineSpacing:hdr.chapterLineSpacing??null,
      titleBox:hdr.titleBox,titlePt:hdr.titlePt,titleLineSpacing:hdr.titleLineSpacing??null,
      logoBox:hdr.logoBox,dividerY:hdr.dividerY,bodyArea:hdr.bodyArea,
      fallbackFrom:hdr.fallbackFrom,fallbackReason:hdr.fallbackReason,fit:hdr.fit
    }
  });
  console.log(`PASS ${c.tag}: ${c.reqHeader}->${hdr.id} (${hdr.variant}) ch=${hdr.fit.chapterLines}L@${hdr.chapterPt}pt ti=${hdr.fit.titleLines}L@${hdr.titlePt}pt gap=${Math.round(hdr.fit.logoGapPx)}px bodyTop=${res.body.top}`);
}

const outIdx=process.argv.indexOf('--emit-spec');
if(outIdx>=0&&process.argv[outIdx+1]){
  writeFileSync(process.argv[outIdx+1],JSON.stringify({cases:emitted},null,2),'utf8');
  console.log('EMITTED_SPEC:',process.argv[outIdx+1]);
}
console.log('ALL JS HEADER ADAPTATION TESTS PASSED');
