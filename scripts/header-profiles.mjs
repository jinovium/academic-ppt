/**
 * Formal academic header profiles decoupled from body art direction.
 * Two-stage joint chapter + pageTitle fitting guarantees declared maxLines & bounds.
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const asset=file=>new URL('../assets/'+file,import.meta.url);
export const HEADER_SPEC=JSON.parse(readFileSync(asset('header-profiles.json'),'utf8'));
export const headerProfiles=HEADER_SPEC.profiles;
export const DEFAULT_HEADER_PROFILE=HEADER_SPEC.defaultProfile;
export const LOGO_PATH=fileURLToPath(asset(HEADER_SPEC.logoAsset.file));

export class HeaderFitError extends Error{
  constructor(message,details={}){
    super(message);
    this.name='HeaderFitError';
    this.code='HEADER_FIT_OVERFLOW';
    this.details=details;
  }
}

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

const GLUE_CLOSE=/^[，。、；：）】》」』？！,.!?;:)]$/;
export function charWidthPx(ch,pt){
  const k=/[\s.,:;'!]/.test(ch)?.36:/[iIl1|()[\]]/.test(ch)?.46:/[MW%—–]/.test(ch)?.96:/[ -~]/.test(ch)?.65:1.06;
  return k*pt*4/3;
}
export function estimateTextWidth(text,pt){
  return Array.from(String(text??'')).reduce((w,ch)=>w+charWidthPx(ch,pt),0);
}

function tokenize(text){
  const tokens=[];let buf='';
  for(const ch of Array.from(String(text??''))){
    if(ch==='\n'){if(buf){tokens.push(buf);buf='';}tokens.push('\n');continue;}
    const isAscii=/[A-Za-z0-9._/%+\-\u00a0]/.test(ch);
    if(isAscii){buf+=ch;continue;}
    if(buf){tokens.push(buf);buf='';}
    if(GLUE_CLOSE.test(ch)&&tokens.length&&tokens[tokens.length-1]!=='\n')tokens[tokens.length-1]+=ch;
    else tokens.push(ch);
  }
  if(buf)tokens.push(buf);
  return tokens;
}

export function measureWrapped(text,boxWidthPx,pt,lineSpacing=1.12,padX=6,padY=4){
  const str=String(text??'').trim();
  if(!str)return {lines:[],lineCount:0,maxLineWidth:0,totalHeight:0};
  const avail=Math.max(10,boxWidthPx-padX);
  const lines=[];let cur='',curW=0;
  for(const tok of tokenize(str)){
    if(tok==='\n'){lines.push([cur,curW]);cur='';curW=0;continue;}
    const tw=estimateTextWidth(tok,pt);
    if(cur&&curW+tw>avail){
      lines.push([cur.trimEnd(),curW]);
      const next=tok.trimStart();cur=next;curW=estimateTextWidth(next,pt);
    }else{cur+=tok;curW+=tw;}
  }
  if(cur)lines.push([cur.trimEnd(),curW]);
  const lineCount=lines.length;
  const maxLineWidth=lines.reduce((m,[,w])=>Math.max(m,w),0);
  const totalHeight=lineCount*(pt*4/3)*(lineCount>1?lineSpacing:1.08)+padY;
  return {lines:lines.map(([s])=>s),lineCount,maxLineWidth,totalHeight};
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
  const minTop=resolved.bodyTop,maxBottom=resolved.bodyBottom;
  for(const [k,b] of Object.entries(areas??{})){
    const top=Array.isArray(b)?b[1]:b.top;
    const h=Array.isArray(b)?b[3]:b.height;
    if(top<minTop-0.5)throw Error(`正文区 ${k} (top=${top}) 与页眉下边界 (${minTop}) 重叠`);
    if(top+h>maxBottom+0.5)throw Error(`正文区 ${k} (bottom=${top+h}) 越入页脚边界 (${maxBottom})`);
  }
}

function ptSteps(high,low,step=0.5){
  const out=[];
  for(let p=high;p>=low-1e-6;p=Math.round((p-step)*100)/100)out.push(p);
  return out;
}

function fitChapter(spec,chapterLabel,twoLine,compactTwoLine=false){
  const chCfg=spec.chapterLabel;
  const hBox=twoLine?(chCfg.twoLineHeight??chCfg.height):chCfg.height;
  if(!chapterLabel)return {fits:true,width:0,height:hBox,pt:chCfg.pt,lines:0,wrapped:[]};
  const minPt=chCfg.minPt??chCfg.pt;
  if(!spec.connectorDash){
    for(const pt of ptSteps(chCfg.pt,minPt,0.5)){
      const m=measureWrapped(chapterLabel,chCfg.width,pt,1.08,4,2);
      if(m.lineCount<=(chCfg.maxLines??1)&&m.totalHeight<=hBox+1)
        return {fits:true,width:chCfg.width,height:hBox,pt,lines:m.lineCount,wrapped:m.lines};
    }
    const last=measureWrapped(chapterLabel,chCfg.width,minPt,1.08,4,2);
    return {fits:false,width:chCfg.width,height:hBox,pt:minPt,lines:last.lineCount,wrapped:last.lines};
  }
  if(!compactTwoLine){
    for(const pt of ptSteps(chCfg.pt,minPt,0.5)){
      const m=measureWrapped(chapterLabel,chCfg.maxWidth,pt,1.08,8,2);
      if(m.lineCount===1&&m.totalHeight<=hBox+1){
        const w=Math.min(chCfg.maxWidth,Math.max(chCfg.minWidth,Math.ceil(m.maxLineWidth+10)));
        return {fits:true,width:w,height:hBox,pt,lines:1,wrapped:m.lines};
      }
    }
    const last=measureWrapped(chapterLabel,chCfg.maxWidth,minPt,1.08,8,2);
    return {fits:false,width:chCfg.maxWidth,height:hBox,pt:minPt,lines:last.lineCount,wrapped:last.lines};
  }
  const cw=chCfg.twoLineWidth??176;
  const maxL=chCfg.twoLineMaxLines??2;
  const ls=chCfg.lineSpacing??1.08;
  for(const pt of ptSteps(Math.min(chCfg.pt,19.5),minPt,0.5)){
    const m=measureWrapped(chapterLabel,cw,pt,ls,6,2);
    if(m.lineCount<=maxL&&m.totalHeight<=hBox+1)
      return {fits:true,width:Math.max(chCfg.minWidth,Math.ceil(m.maxLineWidth+10)),height:hBox,pt,lines:m.lineCount,wrapped:m.lines};
  }
  const last=measureWrapped(chapterLabel,cw,minPt,ls,6,2);
  return {fits:false,width:cw,height:hBox,pt:minPt,lines:last.lineCount,wrapped:last.lines};
}

function fitTitle(ptCfg,pageTitle,availW,twoLine){
  const maxL=twoLine?(ptCfg.maxLines??2):1;
  const hBox=twoLine?ptCfg.heightTwoLine:ptCfg.heightSingle;
  const high=twoLine?ptCfg.twoLinePt:ptCfg.singlePt;
  const low=twoLine?ptCfg.minPt:(ptCfg.singleMinPt??ptCfg.singlePt);
  const ls=ptCfg.lineSpacing??1.12;
  for(const pt of ptSteps(high,low,0.5)){
    const m=measureWrapped(pageTitle,availW,pt,ls,6,4);
    if(m.lineCount<=maxL&&m.totalHeight<=hBox+1)
      return {fits:true,pt,lines:m.lineCount,height:m.totalHeight,wrapped:m.lines};
  }
  const last=measureWrapped(pageTitle,availW,low,ls,6,4);
  return {fits:false,pt:low,lines:last.lineCount,height:last.totalHeight,wrapped:last.lines};
}

function buildResolved(spec,tone,twoLine,hasFooter,canvas,chFit,tFit,dashW,titleLeft,titleAvail){
  const pal=spec.tones[tone],chCfg=spec.chapterLabel,ptCfg=spec.pageTitle;
  const divY=twoLine?spec.divider.yTwoLine:spec.divider.ySingle;
  const logoBox=twoLine?spec.logo.twoLine:spec.logo.single;
  const accentBlocks=twoLine?spec.accentBlocks.twoLine:spec.accentBlocks.single;
  const dg=spec.margins.dashGap??12;
  let chapterBox=null,dashRule=null;
  if(spec.connectorDash){
    if(chFit.lines>0){
      chapterBox=[chCfg.left,chCfg.top,chFit.width,chFit.height];
      const dashX=chapterBox[0]+chapterBox[2]+dg;
      const dashY=twoLine?spec.connectorDash.yTwoLine:spec.connectorDash.ySingle;
      dashRule=[dashX,dashY,dashX+dashW,dashY,spec.connectorDash.weight,pal.dash];
    }
  }else if(chFit.lines>0){
    chapterBox=[chCfg.left,(twoLine&&chCfg.twoLineTop!==undefined)?chCfg.twoLineTop:chCfg.top,chCfg.width,chCfg.height];
  }
  const titleBox=[titleLeft,twoLine?ptCfg.topTwoLine:ptCfg.topSingle,titleAvail,twoLine?ptCfg.heightTwoLine:ptCfg.heightSingle];
  const logoGapPx=logoBox[0]-(titleBox[0]+titleBox[2]);
  if(logoGapPx<(spec.margins.logoGap??20)-0.5)
    throw new HeaderFitError(`页眉主题与校标安全距不足 (${logoGapPx.toFixed(1)} px)`,{profileId:spec.id,logoGapPx});
  const dividerRules=[];
  if(spec.divider.leftWeight!==undefined){
    const splitX=chapterBox?(chapterBox[0]+chapterBox[2]+spec.divider.leftOverhang):206;
    dividerRules.push([spec.margins.left,divY,splitX,divY,spec.divider.leftWeight,pal.ruleLeft]);
    dividerRules.push([splitX+spec.divider.gap,divY,canvas.width-spec.margins.right,divY,spec.divider.rightWeight,pal.ruleRight]);
  }else{
    dividerRules.push([spec.margins.left,divY,canvas.width-spec.margins.right,divY,spec.divider.weight,pal.rule]);
    dividerRules.push([spec.margins.left,divY,spec.margins.left+spec.divider.keylineWidth,divY,spec.divider.keylineWeight,pal.keyline]);
  }
  const bodyKey=twoLine?(hasFooter?'twoLine':'twoLineNoFooter'):(hasFooter?'single':'singleNoFooter');
  const bodyArea=spec.bodyArea[bodyKey];
  if(bodyArea[1]<divY+10)throw new HeaderFitError('正文起点与页眉分隔线间距不足',{profileId:spec.id,divY,bodyTop:bodyArea[1]});
  const headerBand=pal.headerFill?[0,0,canvas.width,divY+2,pal.headerFill]:null;
  const lp=pal.logoPlate;
  const logoPlate=lp?[logoBox[0]-lp.padX,logoBox[1]-lp.padY,logoBox[2]+lp.padX*2,logoBox[3]+lp.padY*2,lp.fill,lp.border]:null;
  const footerRule=hasFooter?[spec.margins.bodySide,spec.footer.ruleY,canvas.width-spec.margins.right,spec.footer.ruleY,spec.footer.ruleWeight,pal.footerRule]:null;
  return {
    id:spec.id,name:spec.name,provenance:spec.provenance,tone,variant:twoLine?'twoLine':'single',
    pal,headerBand,accentBlocks,chapterBox,chapterPt:chFit.pt,
    chapterLineSpacing:chFit.lines>1?(chCfg.lineSpacing??1.08):undefined,
    dashRule,titleBox,titlePt:tFit.pt,titleLineSpacing:twoLine?ptCfg.lineSpacing:undefined,
    chapterStyle:{...chCfg,pt:chFit.pt},titleStyle:ptCfg,
    logoBox,logoPath:LOGO_PATH,logoPlate,dividerY:divY,dividerRules,footerRule,
    noticeBox:hasFooter?spec.footer.notice:null,pageBox:hasFooter?spec.footer.page:null,
    bodyArea,bodyTop:bodyArea[1],bodyBottom:bodyArea[1]+bodyArea[3],
    fallbackFrom:null,fallbackReason:null,
    fit:{chapterLines:chFit.lines,titleLines:tFit.lines,chapterPt:chFit.pt,titlePt:tFit.pt,
         logoGapPx,chapterWrapped:chFit.wrapped,titleWrapped:tFit.wrapped}
  };
}

export function resolveHeader(profileInput,{
  chapterLabel='',pageTitle='',tone='light',variant='auto',hasFooter=true,
  overflowPolicy='fallback',canvas={width:1280,height:720}
}={}){
  const spec=headerProfile(profileInput);
  if(!spec.tones[tone])throw Error(`页眉方案 ${spec.id} 不支持配色模式 ${tone}`);
  const chCfg=spec.chapterLabel,ptCfg=spec.pageTitle;
  const logoGap=spec.margins.logoGap??22,titleRight=spec.logo.single[0]-logoGap,dg=spec.margins.dashGap??12;
  const candidates=[];
  if(spec.connectorDash){
    if(variant!=='twoLine'){
      candidates.push([false,spec.connectorDash.normalWidth,false],[false,spec.connectorDash.compactWidth,false]);
    }
    if(variant!=='single'){
      candidates.push([true,spec.connectorDash.compactWidth,false],[true,spec.connectorDash.compactWidth,true]);
    }
  }else{
    if(variant!=='twoLine')candidates.push([false,0,false]);
    if(variant!=='single')candidates.push([true,0,false]);
  }
  let lastDiag={};
  for(const [twoLine,dashW,compactCh] of candidates){
    const chFit=fitChapter(spec,chapterLabel,twoLine,compactCh);
    const titleLeft=spec.connectorDash?(chFit.lines>0?chCfg.left+chFit.width+dg+dashW+dg:chCfg.left):(ptCfg.left??spec.margins.left);
    const titleAvail=spec.connectorDash?(titleRight-titleLeft):(ptCfg.width??(titleRight-titleLeft));
    if(titleAvail<160){lastDiag={chFit,titleAvail};continue;}
    const tFit=fitTitle(ptCfg,pageTitle,titleAvail,twoLine);
    lastDiag={twoLine,chFit,tFit,titleAvail};
    if(chFit.fits&&tFit.fits)
      return buildResolved(spec,tone,twoLine,hasFooter,canvas,chFit,tFit,dashW,titleLeft,titleAvail);
  }
  if(overflowPolicy==='fallback'&&spec.fallbackProfile&&variant==='auto'){
    const alt=resolveHeader(spec.fallbackProfile,{chapterLabel,pageTitle,tone,variant:'auto',hasFooter,overflowPolicy:'error',canvas});
    alt.fallbackFrom=spec.id;
    alt.fallbackReason=`${spec.id} 在最大 ${ptCfg.maxLines??2} 行与最小字号 ${ptCfg.minPt} pt 下无法同时容纳当前章节与题名（预计 ${lastDiag.tFit?.lines??'?'} 行），已切换兼容方案 ${alt.id}`;
    return alt;
  }
  throw new HeaderFitError(
    `页眉方案 ${spec.id} 适配失败：章名预计 ${lastDiag.chFit?.lines??'?'} 行、题名预计 ${lastDiag.tFit?.lines??'?'} 行（上限 ${ptCfg.maxLines??2} 行，可用宽 ${Math.round(lastDiag.titleAvail??0)} px，下限 ${ptCfg.minPt} pt），拒绝静默溢出`,
    {profileId:spec.id,chapterLabel,pageTitle,...lastDiag}
  );
}
