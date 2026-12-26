"""Read-only PPTX/POTX audit. Does not render, execute macros, or fetch external links."""
import argparse
from collections import Counter
from io import BytesIO
from math import cos, radians, sin
import posixpath as pp
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
from template import REL, slides, relfile, relationships

MATH = 'http://schemas.openxmlformats.org/officeDocument/2006/math'


def local(item):
    return item.tag.rsplit('}',1)[-1]


def target(part, link):
    name = unquote(link.get('Target','').partition('#')[0])
    return pp.normpath(pp.join(pp.dirname(part), name)).lstrip('/')


def bounds(node):
    """Outer boxes in slide coordinates. Layout placeholders without transforms are inherited."""
    xfrm = node.find('{*}spPr/{*}xfrm')
    if xfrm is None:
        xfrm = node.find('{*}grpSpPr/{*}xfrm')
    if xfrm is None:
        xfrm = node.find('{*}xfrm')
    if xfrm is None:
        return
    off, ext = xfrm.find('{*}off'),xfrm.find('{*}ext')
    if off is None or ext is None:
        return
    x,y = int(off.get('x')),int(off.get('y'))
    w,h = int(ext.get('cx')),int(ext.get('cy'))
    angle = radians(int(xfrm.get('rot',0))/60000)
    half_w = (abs(w*cos(angle))+abs(h*sin(angle)))/2
    half_h = (abs(h*cos(angle))+abs(w*sin(angle)))/2
    return (x+w/2-half_w,y+h/2-half_h,x+w/2+half_w,y+h/2+half_h)


def inspect(path, count=None, workbook=False, demo=False):
    issues, review, lines=[],[],[]
    with ZipFile(path) as z:
        names=set(z.namelist())
        if len(names)!=len(z.namelist()) or z.testzip():
            raise ValueError('文件存在重名部件或损坏')
        order, (w,h)=slides(z)
        if not order or (count is not None and len(order)!=count):
            issues.append(f'放映顺序中有 {len(order)} 页，核对预期页数')
        for name in sorted(names):
            if not name.endswith('.rels'):
                continue
            base=pp.dirname(pp.dirname(name))
            for link in ET.fromstring(z.read(name)):
                if link.get('TargetMode')=='External':
                    continue
                part=target(pp.join(base,'source'),link)
                if part not in names:
                    issues.append(f'{name} 缺少目标 {part}')
        for i,part in enumerate(order,1):
            root=ET.fromstring(z.read(part))
            links={a.get('Id'):a for a in relationships(z,part)} if relfile(part) in names else {}
            stats=Counter()
            for item in root.iter():
                for k,v in item.attrib.items():
                    if not k.startswith('{'+REL+'}'):
                        continue
                    if v and v not in links:
                        issues.append(f'第 {i} 页缺少对象引用 {v}')
                    elif v and links[v].get('TargetMode')=='External' and local(item) in ('blip','videoFile','audioFile'):
                        review.append(f'第 {i} 页依赖外部媒体')
            for n in root.find('.//{*}spTree'):
                if local(n) not in ('sp','pic','graphicFrame','grpSp','cxnSp'):
                    continue
                b=bounds(n)
                if b and (min(b[0],b[1]) < -9525 or b[2]>w+9525 or b[3]>h+9525):
                    info=n.find('.//{*}cNvPr')
                    obj=info.get('name') if info is not None else '?'
                    review.append(f'第 {i} 页 {obj} 旋转后外框超出画布，请检查是否有意出血')
            for pic in root.findall('.//{*}pic'):
                blip=pic.find('.//{*}blip')
                if blip is None or not (blip.get('{'+REL+'}embed') or blip.get('{'+REL+'}link')):
                    issues.append(f'第 {i} 页图片没有媒体引用')
            stats['图']=len(root.findall('.//{*}pic'))
            stats['文本']=sum(any((t.text or '').strip() for t in n.findall('.//{*}t'))
                              for n in root.findall('.//{*}sp'))
            stats['公式']=len(root.findall('.//{'+MATH+'}oMath'))
            for tb in root.findall('.//{*}tbl'):
                stats['表']+=1
                for row in tb.findall('{*}tr'):
                    for cell in row.findall('{*}tc'):
                        if cell.get('vMerge') or cell.get('hMerge') or cell.find('.//{*}blip') is not None:
                            continue
                        txt=''.join(t.text or '' for t in cell.findall('.//{*}t')).strip()
                        if not txt or re.fullmatch('待填|待补|TODO|TBD|请输入.*',txt,re.I):
                            review.append(f'第 {i} 页表 {stats["表"]} 有空白或占位单元格，确认是否为真实缺测')
            for ref in root.findall('.//{*}chart'):
                stats['图表']+=1
                entry=links.get(ref.get('{'+REL+'}id'))
                if entry is None or entry.get('TargetMode')=='External':
                    issues.append(f'第 {i} 页缺少内部图表')
                    continue
                chart=target(part,entry)
                if chart not in names:
                    continue
                data=ET.fromstring(z.read(chart))
                ext=data.find('.//{*}externalData')
                records=relationships(z,chart) if relfile(chart) in names else []
                book=next((q for q in records if ext is not None and
                           q.get('Id')==ext.get('{'+REL+'}id') and q.get('TargetMode')!='External'
                           and q.get('Type','').endswith('/package')),None)
                if book is None:
                    (issues if workbook else review).append(f'第 {i} 页图表 {stats["图表"]} 无内嵌工作簿')
                    continue
                name=target(chart,book)
                if name in names and name.lower().endswith(('.xlsx','.xlsm')):
                    with ZipFile(BytesIO(z.read(name))) as x:
                        if x.testzip() or 'xl/workbook.xml' not in x.namelist():
                            issues.append(f'第 {i} 页工作簿损坏')
                        else:
                            stats['工作簿']+=1
                else:
                    (issues if workbook else review).append(f'第 {i} 页需另查工作簿格式')
            if demo and 1<i<len(order):
                body=''.join(t.text or '' for t in root.findall('.//{*}t'))
                if '排版示例，非科研结果' not in body:
                    issues.append(f'第 {i} 页缺少演示标记')
            if not stats['文本'] and stats['图'] and not stats['图表'] and not stats['表']:
                review.append(f'第 {i} 页仅发现图像，检查是否整页贴图')
            lines.append(f'{i:02d}  '+'  '.join(f'{k} {stats[k]}' for k in ['文本','图','表','图表','工作簿','公式']))
    return lines,list(dict.fromkeys(issues)),list(dict.fromkeys(review))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--pages',type=int,help='预期页数，包含首尾及隐藏页')
    parser.add_argument('--workbooks',action='store_true',help='本次所有常规图表都需要内嵌工作簿')
    parser.add_argument('--demo',action='store_true',help='本次封面与结束页之间的正文须有演示标记')
    args=parser.parse_args()
    lines,issues,review=inspect(args.path,args.pages,args.workbooks,args.demo)
    print(*lines,sep='\n')
    for problem in issues:
        print('问题　'+problem)
    for problem in review:
        print('复核　'+problem)
    print(f'{len(issues)} 个结构问题，{len(review)} 项需复核。另看母版、组合内部、实际换行和科研内容。')
    return int(bool(issues))


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,ET.ParseError,BadZipFile) as exc:
        sys.exit('读取失败  '+str(exc))
