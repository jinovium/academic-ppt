/**
 * Formal academic header profiles decoupled from body art direction.
 * Coordinates default to 1280 x 720. Logo uses authentic extracted HEU asset.
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const asset=file=>new URL('../assets/'+file,import.meta.url);
export const HEADER_SPEC=JSON.parse(readFileSync(asset('header-profiles.json'),'utf8'));
export const headerProfiles=HEADER_SPEC.profiles;
export const DEFAULT_HEADER_PROFILE=HEADER_SPEC.defaultProfile;
export const LOGO_PATH=fileURLToPath(asset(HEADER_SPEC.logoAsset.file));

function mergeObj(a={},b={}){
  const out={...a};
  for(const [k,v] of Object.entries(b)){
    if(v===undefined)continue;
    if(v===null)delete out[k];
    else if(Array.isArray(v))out[k]=structuredClone(v);
    else out[k]=v&&typeof v==='object'?mergeObj(out[k],v):v;
  }
  return out;
}

export function estimateTextWidth(text,pt){
  return Array.from(String(text??'')).reduce((w,ch)=>w+(
    /[\s.,:;'!]/.test(ch)?.34:/[iIl1|()[\]]/.test(ch)?.42:/[MW%—–]/.test(ch)?.94:/[ -~]/.test(ch)?.62:1.02
  ),0)*pt*4/3;
}

export function headerProfile(base=DEFAULT_HEADER_PROFILE,patch={}){
  const raw=typeof base==='string'?(Object.hasOwn(headerProfiles,base)?headerProfiles[base]:null):base;
  if(!raw)throw Error('未知的页眉方案：'+base);
  const spec=mergeObj(mergeObj({},raw),patch);
  if(!spec.id||!spec.name||!spec.pageTitle||!spec.bodyArea||!spec.tones)
    throw Error('页眉方案须包含 id、name、pageTitle、bodyArea 与 tones');
  return spec;
}

export function assertNoHeaderCollision(areas,resolved){
  const minTop=resolved.bodyTop, maxBottom=resolved.bodyBottom;
  for(const [k,b] of Object.entries(areas??{})){
    const top=Array.isArray(b)?b[1]:b.top;
    const h=Array.isArray(b)?b[3]:b.height;
    if(top<minTop-0.5)
      throw Error(`正文区 ${k} (top=${top}) 与页眉下边界 (${minTop}) 重叠`);
    if(top+h>maxBottom+0.5)
      throw Error(`正文区 ${k} (bottom=${top+h}) 越入页脚边界 (${maxBottom})`);
  }
}

export function resolveHeader(profileInput,{
  chapterLabel='', pageTitle='', tone='light', variant='auto', hasFooter=true, canvas={width:1280,height:720}
}={}){
  const spec=headerProfile(profileInput);
  const pal=spec.tones[tone];
  if(!pal)throw Error(`页眉方案 ${spec.id} 不支持配色模式 ${tone}`);
  const ptCfg=spec.pageTitle, chCfg=spec.chapterLabel;
  const logoSingle=spec.logo.single, logoGap=spec.margins.logoGap??22;
  const titleRight=logoSingle[0]-logoGap;
  let chapterBox=null, dashRule=null, titleLeft=ptCfg.left??spec.margins.left;
  let dashWidth=0, titleAvail=titleRight-titleLeft;

  if(spec.connectorDash){
    const chW=chapterLabel?Math.min(chCfg.maxWidth,Math.max(chCfg.minWidth,Math.ceil(estimateTextWidth(chapterLabel,chCfg.pt)+12))):0;
    const dg=spec.margins.dashGap??12;
    const baseStart=chapterLabel?(chCfg.left+chW+dg):chCfg.left;
    const singleNeed=estimateTextWidth(pageTitle,ptCfg.singlePt)+8;
    const availNorm=titleRight-(baseStart+(chapterLabel?spec.connectorDash.normalWidth+dg:0));
    const availComp=titleRight-(baseStart+(chapterLabel?spec.connectorDash.compactWidth+dg:0));
    dashWidth=chapterLabel?(singleNeed<=availNorm?spec.connectorDash.normalWidth:spec.connectorDash.compactWidth):0;
    titleLeft=chapterLabel?(baseStart+dashWidth+dg):chCfg.left;
    titleAvail=titleRight-titleLeft;
    chapterBox=chapterLabel?[chCfg.left,chCfg.top,chW,chCfg.height]:null;
    if(variant==='auto'&&singleNeed>availComp)variant='twoLine';
  } else {
    titleAvail=ptCfg.width??(titleRight-titleLeft);
    const singleNeed=estimateTextWidth(pageTitle,ptCfg.singlePt)+8;
    if(variant==='auto'&&singleNeed>titleAvail)variant='twoLine';
    chapterBox=chapterLabel?[chCfg.left,chCfg.top,chCfg.width,chCfg.height]:null;
  }

  const twoLine=variant==='twoLine';
  const chosenPt=twoLine?Math.max(ptCfg.minPt,ptCfg.twoLinePt):ptCfg.singlePt;
  const dividerY=twoLine?spec.divider.yTwoLine:spec.divider.ySingle;
  const logoBox=twoLine?spec.logo.twoLine:spec.logo.single;
  const accentBlocks=twoLine?spec.accentBlocks.twoLine:spec.accentBlocks.single;
  if(spec.connectorDash&&chapterBox){
    chapterBox=[chapterBox[0],chCfg.top,chapterBox[2],twoLine?chCfg.twoLineHeight:chCfg.height];
    const dashX=chapterBox[0]+chapterBox[2]+(spec.margins.dashGap??12);
    const dashY=twoLine?spec.connectorDash.yTwoLine:spec.connectorDash.ySingle;
    dashRule=[dashX,dashY,dashX+dashWidth,dashY,spec.connectorDash.weight,pal.dash];
  } else if(chapterBox&&twoLine&&chCfg.twoLineTop!==undefined){
    chapterBox=[chapterBox[0],chCfg.twoLineTop,chapterBox[2],chCfg.height];
  }

  const titleBox=[titleLeft,twoLine?ptCfg.topTwoLine:ptCfg.topSingle,titleAvail,twoLine?ptCfg.heightTwoLine:ptCfg.heightSingle];
  const dividerRules=[];
  if(spec.divider.leftWeight!==undefined){
    const splitX=chapterBox?(chapterBox[0]+chapterBox[2]+spec.divider.leftOverhang):206;
    dividerRules.push([spec.margins.left,dividerY,splitX,dividerY,spec.divider.leftWeight,pal.ruleLeft]);
    dividerRules.push([splitX+spec.divider.gap,dividerY,canvas.width-spec.margins.right,dividerY,spec.divider.rightWeight,pal.ruleRight]);
  } else {
    dividerRules.push([spec.margins.left,dividerY,canvas.width-spec.margins.right,dividerY,spec.divider.weight,pal.rule]);
    dividerRules.push([spec.margins.left,dividerY,spec.margins.left+spec.divider.keylineWidth,dividerY,spec.divider.keylineWeight,pal.keyline]);
  }

  const bodyKey=twoLine?(hasFooter?'twoLine':'twoLineNoFooter'):(hasFooter?'single':'singleNoFooter');
  const bodyArea=spec.bodyArea[bodyKey];
  const headerBand=pal.headerFill?[0,0,canvas.width,dividerY+2,pal.headerFill]:null;
  const lp=pal.logoPlate;
  const logoPlate=lp?[logoBox[0]-lp.padX,logoBox[1]-lp.padY,logoBox[2]+lp.padX*2,logoBox[3]+lp.padY*2,lp.fill,lp.border]:null;
  const footerRule=hasFooter?[spec.margins.bodySide,spec.footer.ruleY,canvas.width-spec.margins.right,spec.footer.ruleY,spec.footer.ruleWeight,pal.footerRule]:null;
  return {
    id:spec.id, name:spec.name, provenance:spec.provenance, tone, variant:twoLine?'twoLine':'single',
    pal, headerBand, accentBlocks, chapterBox, dashRule, titleBox, titlePt:chosenPt,
    titleLineSpacing:twoLine?ptCfg.lineSpacing:undefined, chapterStyle:chCfg, titleStyle:ptCfg,
    logoBox, logoPath:LOGO_PATH, logoPlate, dividerY, dividerRules, footerRule,
    noticeBox:hasFooter?spec.footer.notice:null, pageBox:hasFooter?spec.footer.page:null,
    bodyArea, bodyTop:bodyArea[1], bodyBottom:bodyArea[1]+bodyArea[3]
  };
}
