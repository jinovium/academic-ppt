"""Read-only equality checks for repeated material across visual variants of a PPTX."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from template import REL, relationships, relfile, slides, texts
from check_deck import MATH, local, target

R = '{' + REL + '}'
M = '{' + MATH + '}'
C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'


def plain(value):
    return ' '.join(value.split())


def content(node):
    return plain(''.join(texts(node)))


def linked(z, part, rid):
    if rid and relfile(part) in z.namelist():
        for rel in relationships(z, part):
            if rel.get('Id') == rid and rel.get('TargetMode') != 'External':
                return target(part, rel)
    raise ValueError(f'{part} 含外部或未解析对象，需另查原件')


def formula(n):
    """Preserve order, math operators, fractions, scripts, limits and delimiters."""
    children = tuple(formula(x) for x in n if x.tag.startswith(M) and
                     local(x) not in ('ctrlPr', 'rPr', 'oMathParaPr'))
    return local(n), n.get(M + 'val'), plain(n.text or ''), children


def workbook(data):
    """Compare cell values and formulas, not styles, timestamps or workbook bytes."""
    with ZipFile(BytesIO(data)) as book:
        names = sorted(k for k in book.namelist() if re.fullmatch(r'xl/worksheets/[^/]+\.xml', k))
        shared = []
        if 'xl/sharedStrings.xml' in book.namelist():
            shared = [content(si) for si in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        if not names:
            raise ValueError('不能读取图表工作簿，请人工复核')
        result = []
        for name in names:
            for cell in ET.fromstring(book.read(name)).findall('.//{*}sheetData/{*}row/{*}c'):
                v, f = cell.findtext('{*}v'), cell.findtext('{*}f')
                if cell.get('t') == 's':
                    v = shared[int(v)]
                elif cell.get('t') == 'inlineStr':
                    v = content(cell)
                if v is not None or f is not None:
                    result.append((name, cell.get('r'), v, f))
        return tuple(result)


def series(ser):
    keys = ('tx', 'cat', 'val', 'xVal', 'yVal', 'bubbleSize')
    data = []
    for src in ser:
        if local(src) not in keys:
            continue
        pts = tuple((v.get('idx'), v.findtext(C+'v')) for v in src.iter(C+'pt'))
        literals = tuple(v.text for v in src.findall(C+'v'))
        if not pts and not literals:
            raise ValueError('发现空序列或无缓存引用，请对照源文件另查')
        data.append((local(src), pts, literals))
    # Width and grid styling may vary. Series encodings must still identify the same thing.
    codes = tuple((local(x), x.get('val')) for x in ser.iter() if local(x) in
                  ('srgbClr', 'schemeClr', 'prstClr', 'prstDash', 'symbol', 'smooth'))
    return tuple(data), codes


def chart(z, part):
    root = ET.fromstring(z.read(part))
    data = tuple(series(x) for x in root.iter(C+'ser'))
    if not data:
        raise ValueError('图表没有常规数据序列，需人工核查')
    axes = []
    for ax in root.iter(C+'valAx'):
        props = tuple((local(v), v.get('val')) for v in ax.iter()
                      if local(v) in ('min', 'max', 'orientation', 'logBase', 'axPos'))
        axes.append((props, content(ax)))
    books = tuple(workbook(z.read(linked(z, part, x.get(R+'id')))) for x in root.iter(C+'externalData'))
    return data, tuple(axes), books


def inspect_page(z, part, prefix):
    root = ET.fromstring(z.read(part))
    sections = {k: Counter() for k in ('标记文字', '表格', '公式', '图片', '图表与工作簿')}
    for sp in root.findall('.//{*}sp'):
        name = sp.find('.//{*}cNvPr')
        name = name.get('name', '') if name is not None else ''
        if name.startswith(prefix):
            value = content(sp)
            if not value or not name[len(prefix):].strip():
                raise ValueError(f'{part} 证据文字或标识为空')
            sections['标记文字'][name, value] += 1
    for tbl in root.findall('.//{*}tbl'):
        values = tuple(tuple(content(cell) for cell in row.findall('{*}tc'))
                       for row in tbl.findall('{*}tr'))
        sections['表格'][values] += 1
    for expr in root.iter(M+'oMath'):
        sections['公式'][formula(expr)] += 1
    for pic in root.findall('.//{*}pic'):
        ref = pic.find('.//{*}blip')
        if ref is None:
            raise ValueError('未识别的图片，需另行核对')
        src = linked(z, part, ref.get(R+'embed'))
        crop = pic.find('.//{*}srcRect')
        attrs = tuple(sorted(crop.attrib.items())) if crop is not None else ()
        label = pic.find('.//{*}cNvPr')
        desc = label.get('descr', '') if label is not None else ''
        sections['图片'][sha256(z.read(src)).digest(), attrs, plain(desc)] += 1
    for ref in root.iter(C+'chart'):
        sections['图表与工作簿'][chart(z, linked(z, part, ref.get(R+'id')))] += 1
    return sections


def compare(path, groups, prefix='证据/', require_text=False):
    if not prefix.strip():
        raise ValueError('证据标记前缀不能为空')
    with ZipFile(path) as z:
        order, _ = slides(z)
        for group in groups:
            if len(group) < 2 or len(set(group)) != len(group) or any(i < 1 or i > len(order) for i in group):
                raise ValueError('每组至少给出两个互异的有效放映页码')
            base = inspect_page(z, order[group[0]-1], prefix)
            if not any(base.values()):
                raise ValueError(f'第 {group[0]} 页未识别到可比证据')
            if not base['标记文字']:
                if require_text:
                    raise ValueError(f'第 {group[0]} 页缺少标记文字')
                print('未标记分析与限定文字，请单独核查。')
            for i in group[1:]:
                other = inspect_page(z, order[i-1], prefix)
                differences = [key for key in base if base[key] != other[key]]
                if differences:
                    raise ValueError(f'第 {group[0]} 与 {i} 页存在差异  ' + '、'.join(differences))
            counts = '，'.join(f'{k} {sum(v.values())}' for k, v in base.items() if v)
            print('第 ' + '、'.join(map(str, group)) + ' 页所检内容相同。每页' + counts + '。')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('deck')
    cli.add_argument('--group', type=int, nargs='+', required=True, action='append', metavar='PAGE')
    cli.add_argument('--prefix', default='证据/')
    cli.add_argument('--require-text', action='store_true')
    args = cli.parse_args()
    compare(args.deck, args.group, args.prefix, args.require_text)
    print('请另查原始数据、图例对应、未标记文字、备注和实际渲染。')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, IndexError, BadZipFile, OSError, ET.ParseError) as exc:
        sys.exit(f'需核对  {exc}')
