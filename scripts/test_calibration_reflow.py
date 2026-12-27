"""只读对照九类构图库回修前后的两份 PPTX。通用结构检查、实渲和读图另做。"""
import argparse
from collections import Counter
from math import exp, isclose
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from compare_evidence import canonical_num, compare, content, inspect_page
from rehearse import links, paragraphs
from template import slides


def read_deck(path):
    with ZipFile(path) as z:
        order, _ = slides(z)
        if len(order) != 11:
            raise ValueError('请提供带首尾页的九类构图校准稿')
        return {n: inspect_page(z, part, '证据/') for n, part in enumerate(order[1:-1], 2)}


def charts(page):
    """比较原生 XY 点列、误差棒及工作簿数值，不锁定标题、图例措辞或画法。"""
    def points(data):
        return tuple((kind, tuple((i, canonical_num(v)) for i, v in pts), literals)
                     for kind, pts, literals in data if kind != 'tx')

    result = Counter()
    for series, _, books in page['图表与工作簿'].elements():
        curves = tuple((points(data), errors) for data, _, errors in series)
        cells = tuple((sheet, addr, canonical_num(value), formula)
                      for book in books for sheet, addr, value, formula in book
                      if formula or isinstance(canonical_num(value), float))
        result[curves, cells] += 1
    return result


def rows(page):
    """保留同一行的定量关系，允许更改表头及分析列。"""
    result = Counter()
    for table in page['表格'].elements():
        for row in table:
            cells = (''.join(cell.split()).replace('−', '-') for cell in row)
            values = tuple(x for x in cells if re.fullmatch(r'[+-]?\d+(?:\.\d+)?%?|\d+×\d+', x))
            if values:
                result[values] += 1
    return result


def profiles(page):
    """P04 按中心线原场复算剖面。允许重新采样及保留到 0.01 kPa 的舍入。"""
    found = set()
    for series, _, books in page['图表与工作簿']:
        # 生成器以 XY 顺序写入每一对样点，工作簿可比缓存少几位浮点尾数。
        cells = [v for book in books for _, _, raw, _ in book
                 if isinstance(v := canonical_num(raw), float)]
        cached, matched = [], set()
        for data, _, _ in series:
            xy = {kind: dict(pts) for kind, pts, _ in data}
            xs, ys = xy.get('xVal', {}), xy.get('yVal', {})
            if not xs or xs.keys() != ys.keys():
                continue
            points = [(float(x), float(ys[i])) for i, x in xs.items()]
            cached.extend(v for pair in points for v in pair)
            # 图可使用相对峰线距离或绝对板长坐标。
            center = 0 if min(points)[0] < 0 else 300
            if min(points)[0] < center < max(points)[0]:
                for case, peak, width in (('A', 100, 50), ('B', 50, 100)):
                    if all(isclose(y, peak * exp(-((x-center)/width)**2), abs_tol=.005)
                           for x, y in points):
                        matched.add(case)
        if len(cells) == len(cached) and all(isclose(a, b) for a, b in zip(cells, cached)):
            found.update(matched)
    return found


def review(before, after):
    old, new = read_deck(before), read_deck(after)
    for n in (2, 3, 4, 5, 9):
        expected = charts(old[n])
        if not expected or expected - charts(new[n]):
            yield f'P{n:02} 原曲线、误差棒或内嵌工作簿数值缺失或改变'
    for n in (2, 3, 5, 6, 9):
        missing = rows(old[n]) - rows(new[n])
        if missing:
            yield f'P{n:02} 原生表格请核对数据行 {list(missing)}'
    for n in (2, 3, 5, 7):
        if old[n]['图片'] - new[n]['图片']:
            yield f'P{n:02} 原图或裁切范围有变化，请核对'
    if not any(name == 'fig_geometry.png' and not crop for _, crop, name in new[6]['图片']):
        yield 'P06 缺少未裁切的几何图'
    if old[6]['公式'] - new[6]['公式'] or not old[6]['公式']:
        yield 'P06 原生方程缺失或结构改变'

    # P04 的复合图需要拆分，排除共用页眉校标。
    original = old[4]['图片'] - old[8]['图片']
    revised = new[4]['图片'] - new[8]['图片']
    if not revised or {p[0] for p in original} & {p[0] for p in revised}:
        yield 'P04 压差场主图缺失或仍沿用旧复合图'
    if profiles(new[4]) != {'A', 'B'}:
        yield 'P04 原生剖面缺失或与中心线解析值不符'

    with ZipFile(after) as z:
        order, _ = slides(z)
        for n, part in enumerate(order[1:-1], 2):
            root = ET.fromstring(z.read(part))
            labels = {sp.find('.//{*}cNvPr').get('name'): content(sp)
                      for sp in root.findall('.//{*}sp') if content(sp)}
            # 只检查明确的收束标签，不按页底位置、分析字数或表格名称判定。
            if any(re.match(r'^(?:本页认识|本页小结|关键结论|Takeaway)(?:[：:]|$)', t, re.I)
                   for t in labels.values()) or '底栏/机理收束' in labels:
                yield f'P{n:02} 仍含固定总结标签'
            if r'\n' in content(root):
                yield f'P{n:02} 检查可见的换行转义字符'
            text = ''.join(content(root).split())
            if n == 7:
                for tag in '①②③④':
                    if not labels.get('说明/' + tag):
                        yield f'P07 缺少锚点 {tag} 的可编辑说明'
                if '21%能量' in text:
                    yield 'P07 压力面积分无法支持旧稿的能量占比'
            if n == 8:
                routes = ''.join(row[0] for table in new[8]['表格'] for row in table if row)
                notes = ''.join(line for kind, target in links(z, part).values() if kind == 'notesSlide'
                                for line in paragraphs(ET.fromstring(z.read(target))))
                if not all(t in routes for t in ('Wagner', 'VOF', 'SPH', '闭式')):
                    yield 'P08 原生矩阵未覆盖原来的四类建模路线'
                if '示意' not in text or '示意' not in notes:
                    yield 'P08 正文和备注须说明文献分类为结构示意'
            if n == 9 and ('t=8,16ms,-0.63' in text.replace('，', ',').replace('−', '-') or '≤0.015kN' in text):
                yield 'P09 核对旧稿残差误读，120 mm 时最大绝对残差在 2 ms，30 mm 时为 0.0153 kN'
            if n == 10:
                tasks = {v[:2] for v in labels.values() if re.match(r'^[ABC][1-4](?:\D|$)', v)}
                for lane in 'ABC':
                    if not all(f'{lane}{i}' in tasks for i in range(1, 5)):
                        yield f'P10 缺少泳道 {lane} 的阶段任务'
                if re.search(r'(?:19|20)\d{2}(?:年|[-/.]\d)|\d+月\d+日', text):
                    yield 'P10 原计划无日历日期，请核对新增日期的依据'
                if '首尾0像素差且全检通过' in text or '恒等式与量纲100%闭合' in text:
                    yield 'P10 请区分计划中的核对项目与已有检验结果'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', help='回修前的九类白底构图')
    parser.add_argument('after', help='回修后的九类白底构图')
    args = parser.parse_args()
    compare(args.after, [[2, 3]], require_text=True, require_claim_title=True)
    issues = list(review(args.before, args.after))
    if issues:
        raise ValueError('\n'.join(issues))
    print('九类校准稿证据对照通过。重绘图、文字含义、泳道依赖和渲染效果请逐页复核。')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError) as exc:
        sys.exit(f'需核对\n{exc}')
