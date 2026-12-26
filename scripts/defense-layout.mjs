/**
 * Legacy examples only. New decks are free to use any design and the given school bookends.
 * Supply the presentation instance and the active runtime's
 * native_layout_slots.mjs exports. The original examples use a one-slide cover.
 *
 * const kit = createDefenseLayout(presentation, slots,
 *   ['研究问题','方法与验证','结果分析','结论与展望']);
 * const slide = kit.page('结果分析', title);
 * const [left,right] = kit.columns([62,38], 170, 392);
 * Add content in the returned rectangles, then kit.takeaway(slide, text).
 */
export const palette = Object.freeze({
  blue:'#004EA2', secondary:'#0070C0', ink:'#232F3A', gray:'#465B70',
  line:'#C9D9E6', tint:'#EAF3FB', white:'#FFFFFF', warm:'#D26A17'
});
const c=palette;
export const pos=(left,top,width,height)=>({left,top,width,height});
export const noLine=Object.freeze({style:'solid',fill:'none',width:0});
function textTools(font) {
  function style(pt, color, bold=false, alignment='left', insets=0) {
    return {typeface:font,fontSize:pt+'pt',bold,color,alignment,insets,
      verticalAlignment:'middle',wrap:'square',autoFit:'none'};
  }
  function text(scope,name,value,position,pt=18,opts={}) {
    const {fill='none',color=c.ink,bold=false,align='left',inset=0}=opts;
    const box=scope.shapes.add({name,geometry:'textbox',position,fill,line:{...noLine}});
    box.text=value;
    box.text.style=style(pt,color,bold,align,inset);
    return box;
  }
  function columns(weights, top=172, height=396, gap=24, margin=42) {
    const sum=weights.reduce((a,b)=>a+b,0);
    const w=1280-2*margin-gap*(weights.length-1);
    if (!weights.length || weights.some(x=>!Number.isFinite(x)||x<=0) ||
        w<=0 || top<0 || height<=0 || top+height>720 || margin<0 || gap<0)
      throw Error('请检查图栏比例和边距');
    let x=margin;
    return weights.map(v=>{const width=w*v/sum;const box=pos(x,top,width,height);x+=width+gap;return box;});
  }

  function takeaway(slide,claim) {
    return text(slide,'本页结论',claim,pos(42,601,1196,62),18,{
      fill:c.tint,bold:true,color:c.blue,inset:{left:20,right:20,top:0,bottom:0}});
  }
  function footer(slide,source) {
    return text(slide,'图注与出处',source,pos(42,675,1100,30),12,{color:c.gray});
  }
  function header(slide,value,box) {
    return text(slide,'Panel heading',value,box,17,{fill:c.blue,color:c.white,bold:true,align:'center'});
  }


  // Return one real image frame per condition and view. Header and row text
  // are independent, editable objects. Never infer a condition from its order.
  function figureGrid(slide,colNames,rowNames,box,{stub=94,head=44,hGap=16,vGap=10,label=''}={}) {
    if(![colNames,rowNames].every(arr=>Array.isArray(arr)&&arr.length&&arr.every(v=>typeof v==='string'&&v.trim())))
      throw Error('请给每一列和每一行标出实际工况、视角或时刻');
    const {left,top,width,height}=box;
    const n=colNames.length,m=rowNames.length;
    const w=(width-stub-hGap*n)/n,h=(height-head-vGap*m)/m;
    if(![left,top,width,height,stub,head,hGap,vGap,w,h].every(v=>Number.isFinite(v)&&v>=0)||
        w<=0||h<=0||left+width>1280||top+height>720) throw Error('给图组预留的画幅不足');
    if(label)text(slide,'分组依据',label,pos(left,top,stub,head),15,{color:c.gray,align:'center',bold:true});
    const xs=colNames.map((_,i)=>left+stub+hGap+i*(w+hGap));
    colNames.forEach((item,i)=>header(slide,item,pos(xs[i],top,w,head)));
    return rowNames.map((row,j)=>{
      const y=top+head+vGap+j*(h+vGap);
      text(slide,'图组行名',row,pos(left,y,stub,h),16,{color:c.blue,bold:true,align:'center',fill:c.tint});
      return xs.map(x=>pos(x,y,w,h));
    });
  }
  return {columns,text,style,header,takeaway,footer,figureGrid};
}

function numberedLayout(layout,styles,slots) {
  slots.addSlideNumber(layout,{position:pos(1166,676,72,29),style:styles.style(13,c.gray,false,'right')});
}

export function createDefenseLayout(p, slots, chapters, {font='微软雅黑', titlePt=27, navPt=18, navigation='auto'}={}) {
  if (!Array.isArray(chapters) || !chapters.length ||
      chapters.some(ch=>typeof ch!=='string'||!ch.trim()) || new Set(chapters).size!==chapters.length)
    throw Error('请给出互不重复的章名');
  if(!['auto','tabs','section','none'].includes(navigation))throw Error('导航可设 auto、tabs、section 或 none');
  const widthOf=ch=>Array.from(ch).reduce((sum,t)=>sum+(/[ -~]/.test(t)?0.62:1),0)*navPt*4/3;
  const crowded=chapters.length>5 || chapters.some(ch=>widthOf(ch)+40>1280/chapters.length);
  const normal=navigation==='auto'?(chapters.length===1?'none':(chapters.length<3||crowded?'section':'tabs')):navigation;
  const {defineLayoutSlot,fillLayoutSlot}=slots;
  const tools=textTools(font);
  const {columns,text,style}=tools;
  const master=p.masters.add('学位答辩 · 哈工程蓝');
  const book=new Map();
  function layout(chapter,backup,mode) {
    if (!backup && !chapters.includes(chapter)) throw Error('章名未出现在目录中');
    const key=(backup?'附录 · ':mode==='none'?'主图 · ':mode==='section'?'简章 · ':'')+chapter;
    if(book.has(key))return book.get(key);
    const layout=p.layouts.add(key);
    layout.setParentLayoutId(master.id);
    layout.background.fill=c.white;
    let titleTop=76;
    if(!backup && mode==='none'){
      titleTop=20;
    } else if(!backup && mode==='section'){
      text(layout,'当前章节',chapter,pos(42,10,1196,38),16,{color:c.blue,bold:true});
      titleTop=49;
    } else {
      const items=backup?['答辩备份',chapter]:chapters;
      const cells=columns(backup?[1,3]:items.map(()=>1),0,62,0,0);
      items.forEach((ch,i)=>{
        const active=backup?i===0:ch===chapter;
        text(layout,'章节 '+(i+1),ch,cells[i],navPt,{
          fill:active?c.blue:'#F4F7FA',color:active?c.white:c.gray,bold:active,
          align:backup&&i===1?'left':'center',inset:backup&&i===1?{left:26,right:8,top:0,bottom:0}:0});
      });
    }
    const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,
      position:pos(42,titleTop,1196,64),style:style(titlePt,c.ink,true)});
    numberedLayout(layout,tools,slots);
    const info={layout,title,bodyTop:titleTop+76};
    book.set(key,info);
    return info;
  }
  const tops=new WeakMap();
  function page(chapter,title,{backup=false,navigation=normal}={}) {
    if(!['tabs','section','none'].includes(navigation))throw Error('单页导航可设 tabs、section 或 none');
    const entry=layout(chapter,backup,navigation);
    const slide=p.slides.add({layoutId:entry.layout.id});
    fillLayoutSlot(slide,entry.title,title);
    tops.set(slide,entry.bodyTop);
    return slide;
  }

  function agenda(questions=[], heading='汇报提纲') {
    if(chapters.length>6) throw Error('双栏目录容纳六项，长报告请合并为更少的主题，或改用分章导览');
    if(questions.length!==0 && questions.length!==chapters.length)
      throw Error('目录问题和章节须一一对应');
    const layout=p.layouts.add('双栏目录');
    layout.setParentLayoutId(master.id);
    layout.background.fill=c.white;
    const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,
      position:pos(110,53,1060,96),style:style(42,c.blue,true,'center')});
    numberedLayout(layout,tools,slots);
    const slide=p.slides.add({layoutId:layout.id});
    fillLayoutSlot(slide,title,heading);
    const rows=Math.ceil(chapters.length/2);
    chapters.forEach((chapter,i)=>{
      const x=i%2?680:92, y=196+(3-rows)*72+Math.floor(i/2)*145;
      text(slide,'章节号',String(i+1).padStart(2,'0'),pos(x,y,74,58),27,{bold:true,color:c.secondary});
      text(slide,'章节题名',chapter,pos(x+82,y,445,58),25,{bold:true,color:c.blue});
      if(questions[i])text(slide,'本章问题',questions[i],pos(x+82,y+58,460,48),16,{color:c.gray});
    });
    return slide;
  }
  function contentBox(slide,{conclusion=false,source=true}={}) {
    const y=tops.get(slide);
    if(y===undefined)throw Error('请传入 page 创建的正文页');
    return pos(42,y,1196,(conclusion?585:(source?659:671))-y);
  }
  return {page,agenda,contentBox,navigation:normal,...tools};
}

/** Short conference talks: remove the running index and give the plot the space. */
export function createTalkLayout(p,slots,{font='微软雅黑',titlePt=31}={}) {
  const tools=textTools(font);
  const master=p.masters.add('学术会议 · 哈工程蓝');
  const layout=p.layouts.add('单一问题与主图');
  layout.setParentLayoutId(master.id);
  layout.background.fill=c.white;
  const title=slots.defineLayoutSlot(layout,{name:'Title',type:'title',index:0,
    position:pos(48,26,1184,76),style:tools.style(titlePt,c.blue,true)});
  numberedLayout(layout,tools,slots);
  function page(claim) {
    const s=p.slides.add({layoutId:layout.id});
    slots.fillLayoutSlot(s,title,claim);
    return s;
  }
  return {page,figureGrid:tools.figureGrid,columns:tools.columns,style:tools.style,text:tools.text,footer:tools.footer};
}
