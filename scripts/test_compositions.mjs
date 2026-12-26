import assert from 'node:assert/strict';
import {
  DEFAULT_PAPER,defaultDirections,directions,compositionCatalog,composeBody,resolveHeader
} from './visual-design.mjs';

assert.equal(DEFAULT_PAPER,'#FFFFFF');
assert.deepEqual(defaultDirections,['journal','analytic','editorial']);
for(const key of defaultDirections){
  assert.equal(directions[key].paper,'#FFFFFF',`${key} paper must be #FFFFFF`);
  assert.equal(directions[key].table.header,'#FFFFFF',`${key} table header must be #FFFFFF`);
}
assert.ok(!defaultDirections.includes('night')&&!defaultDirections.includes('feature'));

const hdr=resolveHeader('heu-reference',{chapterLabel:'结果分析',pageTitle:'峰值减半与半宽加倍下的测点与合力响应'});
const body=hdr.bodyArea; // [24, 88, 1232, 590]
const kinds=Object.keys(compositionCatalog);
assert.equal(kinds.length,9);

const collectLeaves=(obj,acc=[])=>{
  if(!obj) return acc;
  if(typeof obj==='object'&&'left' in obj&&'top' in obj&&'width' in obj&&'height' in obj){
    acc.push(obj); return acc;
  }
  if(Array.isArray(obj)){for(const v of obj)collectLeaves(v,acc);return acc;}
  if(typeof obj==='object'){
    for(const [k,v] of Object.entries(obj)){
      if(k==='row'||k==='side'||k==='stageHead') continue; // container envelope
      collectLeaves(v,acc);
    }
  }
  return acc;
};

const signatures=new Set();
for(const kind of kinds){
  const res=composeBody(kind,body);
  assert.equal(res.kind,kind);
  const leaves=collectLeaves(res.zones);
  assert.ok(leaves.length>=3,`${kind} must define >=3 distinct leaf zones`);
  for(const z of leaves){
    assert.ok(z.left>=body[0]-0.2&&z.top>=body[1]-0.2,`${kind} zone out of top-left bounds`);
    assert.ok(z.left+z.width<=body[0]+body[2]+0.5,`${kind} zone exceeds body right`);
    assert.ok(z.top+z.height<=body[1]+body[3]+0.5,`${kind} zone exceeds body bottom`);
    assert.ok(z.width>=40&&z.height>=20,`${kind} zone too small: ${JSON.stringify(z)}`);
  }
  for(let i=0;i<leaves.length;i++){
    for(let j=i+1;j<leaves.length;j++){
      const a=leaves[i],b=leaves[j];
      const ox=Math.min(a.left+a.width,b.left+b.width)-Math.max(a.left,b.left);
      const oy=Math.min(a.top+a.height,b.top+b.height)-Math.max(a.top,b.top);
      assert.ok(!(ox>0.5&&oy>0.5),`${kind} leaf zones overlap: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`);
    }
  }
  const sig=leaves.map(z=>`${Math.round(z.left)}:${Math.round(z.top)}:${Math.round(z.width)}:${Math.round(z.height)}`).join('|');
  assert.ok(!signatures.has(sig),`${kind} duplicates another composition skeleton`);
  signatures.add(sig);
}
console.log(`COMPOSITIONS_JS_OK: ${kinds.length} distinct non-overlapping pure-white skeletons verified.`);
