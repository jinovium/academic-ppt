"""按放映顺序盘点原生 PPTX 备注、来源和时长。只读，不渲染或执行嵌入文件。"""
import argparse
import math
import posixpath as pp
import re
import sys
import zipfile
from urllib.parse import unquote
from xml.etree import ElementTree as ET

TIMING = re.compile(r'建议用时\s*[:：]?\s*(\d+)\s*秒')
SOURCE = re.compile(r'^(?:sources?|来源|资料来源)\s*(?:[：:]\s*(.*))?$',re.I)
FACTORS = re.compile(r'不同(航速|速度|迎角|攻角|入水速度|入水角度?|粒子间距|网格尺寸|水深|波高|吃水|载荷|频率)')
PLACEHOLDER = re.compile(r'请输入|单击此处|单击添加|在此输入|点击输入|此处输入|教师姓名|学术报告题目|指导老师[：:]\s*知行微思工作室|答辩人[：:]\s*(?:小薇|姓名)')
EMPTY = re.compile(r'^(?:无|暂无|待补.*|待定|无来源|略|未提供|待核.*|未知|none|null|n/?a|todo.*|[.\-—…\s]*)$',re.I)

def as_xml(z, part):
    return ET.fromstring(z.read(part))

def links(z, part):
    folder,name = pp.split(part)
    rels=pp.join(folder,'_rels',name+'.rels')
    if rels not in z.namelist():
        return {}
    return {r.get('Id'):(r.get('Type','').split('/')[-1],
            pp.normpath(pp.join(folder,unquote(r.get('Target')))).lstrip('/'))
            for r in as_xml(z,rels) if r.get('TargetMode')!='External'}

def paragraphs(node):
    for p in node.findall('.//{*}p'):
        value=''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
        if value:
            yield value

def placeholder(shape):
    ph=shape.find('.//{*}ph')
    return ph.get('type','obj') if ph is not None else ''

def source_present(lines):
    active=False
    for line in lines:
        match=SOURCE.fullmatch(line)
        if match:
            active=True
            line=(match.group(1) or '').strip()
        elif re.fullmatch(r'Notes|备注|讲者备注|讲稿',line,re.I):
            active=False
        line=line.lstrip('•·- \t')
        if active and line and not EMPTY.fullmatch(line) and not TIMING.match(line):
            return True
    return False

def inspect_deck(z):
    base='ppt/presentation.xml'
    order=as_xml(z,base).find('{*}sldIdLst')
    rels=links(z,base)
    if order is None or not len(order):
        raise ValueError('未找到放映页序')
    for n,element in enumerate(order,1):
        rid=next((v for k,v in element.attrib.items() if k.endswith('}id')),None)
        kind,path=rels[rid]
        if kind!='slide':
            raise ValueError('页序中存在无效关系')
        slide=as_xml(z,path)
        hidden=slide.get('show','1').lower() in ('0','false','off')
        title=''
        texts=list(paragraphs(slide))
        for sp in slide.findall('.//{*}sp'):
            tag=sp.find('.//{*}cNvPr')
            name=tag.get('name','') if tag is not None else ''
            if placeholder(sp) in ('title','ctrTitle') or name.lower() in ('title','页题') or name.startswith('结论标题'):
                title=' '.join(paragraphs(sp))
                if title:
                    break
        title=title or next((v for v in texts if not v.isdecimal()),'无可读页题')
        lines=[]
        for kind,target in links(z,path).values():
            if kind=='notesSlide':
                for shape in as_xml(z,target).findall('.//{*}sp'):
                    if placeholder(shape)=='body':
                        lines.extend(paragraphs(shape))
        times=TIMING.findall('\n'.join(lines))
        seconds=int(times[0]) if len(times)==1 and int(times[0])>0 else None
        factors={v.replace('攻角','迎角') for t in texts for v in FACTORS.findall(re.sub(r'\s','',t))}
        review=[]
        primary={v.replace('攻角','迎角') for v in FACTORS.findall(re.sub(r'\s','',title))}
        if len(primary)==1 and factors-primary:
            review.append('核对页题、图例与控制变量（'+'、'.join(sorted(factors))+'）')
        if PLACEHOLDER.search('\n'.join(texts)):
            review.append('核对模板残留')
        yield n,hidden,title,seconds,source_present(lines),bool(lines),review

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pptx')
    parser.add_argument('--main-end',type=int,help='主讲末页的文件序号，封面起从 1 数，含隐藏页')
    parser.add_argument('--minutes',type=float,help='主讲净时限，分钟。缺失或重复用时也会报错')
    parser.add_argument('--evidence',type=int,nargs='+',default=[],help='要求备注有来源的文件页码')
    args=parser.parse_args()
    if args.minutes is not None and (not math.isfinite(args.minutes) or args.minutes<=0):
        parser.error('分钟数必须为正且有限')
    try:
        with zipfile.ZipFile(args.pptx) as z:
            pages=list(inspect_deck(z))
    except (OSError, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, RuntimeError) as exc:
        parser.error('无法读取有效 PPTX 结构，'+str(exc))
    end=len(pages) if args.main_end is None else args.main_end
    if not all(1<=v<=len(pages) for v in [end]+args.evidence):
        parser.error('页码须在 1 至 %d 之间'%len(pages))
    total=count=hidden_count=0
    missing=[]
    errors=[]
    for n,hide,title,seconds,source,notes,review in pages:
        main_slide=n<=end and not hide
        label='隐藏' if hide else ('主讲' if main_slide else '备份')
        hidden_count+=int(hide)
        if main_slide:
            count+=1
            if seconds is None:
                missing.append(str(n))
            else:
                total+=seconds
        if n in args.evidence and not source:
            errors.append(f'第 {n} 页备注缺少有效来源段')
        timing=f'{seconds} 秒' if seconds else '未标时'
        info='有来源段' if source else ('有备注' if notes else '无正文备注')
        print(f'{n:02d}  {label}  {timing}  {info}  {title[:54]}')
        for flag in review:
            print(f'    提醒  第 {n} 页{flag}')
    print(f'共 {len(pages)} 页，主讲 {count} 页，备份 {len(pages)-count-hidden_count} 页，隐藏 {hidden_count} 页。')
    if not count:
        errors.append('指定范围内无可见主讲页')
    if missing:
        message='主讲用时不完整，检查第 '+'、'.join(missing)+' 页。已标注部分合计 '+str(total)+' 秒'
        if args.minutes is not None:
            errors.append(message)
        else:
            print(message)
    else:
        print(f'主讲预算 {total//60} 分 {total%60} 秒（{total} 秒，未实测）')
    if args.minutes is not None:
        left=args.minutes*60-total
        if left<0:
            errors.append(f'已标用时超出时限 {-left:g} 秒')
        elif not missing:
            print(f'剩余 {left:g} 秒')
    for msg in errors:
        print('未通过  '+msg)
    return int(bool(errors))

if __name__=='__main__':
    sys.exit(main())
