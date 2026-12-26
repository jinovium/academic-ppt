"""Inspect PPTX/POTX colours, restore the bundled HEU bookends or compare them.
Only 'restore' writes a new package. It requires a matching HEU working copy;
it never rewrites the original, touches the body or changes the global theme.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import posixpath as pp
import re
import sys
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
BRAND = json.loads((ASSETS / 'heu-brand.json').read_text('utf-8'))
PAIR = ASSETS / BRAND['template']
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'


def require(value, problem):
    if not value:
        raise ValueError(problem)


def relfile(part):
    return pp.join(pp.dirname(part), '_rels', pp.basename(part) + '.rels')


def location(part, rel):
    require(rel.get('TargetMode') != 'External', '首尾页不能依赖外部对象')
    return pp.normpath(pp.join(pp.dirname(part), rel.get('Target'))).lstrip('/')


def relationships(z, part):
    return ET.fromstring(z.read(relfile(part)))


def slides(z):
    pres = 'ppt/presentation.xml'
    root = ET.fromstring(z.read(pres))
    links = {a.get('Id'): location(pres, a) for a in relationships(z, pres)
             if a.get('Type').endswith('/slide')}
    order = [links[n.get('{' + REL + '}id')] for n in root.find('{*}sldIdLst')]
    size = root.find('{*}sldSz')
    return order, [int(size.get(v)) for v in ('cx','cy')]


def sid(sp):
    return sp.find('.//{*}cNvPr').get('id')


def texts(sp):
    return [t.text or '' for t in sp.findall('.//{*}t')]


def inspect(path):
    """Counts direct slide values. Theme aliases and inherited styles need a render."""
    with ZipFile(path) as z:
        pages, size = slides(z)
        result = {'pages':len(pages), 'canvasEmu':size, 'endpoints':[]}
        colors, fonts = Counter(), Counter()
        for n, part in enumerate(pages,1):
            root = ET.fromstring(z.read(part))
            colors.update(a.get('val') for a in root.findall('.//{*}srgbClr') if a.get('val'))
            fonts.update(a.get('typeface') for a in root.iter()
                         if a.tag.split('}')[-1] in ('latin','ea') and a.get('typeface'))
            if n in {1,len(pages)}:
                objs = []
                for sp in root.find('.//{*}spTree'):
                    tag = sp.tag.split('}')[-1]
                    if tag not in ('pic','sp','grpSp','graphicFrame','cxnSp'):
                        continue
                    info = {'id':sid(sp),'kind':tag,'runs':texts(sp)}
                    info['rgb'] = sorted({item.get('val') for item in sp.findall('.//{*}srgbClr')})
                    info['fonts'] = sorted({item.get('typeface') for item in sp.iter() if item.get('typeface')})
                    objs.append(info)
                result['endpoints'].append({'page':n,'objects':objs})
        result['directRGB'] = dict(colors.most_common(10))
        result['directFonts'] = dict(fonts.most_common(10))
        return result


def source_xml(data, fields):
    """Only the exact text nodes in the known, hash-checked source are replaceable."""
    remaining = set(fields)
    def replace(match):
        sp = match.group()
        key = re.search(r'<p:cNvPr id="(\d+)"',sp).group(1)
        if key not in fields:
            return sp
        before = BRAND['fields'][key]
        runs = fields[key]
        require(re.findall('<a:t>(.*?)</a:t>',sp) == before, '原封面字段变化 '+key)
        require(isinstance(runs,list) and len(runs) == len(before)
                and all(isinstance(x,str) and not re.search(r'[\x00-\x1f]',x) for x in runs),
                '请按原字体分段传入单行文本 '+key)
        content = iter(runs)
        remaining.remove(key)
        return re.sub('<a:t>.*?</a:t>',lambda _: '<a:t>'+escape(next(content))+'</a:t>',sp)
    xml = re.sub(r'<p:sp>.*?</p:sp>',replace,data.decode('utf-8'),flags=re.S)
    require(not remaining,'未知封面字段 '+str(remaining))
    return xml.encode('utf-8')


def checked_fields(path):
    fields = json.loads(Path(path).read_text('utf-8-sig'))
    require(isinstance(fields,dict) and set(fields).issubset(BRAND['fields']),
            '仅允许修改已确认的封面字段')
    require({'15','13','14'}.issubset(fields), '请明确题目、汇报人和指导信息，不需要的分段传空字符串')
    for key, runs in fields.items():
        require(isinstance(runs,list) and len(runs)==len(BRAND['fields'][key])
                and all(isinstance(item,str) for item in runs), '请按原文字分段提供字段 '+key)
    require(''.join(fields['15']).strip(),'题目不能为空')
    return fields


def serialize(root, ns):
    ET.register_namespace('',ns)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def endpoints(draft, fields, out=None):
    """Keep original shape XML, transitions, image content and tags, retain new notes."""
    require(sha256(PAIR.read_bytes()).hexdigest() == BRAND['templateSha256'], '首尾页母本已变化，请先检查')
    if out is not None:
        require(Path(out).suffix.lower()=='.pptx' and not Path(out).exists(),'输出须为尚不存在的 PPTX')
    with ZipFile(PAIR) as source, ZipFile(draft) as dest:
        original, size = slides(source)
        pages, actual = slides(dest)
        require(actual == size == BRAND['canvasEmu'] and len(pages)>=2, '页数或画布不匹配')
        replacement = {}
        manifest = ET.fromstring(dest.read('[Content_Types].xml'))
        types = {a.get('PartName'):a.get('ContentType') for a in
                 ET.fromstring(source.read('[Content_Types].xml')) if a.get('PartName')}
        declared = {a.get('PartName'):a.get('ContentType') for a in manifest if a.get('PartName')}
        for i in (0,-1):
            raw, page = original[i], pages[i]
            wanted = source_xml(source.read(raw), fields) if i==0 else source.read(raw)
            before, now = ET.fromstring(wanted), ET.fromstring(dest.read(page))
            def objects(r):
                return [(sid(s),s.tag.split('}')[-1]) for s in r.find('.//{*}spTree')
                        if s.tag.split('}')[-1] not in ('nvGrpSpPr','grpSpPr')]
            require(objects(now)==objects(before),'首尾页的对象类型、标识或顺序不符，请从指定母本导入')
            # Exporters may merge neighbouring runs or remove intentionally empty ones.
            # Compare by shape before restoring, then require exact native XML in verify.
            def contents(root):
                return [(sid(s), ''.join(texts(s))) for s in root.findall('.//{*}sp')]
            require(contents(now)==contents(before),'首尾页文本与字段清单不符，未覆盖现有内容')
            original_links = relationships(source,raw)
            current = relationships(dest,page)
            by_id = {a.get('Id'):a for a in current}
            def kind(a):
                return a.get('Type').rsplit('/',1)[-1]
            require(all(kind(a) in {'image','tags','slideLayout','notesSlide'} for a in current),
                    '检测到额外关系，请先检查首尾页')
            for a in original_links:
                source_part = location(raw,a)
                k = kind(a)
                if k=='tags':
                    target = source_part
                    source_data = source.read(target)
                    require(target not in dest.namelist() or dest.read(target)==source_data, '标记冲突 '+target)
                    replacement[target] = source_data
                    mime = types['/'+target]
                    if '/'+target not in declared:
                        ET.SubElement(manifest,'{'+TYPES+'}Override',PartName='/'+target,ContentType=mime)
                    else:
                        require(declared['/'+target]==mime,'标记类型不符')
                else:
                    candidates = [location(page,t) for t in current if kind(t)==k]
                    if k=='image':
                        candidates = [s for s in candidates if dest.read(s)==source.read(source_part)]
                    require(len(set(candidates))==1,'原关系未保留 '+source_part)
                    target = candidates[0]
                a.set('Target',pp.relpath(target,pp.dirname(page)))
                if out is None:
                    cur = by_id.get(a.get('Id'))
                    require(cur is not None and kind(cur)==k and location(page,cur)==target,
                            '首尾页关系变化 '+source_part)
                    require(target in dest.namelist(),'缺少引用目标 '+target)
            if out is None:
                require(dest.read(page)==wanted, '原生首尾页 XML 在字段以外发生变化 '+page)
                require(len(current)==len(original_links),'首尾页引用数有误')
            replacement[page] = wanted
            replacement[relfile(page)] = serialize(original_links,'http://schemas.openxmlformats.org/package/2006/relationships')
        if out is not None:
            replacement['[Content_Types].xml'] = serialize(manifest,TYPES)
            with ZipFile(out,'x',compression=ZIP_DEFLATED) as z:
                for part in dest.namelist():
                    if part not in replacement:
                        z.writestr(part,dest.read(part))
                for part,data in replacement.items():
                    z.writestr(part,data)
    if out is not None:
        return endpoints(out,fields)
    return {'pages':len(pages),'matchedBookends':True,'title':fields['15'][0],'canvasEmu':actual}


def compare_renders(draft, fields, cover, closing, original=None):
    """Compare two matched exports. Requires Pillow only for the optional pixel check."""
    try:
        from PIL import Image, ImageChops
    except ImportError as exc:
        raise ValueError('像素比对需要 Pillow，可用已有演示环境的 Python') from exc
    report = endpoints(draft, fields)
    reference = Path(original) if original else PAIR
    expected = BRAND['sourceSha256'] if original else BRAND['templateSha256']
    require(sha256(reference.read_bytes()).hexdigest()==expected, '原稿版本不符，请按新模板单独核对')
    with ZipFile(reference) as source:
        order,(cx,cy) = slides(source)
        root = ET.fromstring(source.read(order[0]))
    changes = [sp for sp in root.findall('.//{*}sp')
               if sid(sp) in fields and texts(sp)!=fields[sid(sp)]]
    dimensions = None
    for label,pair in [('cover',cover),('closing',closing)]:
        left,right = map(Path,pair)
        require(not left.samefile(right), '请分别提供原稿和成品的图片')
        with Image.open(left) as a, Image.open(right) as b:
            if dimensions is None:
                dimensions = a.size
            w,h = dimensions
            require(a.size==b.size==dimensions and abs(h-w*cy/cx)<=1, '两份首尾渲染图须同尺寸且符合画布比例')
            channels = ImageChops.difference(a.convert('RGB'), b.convert('RGB')).split()
            diff = ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
        # Exclude only the transformed bounds of fields whose original runs changed.
        # No margin: even a few pixels from an overflowing caption should be flagged.
        excluded = {}
        if label=='cover':
            for sp in changes:
                key = sid(sp)
                xf = sp.find('{*}spPr/{*}xfrm')
                require(xf is not None and not int(xf.get('rot','0')), '字段旋转或无独立坐标 '+key)
                off,ext = xf.find('{*}off'),xf.find('{*}ext')
                x,y = int(off.get('x')),int(off.get('y'))
                rw,rh = int(ext.get('cx')),int(ext.get('cy'))
                box = (x*w//cx, y*h//cy, ((x+rw)*w+cx-1)//cx, ((y+rh)*h+cy-1)//cy)
                excluded[key] = {'box':box,'changedPixels':sum(diff.crop(box).histogram()[1:])}
                diff.paste(0,box)
        report[label] = {'size':dimensions, 'changedFields':excluded,
                         'outsidePixels':sum(diff.histogram()[1:]), 'differenceBox':diff.getbbox()}
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    for action in ['inspect','restore','verify','compare']:
        command=sub.add_parser(action)
        command.add_argument('pptx',type=Path)
        if action!='inspect':
            command.add_argument('--fields',required=True)
        if action=='restore':
            command.add_argument('--output',required=True,type=Path)
        if action=='compare':
            command.add_argument('--cover',nargs=2,required=True,metavar=('BEFORE','AFTER'))
            command.add_argument('--closing',nargs=2,required=True,metavar=('BEFORE','AFTER'))
            command.add_argument('--original',type=Path,help='若参考图来自已登记的 28 页原稿，传入其路径')
    args=parser.parse_args()
    if args.action=='inspect':
        report=inspect(args.pptx)
    elif args.action=='compare':
        report=compare_renders(args.pptx,checked_fields(args.fields),args.cover,args.closing,args.original)
    else:
        report=endpoints(args.pptx,checked_fields(args.fields),getattr(args,'output',None))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if args.action=='compare':
        require(not any(report[k]['outsidePixels'] for k in ['cover','closing']),
                '字段外出现像素差异，请查换行、溢出、首尾页、渲染环境和字体')
        require(all(row['changedPixels'] for row in report['cover']['changedFields'].values()),
                '实际替换的字段未出现可见变化，核对导出版本和文字显示')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,ET.ParseError,BadZipFile) as exc:
        sys.exit('模板检查失败  '+str(exc))
