/**
 * HEU bookends and independent geometry primitives for editable academic slides.
 * For arbitrary art direction use visual-design.mjs or the existing project tool.
 * The optional banded layout below keeps older 1280 x 720 sources reproducible.
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';

const asset=file=>new URL('../assets/'+file,import.meta.url);
export const HEU=JSON.parse(readFileSync(asset('heu-brand.json'),'utf8'));
export const rect=(left,top,width,height)=>({left,top,width,height});
const blank={fill:'none',style:'solid',width:0};
const length=(v,label)=>{if(!Number.isFinite(v)||v<=0)throw Error(label+'须为正数');return v};
const checkLabel=v=>{if(typeof v!=='string'||!v.trim())throw Error('缺少标题或图注');return v};
function valid(b,{width=1280,height=720}={}){
  if(!b||![b.left,b.top,b.width,b.height].every(Number.isFinite)||b.left<0||b.top<0||b.width<=0||b.height<=0||
     b.left+b.width>width+.01||b.top+b.height>height+.01)throw Error('分区无可用空间或超出画布 '+JSON.stringify(b));
  return b;
}
export function inset(b,x=6,y=x,canvas){
  if(x<0||y<0)throw Error('内边距不能为负');
  return valid(rect(b.left+x,b.top+y,b.width-2*x,b.height-2*y),canvas);
}
function split(b,weights,gap,vertical,canvas){
  valid(b,canvas);
  if(!Array.isArray(weights)||!weights.length||!Number.isFinite(gap)||gap<0)throw Error('请给出分区比例和非负间隔');
  const sum=weights.reduce((s,x)=>s+length(x,'分区权重'),0);
  const size=length((vertical?b.height:b.width)-(weights.length-1)*gap,'余量')/sum;
  let cursor=vertical?b.top:b.left;
  return weights.map(w=>{
    const r=vertical?rect(b.left,cursor,b.width,w*size):rect(cursor,b.top,w*size,b.height);
    cursor+=w*size+gap;return valid(r,canvas);
  });
}
export const columns=(area,weights,gap=10,canvas)=>split(area,weights,gap,false,canvas);
export const rows=(area,weights,gap=10,canvas)=>split(area,weights,gap,true,canvas);

// A starting point when no exact geometry is required. The split is local
// to one evidence group. Pair with rows()/columns() for mixed layouts.
export function regions(area,relation,{count,weights,axis,gap=12,canvas}={}){
  const defaults={
    comparison:['x',null], sequence:['x',null], process:['y',[1,2.5]],
    primary:['x',[61,39]], mechanism:['x',[55,45]], joint:['y',[67,33]],
    overview:['y',[43,57]], progress:['x',[54,46]]
  };
  if(!Object.hasOwn(defaults,relation))throw Error('先说明信息关系，或直接用 rows / columns');
  const [direction,base]=defaults[relation];
  if(count!==undefined&&(!Number.isInteger(count)||count<1))throw Error('需要真实的组数');
  if(!weights&&!base&&!count)throw Error('并列图或时序图需要实际组数或各组宽度');
  const w=weights??(count?Array(count).fill(1):base);
  if(count&&w.length!==count)throw Error('组数与给定比例不一致');
  const along=axis??direction;
  if(!['x','y'].includes(along))throw Error('分区方向为 x 或 y');
  return (along==='x'?columns:rows)(area,w,gap,canvas);
}

// Keep the font constant. First redistribute a single crowded conditions row.
const estimate=(s,pt)=>Array.from(s).reduce((width,ch)=>width+(
  /[\s.,:;]/.test(ch) ? .33 : /[iIlt1]/.test(ch) ? .44 : /[MW%]/.test(ch) ? .91 : /[ -~]/.test(ch) ? .64 : 1
),0)*pt*4/3;

export function conditionWidths(labels,weights,available=1254,pt=14.5){
  if(!labels.length||(weights&&weights.length!==labels.length))throw Error('条件栏数量不符');
  const w=weights??labels.map(()=>1),sum=w.reduce((s,x)=>s+length(x,'条件权重'),0);
  const plan=w.map(v=>available*v/sum);
  const needs=labels.map(s=>estimate(checkLabel(s),pt)+16);
  if(needs.every((width,i)=>width<=plan[i]))return plan;
  const free=available-needs.reduce((a,b)=>a+b,0);
  if(free<0){
    console.warn('条件行预计无法容纳全部内容，请合并重复条件或将局部条件移到图旁，渲染后复核');
    return plan;
  }
  const excess=plan.map((v,i)=>Math.max(0,v-needs[i])),spare=excess.reduce((s,v)=>s+v,0);
  return needs.map((v,i)=>v+free*excess[i]/spare);
}

export async function openHeu({PresentationFile,FileBlob},fields={}){
  const file=fileURLToPath(asset(HEU.template));
  if(createHash('sha256').update(readFileSync(file)).digest('hex')!==HEU.templateSha256)
    throw Error('首尾页模板已更换，请先核对字段与品牌配置');
  const p=await PresentationFile.importPptx(await FileBlob.load(file));
  if(p.slides.items.length!==2)throw Error('需要仅含首尾页的原生模板');
  const [cover,closing]=p.slides.items;
  const names={15:'文本框 14',16:'TextBox 10',13:'TextBox 6',14:'TextBox 7'};
  for(const [key,values] of Object.entries(fields)){
    const old=HEU.fields[key],shape=cover.shapes.items.find(s=>s.name===names[key]);
    if(!old||!shape||!Array.isArray(values)||old.length!==values.length||values.some(v=>typeof v!=='string'))
      throw Error('未识别的封面字段或分段数不符 '+key);
    // Field runs may include colons and different colours. Keep the native shape.
    for(let i=0;i<values.length;i++)if(old[i]!==values[i])shape.text.replace(old[i],values[i]);
  }
  function finish(){closing.moveTo(p.slides.items.length-1);return p;}
  return {p,cover,closing,file,finish};
}

// Opt-in compatibility for documents originally built with section tabs and bands.
export function createBandedLayout(p,slots,chapters=[],options={}){
  const {brand=HEU,subject='',notice='',navigation='auto',titlePt=26,navPt=14.5}=options;
  const c=brand.palette,face=brand.font;
  if(!Array.isArray(chapters)||new Set(chapters).size!==chapters.length||
      chapters.some(ch=>typeof ch!=='string'||!ch.trim()))throw Error('章名须非空且互异');
  if(!['none','auto','tabs','section'].includes(navigation))throw Error('无效的导航方式');
  const navWidth=t=>Math.max(125,Math.ceil(estimate(t,navPt)+38));
  const total=chapters.reduce((s,t)=>s+navWidth(t)+2,0);
  const mode=navigation==='auto'?(chapters.length<2?'none':(chapters.length<=6&&total<=1250?'tabs':'section')):navigation;
  if(mode==='tabs'&&(!chapters.length||total>1250))throw Error('全章过长，可用简章或省去导航');
  if(mode==='section'&&!chapters.length)throw Error('需要已知章节');
  const master=p.masters.add('学术内页 '+brand.name);
  const layouts=new Map();
  function style(pt,color=c.body,bold=false,align='left',pad=0,vertical='middle',leading){
    return {typeface:face,fontSize:pt+'pt',bold,color,alignment:align,
      insets:typeof pad==='number'?{top:0,bottom:0,left:pad,right:pad}:pad,
      verticalAlignment:vertical,wrap:'square',autoFit:'none',
      ...(leading===undefined?{}:{lineSpacing:leading})};
  }
  function text(scope,name,value,b,pt=16,opts={}){
    valid(b);
    const {color=c.body,bold=false,align='left',pad=0,fill='none',line=blank,vertical='middle',leading,emphasis=[]}=opts;
    const box=scope.shapes.add({name,geometry:'textbox',position:b,fill,line:{...line}});
    box.text=value;
    box.text.style=style(pt,color,bold,align,pad,vertical,leading);
    for(const term of emphasis){
      const {word,ink=c.accent,strong=true}=typeof term==='string'?{word:term}:term;
      if(!word||!value.includes(word))throw Error('强调词不在段落内 '+word);
      const run=box.text.getRange(value.indexOf(word),word.length);
      run.bold=strong;run.fill=ink;
    }
    return box;
  }
  // Rules are structural boundaries, not plotted data or imitation diagrams.
  function rule(scope,from,to,y,{width=1.1,color=c.rule}={}){
    return scope.shapes.add({name:'分隔线',geometry:'line',position:rect(from,y,to-from,0),
      line:{style:'solid',fill:color,width},fill:'none'});
  }
  function panel(slide,label,b,{pt=18,h=32,sub=false,gap=5,align='left',pad=10,fill,color}={}){
    checkLabel(label);valid(b);
    const rest=valid(rect(b.left,b.top+h+gap,b.width,b.height-h-gap));
    text(slide,'Panel heading',label,rect(b.left,b.top,b.width,h),pt,
      {bold:true,align,pad,fill:fill??(sub?c.tint:c.primary),color:color??(sub?c.primary:c.background)});
    return rest;
  }
  function table(slide,b,weights,values,{pt=15,headerPt=pt,firstBold=false,headerFill=c.tint,
      headerColor=c.primary,align='center',accent=[],heights,margin=3,banded=true}={}){
    valid(b);
    const n=values.length,m=weights.length;
    if(!n||!m||values.some(row=>row.length!==m||row.some(s=>s===null||s===undefined||!String(s).trim())))
      throw Error('表格须有完整且等长的行，缺测应说明原因');
    const hh=rows(b,heights??Array(n).fill(1),0);
    if(hh.length!==n)throw Error('行高与数据不匹配');
    const tb=slide.tables.add({...b,columnWidths:columns(b,weights,0).map(a=>a.width),rows:n,columns:m,
      values:values.map(row=>row.map(String))});
    tb.styleOptions={headerRow:false,firstColumn:false,lastColumn:false,totalRow:false,bandedRows:false,bandedColumns:false};
    tb.borders.assign({style:'solid',fill:c.rule,width:.85});
    for(let i=0;i<n;i++){
      tb.rows[i].height=hh[i].height;
      for(let j=0;j<m;j++){
        const cell=tb.getCell(i,j),hi=accent.includes(i+','+j);
        cell.fill=i===0?headerFill:banded&&i%2===0?c.surface:c.background;
        cell.margins={top:0,bottom:0,left:margin,right:margin};cell.anchor='center';
        cell.text.style=style(!i?headerPt:pt,!i?headerColor:hi?c.accent:c.body,!i||hi||(firstBold&&!j),
          i===0?'center':Array.isArray(align)?align[j]:align,0);
      }
    }
    return tb;
  }
  function matrix(s,b,labels,groups,{stub=50,head=28,gap=3,pt=15,corner=''}={}){
    [labels,groups].forEach(list=>{if(!Array.isArray(list)||!list.length)throw Error('须有行列名');list.forEach(checkLabel)});
    const cells=columns(valid(rect(b.left+stub+gap,b.top,b.width-stub-gap,b.height)),labels.map(()=>1),gap);
    const bands=rows(valid(rect(b.left,b.top+head+gap,b.width,b.height-head-gap)),groups.map(()=>1),gap);
    const opt={fill:c.tint,bold:true,align:'center',color:c.body};
    if(corner)text(s,'图组依据',corner,rect(b.left,b.top,stub,head),pt,opt);
    cells.forEach(({left,width},j)=>text(s,'图组列名',labels[j],rect(left,b.top,width,head),pt,opt));
    return bands.map(({top,height},i)=>{
      text(s,'图组行名',groups[i],rect(b.left,top,stub,height),pt,opt);
      return cells.map(({left,width})=>rect(left,top,width,height));
    });
  }
  function page({chapter='',title,aside='',asideWidth=414,conditions=[],weights,source=subject,tag=notice}){
    checkLabel(title);
    if(mode!=='none'&&!chapters.includes(chapter))throw Error('请核对章节与目录');
    const hasBar=mode!=='none',w=1254,l=13,y=hasBar?34:6,th=52;
    const titleWidth=w-(aside?asideWidth+14:0);
    if(estimate(title,titlePt)>titleWidth-4)
      console.warn('页题可能换行，先减小或省去右侧说明并查看渲染结果');
    const key=[mode==='none'?'学术正文':chapter,titleWidth,!!conditions.length].join(' ');
    if(!layouts.has(key)){
      const layout=p.layouts.add(key);layout.setParentLayoutId(master.id);layout.background.fill=c.background;
      if(hasBar){
        let left=l;
        for(const label of mode==='tabs'?chapters:[chapter]){
          const width=navWidth(label),active=label===chapter;
          text(layout,'章节 '+label,label,rect(left,2,width,28),navPt,
            {fill:active?c.primary:c.background,color:active?c.background:c.body,bold:true,align:'center'});
          left+=width+2;
        }
        rule(layout,l,l+w,32,{width:1.6,color:c.primary});
      }
      const heading=slots.defineLayoutSlot(layout,{name:'Title',type:'title',index:0,
        position:valid(rect(l+4,y,titleWidth-4,th)),style:style(titlePt,c.primary,true)});
      if(conditions.length){
        rule(layout,l,l+w,y+th,{width:1});
        rule(layout,l,l+w,y+th+30,{width:1.35,color:c.primary});
      }
      rule(layout,l,l+w,682,{width:1.8,color:c.primary});
      const foot=slots.defineLayoutSlot(layout,{name:'出处与对象',type:'body',index:1,
        position:rect(l+3,684,470,32),style:style(13.5,c.muted,true)});
      const note=slots.defineLayoutSlot(layout,{name:'材料属性',type:'body',index:2,
        position:rect(494,684,450,32),style:style(14,c.primary,true,'center')});
      slots.addSlideNumber(layout,{position:rect(1175,684,88,32),style:style(14,c.primary,true,'right')});
      layouts.set(key,{layout,heading,foot,note});
    }
    const info=layouts.get(key);
    const s=p.slides.add({layoutId:info.layout.id});
    slots.fillLayoutSlot(s,info.heading,title);
    if(source)slots.fillLayoutSlot(s,info.foot,source);
    if(tag)slots.fillLayoutSlot(s,info.note,tag);
    if(aside)text(s,'读图说明',aside,rect(l+w-asideWidth,y+1,asideWidth,th-2),14,
      {color:c.muted,pad:4,align:'right'});
    if(conditions.length){
      const widths=conditionWidths(conditions.map(a=>typeof a==='string'?a:a.text),weights,w);
      const items=columns(rect(l,y+th+1,w,28),widths,0);
      conditions.forEach((a,i)=>{
        const b=items[i];
        const label=typeof a==='string'?a:a.text;
        checkLabel(label);
        text(s,'条件 '+(i+1),label,b,14.5,{align:'center',emphasis:typeof a==='object'?a.emphasis:[]});
        if(i)s.shapes.add({name:'条件分隔',geometry:'line',position:rect(b.left,b.top+5,0,18),
          line:{style:'solid',fill:c.rule,width:1},fill:'none'});
      });
    }
    const top=y+th+(conditions.length?38:5);
    return {s,body:rect(l,top,w,673-top)};
  }
  return {page,text,style,table,panel,rule,matrix,regions,columns,rows,inset,c,face,mode};
}

// Preserve the public import used by existing single-source manuscripts.
export {createBandedLayout as createAcademicLayout};
