"""只读回查计划与生成的 PPTX 正文，另用 check_deck.py 检查包结构和工作簿。"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from math import isclose
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from PIL import Image

from check_deck import MATH, bounds, local
from compare_evidence import linked, plain, workbook
from compositions_py import compose_body, split_cols, split_rows
from rehearse import links, placeholder
from template import REL, slides, texts

MATH_TAG = '{' + MATH + '}oMath'
PX = 9525  # Design units at 96 dpi.


def compact(value):
    return ''.join(str(value).split())


def content(node):
    return compact(''.join(texts(node)))


def notes(z, refs):
    for kind, part in refs.values():
        if kind == 'notesSlide':
            root = ET.fromstring(z.read(part))
            return ''.join(content(s) for s in root.findall('.//{*}sp') if placeholder(s) == 'body')
    return ''


def check_pictures(base, page, pictures, issue):
    planned = list(page.get('images', []))
    if page.get('scale'):
        planned.append(page['scale'])
    expected = Counter()
    for item in planned:
        digest = item['sha256'].lower()
        if sha256((base / item['file']).read_bytes()).hexdigest() != digest:
            issue('源图片与计划哈希不符 ' + item['file'])
        expected[digest] += 1
    actual = Counter()
    placed = []
    for name, pic, data in pictures:
        digest = sha256(data).hexdigest()
        actual[digest] += 1
        placed.append((digest, bounds(pic)))
        crop = pic.find('.//{*}srcRect')
        if crop is not None and any(float(v) for v in crop.attrib.values()):
            issue(f'{name} 原图发生裁切')
        ext = pic.find('{*}spPr/{*}xfrm/{*}ext')
        if ext is not None:
            with Image.open(BytesIO(data)) as im:
                w, h = int(ext.get('cx')), int(ext.get('cy'))
                if min(w, h) <= 0 or abs(w * im.height / (h * im.width) - 1) > .005:
                    issue(f'{name} 宽高比与原图不符')
    if actual != expected:
        missing = [item['file'] for item in planned if item['sha256'].lower() in expected - actual]
        issue(f'嵌入图片哈希或数量不同，缺失 {missing}，多出 {sum((actual - expected).values())} 张')
    return placed


def in_zone(box, zone):
    """Test actual shape centres, independent of XML stacking order and shape names."""
    if not box:
        return False
    x, y, w, h = zone
    cx, cy = ((box[i]+box[i+2]) / (2*PX) for i in (0, 1))
    return x <= cx <= x+w and y <= cy <= y+h


def centered(box, zone):
    """A caption spanning several frames must follow their midpoint, not just share a row."""
    if not in_zone(box, zone):
        return False
    x, y, w, h = zone
    cx, cy = ((box[i]+box[i+2]) / (2*PX) for i in (0, 1))
    return max(abs(cx-x-w/2), abs(cy-y-h/2)) <= 2


def check_phases(page, cells, labels, issue):
    cols = page['options']['gridCols']
    index = {im['time']: i for i, im in enumerate(page['images'])}
    for phase in page['phases']:
        start, end = phase['start'], phase['end']
        first, last = index.get(start), index.get(end)
        if first is None or last is None or first > last or first//cols != last//cols:
            issue(f'阶段与帧范围不对应 {phase["label"]}')
            continue
        x, y, _, h = cells[first]
        right = cells[last][0] + cells[last][2]
        zone = [x, y+h-28, right-x, 28]
        span = f'{start:g}' if start == end else f'{start:g}–{end:g}'
        expected = f"{span} {page['timeUnit']}　{phase['label']}"
        matches = [b for t,b in labels if t == compact(expected) and centered(b, zone)]
        if len(matches) != 1:
            issue(f'阶段标注缺失、重复或错位 {expected}')


def check_roles(page, labels, pictures, table_boxes, issue):
    kind, opts = page['kind'], page['options']
    zones = compose_body(kind, page['area'], options=opts)['zones']
    imgs = page.get('images', [])

    def label(zone, value, role):
        if not any(t == compact(value) and in_zone(box, zone) for t, box in labels):
            issue(f'{role} 缺失或错位 {value}')

    def picture(zone, item):
        if not any(d == item['sha256'].lower() and in_zone(b, zone) for d, b in pictures):
            issue(f'图序或位置与计划不同 {item["file"]}')

    if page.get('conditions'):
        x, y, w, _ = page['area']
        ch = page['conditionHeight']
        label([x, y-ch-8, w, ch], page['conditions'], '共用条件')
    if kind in ('temporal-linked', 'condition-matrix') and page.get('tableHeading'):
        title = (page.get('table') or {}).get('title')
        if not title or len(table_boxes) != 1 or 'table' not in zones:
            issue('已启用表题，但缺少标题或对应的原生表格')
        else:
            left, top, right, _ = (v / PX for v in table_boxes[0])
            label([left, top-34, right-left, 34], title, '定量表题')
            if not in_zone(table_boxes[0], zones['table']):
                issue('定量表格与计划分区不符')
    if kind in ('temporal-linked', 'condition-matrix'):
        for key, contents, role in [('curveTopNotes', 'chartNotes', '图旁分析'), ('analysis', 'analysis', '定量分析')]:
            parts = page.get(contents, [])
            if not parts:
                continue
            zone = zones.get(key)
            if zone is None:
                issue(f'缺少{role}区')
                continue
            found = Counter(t for t, b in labels if in_zone(b, zone))
            for pair in parts:
                value = compact(''.join(pair))
                if not found[value]:
                    issue(f'{role}缺失或错位 ' + value[:60])
                else:
                    found[value] -= 1
    if kind == 'literature-matrix':
        label(zones['question'], page['question'], '文献问题')
    elif kind == 'roadmap-swimlane':
        head = ['任务', *page['stages'], '交付物']
        cells = [zones['headCols']] + [[r['label'], *r['stages'], r['deliverable']] for r in zones['lanes']]
        if len(cells) != len(page['lanes'])+1 or any(len(row) != len(head) for row in cells+page['lanes']):
            issue('泳道数量或阶段列数与计划不符')
            return zones
        for i, (row, values) in enumerate(zip(cells, [head, *page['lanes']], strict=True)):
            for j, (zone, value) in enumerate(zip(row, values, strict=True)):
                label(zone, value, f'泳道 {i} / {head[j]}' if i else '泳道表头')
    elif kind == 'paired-comparison':
        for i, item in enumerate(imgs):
            zone = zones['tiers'][i//2][('left', 'right')[i%2]]
            label(zone, item['side'] + item['pair'], '对照标题')
            picture(zone, item)
    elif kind in ('condition-matrix', 'temporal-linked'):
        timeline = kind == 'temporal-linked'
        area = zones['timeline' if timeline else 'matrix']
        label(area, page['figureTitle'], '图组标题')
        x, y, w, h = area
        # The group heading precedes the image grid. The shared scale sits below it.
        y, h = y+34, h-34
        if page.get('scale'):
            h -= 44
            scale = page['scale']
            bar = [x, y+h+4, w, 40]
            matches = [b for d,b in pictures if d == scale['sha256'].lower() and centered(b, bar)]
            if len(matches) != 1:
                issue('共享色标与图组不对应或位置错误 ' + scale['file'])
        nr, nc, gap = (opts[k] for k in ('gridRows', 'gridCols', 'gridGap'))
        if not timeline:
            x, w = x+68, w-68
            for cell, value in zip(split_cols([x,y,w,30], [1]*nc, gap), page['columns'], strict=True):
                label(cell, value, '列头')
            y, h = y+30, h-30
        if page.get('columnNotes'):
            h -= 32
            for cell, value in zip(split_cols([x,y+h,w,32], [1]*nc, gap), page['columnNotes'], strict=True):
                label(cell, value, '列注')
        cells = []
        for r, row in enumerate(split_rows([x,y,w,h], [1]*nr, gap)):
            if not timeline:
                label([x-68, row[1], 68, row[3]], page['rows'][r], '行头')
            for c, cell in enumerate(split_cols(row, [1]*nc, gap)):
                item = imgs[r*nc+c]
                if timeline:
                    cells.append(cell.copy())
                    cell[3] -= 26 + (28 if page.get('phases') else 0)
                    time_box = [cell[0], cell[1]+cell[3], cell[2], 26]
                    label(time_box, f"{item['time']:g} {page['timeUnit']}", '时刻')
                picture(cell, item)
        if timeline and page.get('phases'):
            check_phases(page, cells, labels, issue)
    elif kind == 'center-callout':
        picture(zones['center'], imgs[0])
        local_parts = page['analysis'][:-1] if 'datum' in zones else page['analysis']
        if local_parts:
            label(zones['leftTop'], page['figureTitle'], '示意图标题')
            for pair in local_parts:
                label(zones['leftTop'], ''.join(pair), '图旁分析')
        if len(imgs) > 1:
            fragment = zones['leftBot' if local_parts else 'leftTop']
            picture(fragment, imgs[1])
            label(fragment, imgs[1]['caption'], '局部图题')
            if imgs[1].get('unknown'):
                label(fragment, imgs[1]['unknown'], '条件缺失说明')
    elif kind == 'derivation-ladder':
        for i, item in enumerate(imgs, 1):
            picture(zones[f'rung{i}']['note'], item)
        if page.get('analysisSteps'):
            for step, pair in zip(page['analysisSteps'], page['analysis'], strict=True):
                label(zones[f'rung{step}']['row'], ''.join(pair), f'第 {step} 步分析')
    elif kind == 'hero-figure':
        picture(zones['hero'], imgs[0])
        label(zones['hero'], page['figureTitle'], '主图标题')
    return zones


def attr(node, path, default=''):
    el = node.find('/'.join('{*}' + key for key in path.split('/')))
    return el.get('val', default) if el is not None else default


def check_values(series, key, expected, cells):
    """Verify both the values used for rendering and the referenced editable cells."""
    ref = series.find('{*}' + key + '/{*}numRef')
    if ref is None or attr(ref, 'numCache/ptCount') != str(len(expected)):
        return False
    formula = ref.findtext('{*}f', '').replace('$', '')
    match = re.fullmatch(r"'?Sheet1'?!([A-Z]+)(\d+)(?::\1(\d+))?", formula)
    if not match or int(match[3] or match[2])-int(match[2])+1 != len(expected):
        return False
    pts = ref.findall('{*}numCache/{*}pt')
    if len(pts) != len(expected):
        return False
    for i, (pt, want) in enumerate(zip(pts, expected)):
        cell = cells.get(f'{match[1]}{int(match[2])+i}')
        if pt.get('idx') != str(i) or cell is None or any(
            not isclose(float(v), want, rel_tol=1e-13) for v in (cell, pt.findtext('{*}v', 'nan'))
        ):
            return False
    return True


def check_chart(z, part, base, obj, times, issue):
    source = base / obj['csv']
    if sha256(source.read_bytes()).hexdigest() != obj['sha256'].lower():
        issue('曲线 CSV 与计划哈希不符 ' + obj['csv'])
        return
    with source.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    xs = [float(r[obj['x']['key']]) for r in rows]
    wanted = [(s, xs, [float(r[s['key']]) for r in rows]) for s in obj['series']]
    if times and obj.get('markFrames') and len(wanted) == 1:
        s, _, values = wanted[0]
        lookup = dict(zip(xs, values))
        if any(t not in lookup for t in times):
            issue('图示时刻没有对应的 CSV 采样')
            return
        wanted.append((dict(name='图示时刻', color=s['color']), times, [lookup[t] for t in times]))
    root = ET.fromstring(z.read(part))
    if obj.get('labelAt') is not None:
        at = obj['labelAt']
        annotations = root.findall('.//{*}ser/{*}dLbls/{*}dLbl')
        if at not in xs or len(annotations) != 1:
            issue('标注点缺失、重复或没有对应采样')
        else:
            index = xs.index(at)
            value = f"{wanted[0][2][index]:g}" + obj['y']['unit']
            if attr(annotations[0],'idx') != str(index) or compact(value) != content(annotations[0]):
                issue('图内标注位置、数值或单位与原始采样不符')
    ext = root.find('{*}externalData')
    if ext is None:
        issue('缺少可回读的曲线工作簿')
        return
    data = z.read(linked(z, part, ext.get('{' + REL + '}id')))
    cells = {addr: v for sheet, addr, v, _ in workbook(data) if sheet == 'xl/worksheets/sheet1.xml'}
    axes = root.findall('.//{*}valAx')
    if len(axes) != 2:
        issue('缺少 XY 坐标轴')
    for axis, key, pos in zip(axes, 'xy', 'bl'):
        cfg = obj[key]
        if (attr(axis, 'axPos') != pos or attr(axis, 'scaling/orientation') != 'minMax'
                or attr(axis, 'delete') in ('1', 'true') or plain(''.join(texts(axis))) != plain(cfg['label'])
                or axis.find('{*}scaling/{*}logBase') is not None
                or any(float(attr(axis, path, 'nan')) != cfg[k] for k, path in
                       [('min', 'scaling/min'), ('max', 'scaling/max'), ('step', 'majorUnit')])):
            issue(f'{obj["title"]} {key} 轴范围、步长、方向或单位不符')
    actual = root.findall('.//{*}scatterChart/{*}ser')
    if len(actual) != len(wanted):
        issue(f'{obj["title"]} XY 系列数不同')
    for j, (series, (style, x, y)) in enumerate(zip(actual, wanted)):
        label = f'{obj["title"]} / {style["name"]}'
        tx = series.findtext('{*}tx//{*}f', '').split('!')[-1].replace('$', '')
        if (series.findtext('{*}tx//{*}v') != style['name'] or attr(series, 'order') != str(j)
                or cells.get(tx) != plain(style['name'])):
            issue(label + ' 系列名称或次序不同')
        for key, values in [('xVal', x), ('yVal', y)]:
            if not check_values(series, key, values, cells):
                issue(f'{label} {key} 缓存或内嵌工作簿与原 CSV 不符')
        color = style['color'].lstrip('#').upper()
        marker = style.get('marker', True)
        line = 'spPr/ln/'
        if j == len(obj['series']):  # Frame samples are markers only.
            bad_line = series.find('{*}spPr/{*}ln/{*}noFill') is None
        else:
            bad_line = (attr(series, line+'solidFill/srgbClr').upper() != color or
                        attr(series, line+'prstDash', 'solid') != (style.get('dash') or 'solid'))
        if (bad_line or (attr(series, 'smooth') in ('1', 'true')) != style.get('smooth', False)
                or attr(series, 'marker/symbol') != ('circle' if marker else 'none')
                or marker and attr(series, 'marker/spPr/solidFill/srgbClr').upper() != color):
            issue(label + ' 颜色、线型或标记不符')


def check_boxes(boxes, area, issue):
    # Use whole picture/table/chart frames, never gridlines, chart labels or plotted series.
    left, top, right, bottom = area
    for name, (x, y, r, b) in boxes:
        if r <= x or b <= y or max(left - x, top - y, r - right, b - bottom) > PX:
            issue(f'{name} 外框无效或超出正文')
    for (a, p), (b, q) in combinations(boxes, 2):
        dx, dy = (min(p[i+2], q[i+2]) - max(p[i], q[i]) for i in (0, 1))
        if min(dx, dy) > 2 * PX:
            issue(f'{a} 与 {b} 外框重叠 {dx/PX:.1f} × {dy/PX:.1f} px')


def check_page(z, part, size, page, base, issue):
    root = ET.fromstring(z.read(part))
    refs = links(z, part)
    width, height = size
    area = [0, 0, width, height]
    pictures, boxes, slots, labels, titles, charts = [], [], [], [], [], []
    if root.get('show', '1').lower() in ('0', 'false', 'off'):
        issue('正文页被隐藏')
    for obj in root.find('.//{*}spTree'):
        tag = local(obj)
        if tag not in ('pic', 'graphicFrame', 'sp', 'grpSp'):
            continue
        info = obj.find('.//{*}cNvPr')
        name = info.get('name', '') if info is not None else tag
        box = bounds(obj)
        text = content(obj)
        if name.startswith(('页眉/', '页脚/')):
            if box and box[2] - box[0] > width / 2:
                if name == '页眉/分隔线':
                    area[1] = max(area[1], box[3])
                if name == '页脚/分隔线':
                    area[3] = min(area[3], box[1])
            continue
        if name.lower() in ('title', '页题') or name.startswith('结论标题/') or placeholder(obj) in ('title', 'ctrTitle'):
            titles.append(text)
            continue
        if info is not None and info.get('hidden', '0').lower() in ('1', 'true', 'on'):
            issue(f'{name} 对象被隐藏')
            continue
        if tag == 'pic':
            blip = obj.find('.//{*}blip')
            ref = refs.get(blip.get('{' + REL + '}embed')) if blip is not None else None
            if ref and ref[0] == 'image':
                pictures.append((name, obj, z.read(ref[1])))
            else:
                issue(f'{name} 无内部图片')
            role = '图片'
        elif obj.find('.//{*}chart') is not None:
            role = '图表'
            ref = refs.get(obj.find('.//{*}chart').get('{' + REL + '}id'))
            if ref and ref[0] == 'chart':
                charts.append((ref[1], box))
            else:
                issue(f'{name} 无内部图表')
        elif obj.find('.//{*}tbl') is not None:
            role = '表格'
        elif obj.find('.//' + MATH_TAG) is not None:
            role = '公式'
        elif text:
            labels.append((text, box))
            role = '文字'
        else:
            continue  # Unlabelled lines and decorative frames.
        if box is None:
            issue(f'{name} 缺少坐标')
            continue
        boxes.append((name, box))
        if role != '文字':
            slots.append((role, box))

    body = [t for t, _ in labels]
    title = compact(page['title'])
    if title not in titles and (titles or title not in body):
        issue('页题与计划不同')
    required = [''.join(pair) for pair in page.get('analysis', [])]
    required.extend(im['unknown'] for im in page.get('images', []) if im.get('unknown'))
    for fragment in required:
        if fragment and not any(compact(fragment) in t for t in body):
            issue('缺少正文文字 ' + fragment[:60])
    speaker = notes(z, refs)
    if page.get('source') and compact(page['source']) not in speaker:
        issue('讲者备注缺少计划中的来源')
    if page.get('question') and compact(page['question']) not in speaker:
        issue('讲者备注缺少计划中的研究问题')
    tables = root.findall('.//{*}tbl')
    table = page.get('table') or {}
    counts = [('图表', len(root.findall('.//{*}chart')), len(page.get('charts', []))),
              ('表格', len(tables), int(bool(table))),
              ('公式', len(list(root.iter(MATH_TAG))), len(page.get('equations', [])))]
    for kind, actual, expected in counts:
        if actual != expected:
            issue(f'原生{kind}应有 {expected} 个，实际 {actual} 个')
    if table and len(tables) == 1:
        actual = [[content(c) for c in r.findall('{*}tc')] for r in tables[0].findall('{*}tr')]
        if actual != [[compact(c) for c in row] for row in table['rows']]:
            issue('表格单元格与计划不同')
    placed = check_pictures(base, page, pictures, issue)
    table_boxes = [box for role, box in slots if role == '表格']
    zones = check_roles(page, labels, placed, table_boxes, issue)
    keys = {'validation-stack': ['refChart', 'resChart'], 'temporal-linked': ['curveTop', 'curveBot'],
            'condition-matrix': ['chartA', 'chartB'], 'hero-figure': ['auxChart'],
            'center-callout': ['rightBot' if table else 'rightTop']}
    times = [im['time'] for im in page['images']] if page['kind'] == 'temporal-linked' else []
    for obj, key in zip(page.get('charts', []), keys.get(page['kind'], [])):
        matches = [target for target, box in charts if key in zones and in_zone(box, zones[key])]
        if len(matches) != 1:
            issue(f'{obj["title"]} 图表缺失或错位')
            continue
        if key != 'auxChart' and not any(t == compact(obj['title']) and in_zone(b, zones[key]) for t,b in labels):
            issue(f'{obj["title"]} 曲线标题缺失或错位')
        check_chart(z, matches[0], base, obj, times, issue)
    check_boxes(boxes, area, issue)
    return slots


def check_renders(folder, count, size, errors):
    files = sorted(p for p in folder.iterdir() if re.fullmatch(r'p\d+\.png', p.name, re.I))
    if [p.name.lower() for p in files] != sorted(f'p{i:03}.png' for i in range(1, count+1)):
        errors.append(f'渲染页码应为 p001.png 至 p{count:03}.png，实际 {len(files)} 张')
    dimensions = None
    for path in files:
        with Image.open(path) as im:
            dimensions = dimensions or im.size
            if im.size != dimensions or abs(im.height - im.width*size[1]/size[0]) > 1:
                errors.append(f'{path.name} 渲染尺寸或比例不符 {im.size}')
            rgb = Image.new('RGB', im.size, 'white')
            rgba = im.convert('RGBA')
            rgb.paste(rgba, mask=rgba.getchannel('A'))
            if max(hi-lo for lo, hi in rgb.getextrema()) < 8:
                errors.append(f'{path.name} 画面空白或几乎单色')


def audit(plan, deck, renders=None):
    pages = json.loads(plan.read_text(encoding='utf-8-sig'))['pages']
    errors = []
    with ZipFile(deck) as z:
        order, size = slides(z)
        if len(order) != len(pages) + 2:
            errors.append(f'计划含首尾共 {len(pages)+2} 页，实际 {len(order)} 页')
        previous, reference = None, []
        for i, (part, page) in enumerate(zip(order[1:-1], pages), 2):
            label = f'第 {i} 页 {page["id"]}  '
            slots = check_page(z, part, size, page, plan.parent, lambda msg: errors.append(label + msg))
            group = page.get('group')
            if group and group == previous:
                if len(slots) != len(reference) or any(
                    a != b or max(abs(x-y) for x, y in zip(p, q)) > 2*PX
                    for (a, p), (b, q) in zip(reference, slots)
                ):
                    errors.append(label + f'连续组 {group} 的证据位置与组首页不一致')
            else:
                previous, reference = group, slots
        if renders is not None:
            check_renders(renders, len(order), size, errors)
    if errors:
        raise ValueError('\n'.join(errors))
    print(f'计划与成品回读通过，正文 {len(pages)} 页。' +
          (f'已检查 {len(order)} 张渲染图。' if renders else '未检查渲染图。'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan', type=Path)
    cli.add_argument('deck', type=Path)
    cli.add_argument('--renders', type=Path)
    args = cli.parse_args()
    try:
        audit(args.plan, args.deck, args.renders)
    except (ValueError, KeyError, TypeError, IndexError, OSError, ET.ParseError, BadZipFile) as exc:
        sys.exit(f'成品回读失败  {exc}')
