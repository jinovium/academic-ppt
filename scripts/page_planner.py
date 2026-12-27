"""Material-aware planning. Codex reads the sources; these functions measure and verify."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path

from PIL import Image
from compositions_py import compose_body, COMPOSITION_CATALOG
from header_profiles_py import estimate_width, measure_wrapped, resolve_header


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def measure(path):
    with Image.open(path) as im:
        w, h = im.size
        im.verify()
    return dict(pixels=[w, h], aspect=round(w / h, 4), sha256=digest(path))


def inventory(root):
    for f in sorted(root.rglob('*')):
        if not f.is_file():
            continue
        entry = {'file': f.relative_to(root).as_posix()}
        if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.gif', '.tif'):
            entry.update(measure(f))
            if min(entry['pixels']) < 160:
                entry['review'] = '核查原始分辨率、对应原图与可读性'
        yield entry


def read_csv(file):
    with file.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def prepare(p, root, dest, codes):
    for k in ('id', 'title', 'chapter', 'question', 'source', 'analysis'):
        if not p.get(k):
            raise ValueError(f'缺少页面内容 {k}')
    p['warnings'] = []
    if not isinstance(p['analysis'], list) or any(not isinstance(pair, list) or len(pair)!=2 for pair in p['analysis']):
        raise ValueError('分析需要逐项写明短标签与完整说明')
    images = p.setdefault('images', [])
    for i, item in enumerate(images):
        if isinstance(item, str):
            images[i] = {'file': item}
    for im in images + ([p['scale']] if p.get('scale') else []):
        # Only compare alternatives already confirmed to depict identical evidence.
        paths = [root / f for f in [im['file'], *im.pop('equivalents', [])]]
        candidates = [(f, measure(f)) for f in paths if f.is_file()]
        if not candidates:
            raise FileNotFoundError(paths[0])
        file, info = max(candidates, key=lambda pair: math.prod(pair[1]['pixels']))
        im.update(info, file=relative(file, dest))
        if im is not p.get('scale') and min(info['pixels']) < 160:
            im['limited'] = True
            p['warnings'].append(f'{file.name} 原图仅 {info["pixels"]} px，按原尺寸限制放大，核实细节')
        if im.get('unknown'):
            p['warnings'].append(im['unknown'])
            if im.get('time') is not None or im.get('row') is not None:
                raise ValueError('有歧义的图须单列说明，不能编入时序或定量比较')
    for obj in [*p.setdefault('charts', []), p.get('table', {})]:
        if obj.get('csv'):
            path = root / obj['csv']
            rows = read_csv(path)
            obj.update(csv=relative(path, dest), sha256=digest(path))
            if 'columns' in obj:
                cols = obj['columns']
                if 'select' in obj:
                    select = obj['select']
                    rows = [r for r in rows if float(r[cols[0][0]]) in select]
                    if [float(r[cols[0][0]]) for r in rows] != select:
                        raise ValueError('选取的行与数据不符')
                obj['rows'] = [[c[1] for c in cols]] + [
                    [format(float(r[key]), fmt) if fmt else r[key] for key, _, fmt in cols]
                    for r in rows]
            else:
                xs = [float(r[obj['x']['key']]) for r in rows]
                if not xs or xs != sorted(set(xs)):
                    raise ValueError('折线横坐标须单调且唯一，先核查重复或缺测')
                for s in obj['series']:
                    key = s.get('code', s['name'])
                    style = (s['color'], s.get('dash'))
                    if codes.setdefault(key, style) != style:
                        raise ValueError(f'{key} 的颜色或线型漂移')
                    ys = [float(r[s['key']]) for r in rows]
                    for vals, a in [(xs, obj['x']), (ys, obj['y'])]:
                        if not a.get('label') or not all(a['min'] <= v <= a['max'] for v in vals):
                            raise ValueError('坐标无标注或数据超轴，须核对单位与范围')
        elif 'series' in obj:
            raise ValueError('曲线须引用原始 CSV')
    if p.get('table'):
        rows = p['table']['rows']
        if len(rows) < 2 or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError('表格缺行或列数不符')
        p['table']['widths'] = [round(max(estimate_width(str(v), 12.5) for v in col) + 22)
                                for col in zip(*rows)]
    p.setdefault('figureTitle', p['question'])
    if p.get('table'):
        p['table'].setdefault('title', '参数与读数')
    p.setdefault('conditions', '')
    p.setdefault('equations', [])


def relative(file, dest):
    return Path(os.path.relpath(file.resolve(), dest.resolve())).as_posix()


def body_for(p, header):
    area = list(resolve_header(header, chapter_label=p['chapter'], page_title=p['title'], tone='light')['body'])
    height = 0
    if p.get('conditions'):
        n = measure_wrapped(p['conditions'], area[2]-24, 13.5)['lineCount']
        height = 35 + (n-1)*25
        area[1] += height+8
        area[3] -= height+8
    return area, height


def ordered(items):
    return list(dict.fromkeys(items))


def choose(p):
    imgs, charts = p['images'], p['charts']
    if p.get('stages'):
        return 'roadmap-swimlane', '横读前后依赖，纵读并行任务，末列给出各自交付物。'
    if p.get('equations'):
        return 'derivation-ladder', '每步方程对应同一高度的几何、参数或物理解释，假设与限制通栏收束。'
    if p.get('papers') or (p.get('table') and not imgs and not charts):
        return 'literature-matrix', '各行证据共享比较维度，表后区分已知结果与仍待回答的问题。'
    if len(imgs) > 1 and any(im.get('time') is not None for im in imgs) and not any('row' in im or 'pair' in im for im in imgs):
        return 'temporal-linked', '同一对象的连续时刻按时间排列，标明真实时距。' + ('下方曲线使用相同时间单位与范围内的观测点。' if charts else '')
    if any('row' in im or 'column' in im for im in imgs):
        return 'condition-matrix', '两个独立因素分别占据行和列，横向只变列条件，纵向只变行条件。'
    if any('pair' in im for im in imgs):
        return 'paired-comparison', '同一指标的两方案水平配对，各项证据依次向下核查。'
    if charts and not imgs:
        return 'validation-stack', '曲线与判读相邻。' + ('上下共用同一横轴，定位基准偏差。' if len(charts) == 2 else '')
    if any(im.get('role') in ('geometry', 'apparatus', 'detail') for im in imgs):
        return 'center-callout', '几何图承担空间定位，测点、尺寸与局部说明就近排列，保留全图。'
    if imgs:
        return 'hero-figure', '先读主体证据，再对照定量读数与适用范围。'
    raise ValueError('尚无可定位的证据，请先回看材料')


def normalize(p, kind, prior):
    imgs = p['images']
    if kind == 'literature-matrix' and not p.get('table'):
        raise ValueError('文献比较需要可回查的证据表')
    if kind in ('hero-figure','center-callout','condition-matrix','paired-comparison','temporal-linked') and not imgs:
        raise ValueError('所选构图缺少相应图像证据')
    if kind == 'validation-stack' and not p['charts']:
        raise ValueError('验证页缺少原始曲线')
    if kind == 'derivation-ladder':
        if not p['equations']:
            raise ValueError('推导页需要至少一个方程步骤')
    if p.get('scale') and kind not in ('temporal-linked', 'condition-matrix'):
        raise ValueError('独立共享色标需要与对应图组同屏')
    if any(i.get('unknown') for i in imgs) and kind in ('temporal-linked','condition-matrix','paired-comparison'):
        raise ValueError('存在缺失条件，禁止按时刻、工况或方案归组')
    for item in imgs:
        if item.get('unknown') and not (kind == 'center-callout' and len(imgs)>1 and
                item.get('role') == 'fragment') and not any(item['unknown'] in v for _, v in p['analysis']):
            raise ValueError('关键缺失要在图旁或正文中说明')
    if kind == 'temporal-linked':
        if not imgs or any(type(i.get('time')) not in (int, float) or not math.isfinite(i['time']) for i in imgs):
            raise ValueError('时刻缺失，不能从文件名推断时间')
        imgs.sort(key=lambda im: im['time'])
        ts = [im['time'] for im in imgs]
        if not p.get('timeUnit') or len(set(ts)) != len(ts):
            raise ValueError('时刻重复或缺少时间单位')
        for c in p['charts']:
            if c.get('markFrames') and len(c['series']) != 1:
                raise ValueError('标记时刻须明确一条响应曲线')
            x = c['x']
            if x.get('unit') != p['timeUnit'] or x['min'] > ts[0] or x['max'] < ts[-1]:
                raise ValueError('时序与曲线时间范围或单位不对应')
    if kind == 'condition-matrix':
        if not imgs or any(not im.get('row') or not im.get('column') for im in imgs):
            raise ValueError('缺少工况对应关系')
        times = {im.get('time') for im in imgs}
        if len(times)>1:
            raise ValueError('矩阵含不同时刻，请明确以时刻为比较轴或分组拆页')
        for key in ('row', 'column'):
            labels = ordered(im[key] for im in imgs)
            p[key+'s'] = p.get(key+'s', labels)
            if key == 'column' and p.get('columnNotes'):
                mapped = dict(zip(p[key+'s'], p['columnNotes'], strict=True))
            if prior and set(prior[key+'s']) == set(labels):
                p[key+'s'] = prior[key+'s']
        if p.get('columnNotes'):
            p['columnNotes'] = [mapped[c] for c in p['columns']]
        pairs = {(im['row'], im['column']): im for im in imgs}
        order = [(r, c) for r in p['rows'] for c in p['columns']]
        if len(pairs) != len(imgs) or len(order) != len(imgs) or set(pairs) != set(order):
            raise ValueError('比较矩阵有重复或缺项，请核对工况或改为非完整对照')
        imgs[:] = [pairs[k] for k in order]
    if kind == 'paired-comparison':
        sides = ordered(i['side'] for i in imgs)
        levels = ordered(i['pair'] for i in imgs)
        pairs = {(i['pair'], i['side']): i for i in imgs}
        if len(sides) != 2 or len(imgs) != len(levels)*2 or len(pairs) != len(imgs):
            raise ValueError('双方案缺项或配对不唯一')
        imgs[:] = [pairs[r, c] for r in levels for c in sides]
    if kind == 'center-callout':
        imgs.sort(key=lambda i: (i.get('role') not in ('geometry','apparatus'), bool(i.get('unknown'))))
    if kind == 'validation-stack' and len(p['charts']) > 1:
        if p['charts'][0]['x'] != p['charts'][1]['x']:
            raise ValueError('验证与残差横轴未对齐')
    if kind == 'roadmap-swimlane':
        if not p.get('stages') or not p.get('lanes') or any(len(lane) != len(p['stages'])+2 for lane in p['lanes']):
            raise ValueError('各泳道须覆盖任务、阶段及交付物')
    capacities = {'temporal-linked': (len(imgs), 2), 'condition-matrix': (len(imgs), 2),
                  'center-callout': (2, 1), 'hero-figure': (1, 1), 'validation-stack': (0, 2),
                  'derivation-ladder': (len(p['equations'])-int(bool(p.get('table'))), 0),
                  'paired-comparison': (len(imgs), 0)}
    ni, nc = capacities.get(kind, (0, 0))
    if (len(imgs) > ni or len(p['charts']) > nc or
        (p['equations'] and kind != 'derivation-ladder') or
        (kind == 'roadmap-swimlane' and p.get('table'))):
        raise ValueError('当前结构容纳不下所选证据，请调整组合或按独立问题拆页')


def grid_fit(p, area, kind):
    """Compare arrangements inside the verified relation; protect the weakest panel."""
    w, h = area[2:]
    images = p['images']
    n = len(images)
    temporal = kind == 'temporal-linked'
    table, nc = p.get('table'), len(p['charts'])
    pairs = ([(1, n), (2, n//2), (3, n//3)] if temporal
             else [(len(p['rows']), len(p['columns']))])
    opts, best = {}, -1
    for r, c in pairs:
        if not c or r*c != n:
            continue
        for share in ((.41, .46, .51) if temporal else (.55, .59, .63)):
            aw, ah = (w, (h-12)*share) if temporal else ((w-16)*share, h)
            bh = ah - 34 - (44 if p.get('scale') else 0) - (32 if p.get('columnNotes') else 0)
            cellw = (aw-8*(c-1) - (0 if temporal else 68)) / c
            cellh = (bh-8*(r-1) - (r*26 if temporal else 30)) / r
            if min(cellw, cellh) < 12:
                continue
            scores = []
            for im in images:
                iw, ih = im['pixels']
                factor = min(cellw/iw, cellh/ih, 1.0)
                occupied = (iw*ih*factor**2)/(cellw*cellh)
                legible = min(1, im.get('detailPx', 1e6)*factor/15)
                scores.append(math.sqrt(iw*ih)*factor*(.4+.6*occupied)*legible)
            need_table = 31*len(table['rows']) if table else 0
            # Includes the section heading, both axes and the native PowerPoint legend.
            charts = [245 if len(obj['series']) > 1 else 205 for obj in p['charts']]
            remaining = (h-ah-12 if temporal else h-sum(charts))-need_table-12
            textw = w*.50 if temporal else w-aw-16
            need = sum(measure_wrapped(k+'　'+v, textw-12, 13.5, 1.3)['totalHeight']
                       for k, v in p['analysis'])
            fit = min(1, max(.01, remaining/max(1, need)), textw/max(1, sum(table['widths']) if table else 1))
            score = min(scores)*fit
            if score > best:
                best = score
                opts = dict(conditionHeight=0, gridRows=r, gridCols=c, gridGap=8)
                if temporal:
                    opts.update(timelineShare=share, curves=nc, curvesShare=.46 if nc == 1 else .57,
                                quantItems=(['table'] if table else [])+['analysis'],
                                quantWeights=([need_table] if table else [])+[max(need, remaining)])
                else:
                    opts.update(matrixShare=share, sideItems=['chartA','chartB'][:nc]
                                + (['table'] if table else [])+['analysis'],
                                sideWeights=charts+([need_table] if table else [])+[max(need, remaining)])
    if not opts:
        raise ValueError('图组面积不足，按问题拆分并保留相同参照')
    return opts


def adapt(p, area, kind):
    imgs, charts, table = p['images'], p['charts'], p.get('table')
    if kind in ('temporal-linked', 'condition-matrix'):
        return grid_fit(p, area, kind)
    if kind == 'hero-figure':
        ratio = imgs[0]['aspect']
        rail = (['auxChart'] if charts else []) + (['readout'] if table and ratio < 2.4 else [])
        upper = min(.77, max(.56, (area[2]/ratio+32)/area[3])) if not rail else .73
        return dict(rail=rail, heroShare=min(.72, max(.42, ratio*.35)) if rail else 1,
                    upperShare=round(upper, 3))
    if kind == 'center-callout':
        size = (area[3]*.79-30)*imgs[0]['aspect']/area[2]
        return dict(centerShare=round(min(.56, max(.25, size)), 3), arenaShare=.80,
                    leftCount=int(len(p['analysis']) > 1)+int(len(imgs) > 1),
                    rightCount=int(bool(table))+int(bool(charts)))
    if kind == 'derivation-ladder':
        n = len(p['equations'])
        steps = [1.0]*n
        for i, im in enumerate(imgs):
            steps[i] = max(.85, min(1.5, area[2]*.46/im['aspect']/(area[3]*.82/n)))
        if table:
            steps[-1] = max(1, len(table['rows'])*32/(area[3]*.82/n))
        return dict(steps=n, rungWeights=[5, 48, 47] if imgs or table else [6, 55, 39],
                    stepWeights=steps, ladderShare=.81 if len(p['analysis']) > 1 else .85)
    if kind == 'paired-comparison':
        return dict(tiers=len(imgs)//2, summary=True, upperShare=.73 if table else .82)
    if kind == 'validation-stack':
        return dict(stackShare=.63, diag=True, residual=len(charts) > 1, stats=bool(table), upperShare=.73)
    if kind == 'roadmap-swimlane':
        return dict(stages=len(p['stages']), lanes=len(p['lanes']))
    return dict(rowWeights=[10, 63, 27])


def signature(p):
    return (p['kind'], p['area'], p.get('rows'), p.get('columns'), p.get('timeUnit'),
            p.get('scale', {}).get('sha256'), p.get('range'), p.get('table', {}).get('rows', [None])[0],
            [(i.get('row'), i.get('column'), i.get('side'), i.get('pair'), i.get('time'), i['aspect'])
             for i in p['images']],
            [(c['x'], c['y'], [s['name'] for s in c['series']]) for c in p['charts']])


def compile_plan(brief, dest, fixes=None):
    spec = json.loads(brief.read_text('utf-8-sig'))
    root, fixes = brief.parent / spec.pop('root', '.'), fixes or {}
    header = spec.setdefault('header', 'heu-reference')
    if header not in ('heu-reference','formal-academic'):
        raise ValueError('请使用白底学校式或学术页眉')
    codes, groups, ids = {}, {}, set()
    for n, p in enumerate(spec['pages'], 2):
        prepare(p, root, dest, codes)
        if p['id'] in ids:
            raise ValueError('页面标识重复')
        ids.add(p['id'])
        p['number'] = n
        kind, reason = choose(p)
        fix = fixes.get(p['id'], {})
        if 'composition' in p:
            kind, reason = p['composition'], p['basis']
        elif 'kind' in fix:
            kind, reason = fix['kind'], fix['reason']
        p['kind'] = kind
        p['name'] = COMPOSITION_CATALOG[kind][0]
        p['area'], p['conditionHeight'] = body_for(p, header)
        prior = groups.get(p.get('group'))
        normalize(p, kind, prior if prior and prior['kind'] == kind else None)
        expected = adapt(p, p['area'], kind)
        opts = expected.copy()
        opts.update(p.get('options', {}))
        if fix:
            if not fix.get('reason'):
                raise ValueError('记录实际渲染问题与修正依据')
            opts.update(fix.get('options', {}))
            if 'widths' in fix:
                p['table']['widths'] = fix['widths']
            p['revision'] = fix['reason']
        if prior:
            if signature(p) != signature(prior):
                raise ValueError(f"{p['id']} 同组证据、尺度或比较变量漂移，核实来源及分组")
            if fix.get('options') and opts != prior['options']:
                raise ValueError('同组几何请在首张比较页修正')
            opts = prior['options'].copy()
            if p.get('table'):
                p['table']['widths'] = prior['table']['widths']
            reason = f"沿用第 {prior['number']} 页的图序、尺度与位置，便于直接翻页比较。"
        elif p.get('group'):
            groups[p['group']] = p
        p['options'] = opts
        for k in ('leftCount','rightCount','diag','residual','stats','rail','summary'):
            if k in expected and opts[k] != expected[k]:
                raise ValueError(f'{k} 与实际材料不匹配，请只调整几何比例')
        if kind == 'roadmap-swimlane' and (opts['stages'] != len(p['stages']) or opts['lanes'] != len(p['lanes'])):
            raise ValueError('任务数、阶段数与泳道材料不符')
        if kind in ('condition-matrix','temporal-linked'):
            keys = ('curves', 'quantItems') if kind == 'temporal-linked' else ('sideItems',)
            if any(opts[k] != expected[k] for k in keys):
                raise ValueError('可调整比例，不能删除证据或保留空模块')
            if opts['gridRows']*opts['gridCols'] != len(p['images']) or (
                kind == 'condition-matrix' and opts['gridCols'] != len(p['columns'])):
                raise ValueError('行列数与证据不匹配')
        zones = compose_body(kind, p['area'], options=opts)['zones']
        if kind == 'hero-figure' and 'auxChart' not in zones and p['charts']:
            raise ValueError('已有曲线需要保留辅助区')
        if kind == 'hero-figure' and 'auxChart' not in zones and 'readout' not in zones:
            reason += f"原图宽高比为 {p['images'][0]['aspect']:.2f}，使用通栏，不留空侧栏。"
        if not prior and kind == 'condition-matrix':
            reason = f"按{'、'.join(p['rows'])}分行，按{'、'.join(p['columns'])}分列，同列只改变行因素。"
        if not prior and kind == 'temporal-linked':
            reason = f"按 {p['images'][0]['time']:g} 至 {p['images'][-1]['time']:g} {p['timeUnit']} 的实际时刻排列。" + ('曲线与帧使用相同时间单位。' if p['charts'] else '')
        if kind == 'derivation-ladder' and len(p['equations']) != opts['steps']:
            raise ValueError('推导层数与实际方程不符')
        if kind == 'paired-comparison' and len(p['images']) != 2*opts['tiers']:
            raise ValueError('对照层数与证据不符')
        p['reason'] = p.get('basis', reason)
        p['primary'] = p.get('primary', p.get('figureTitle') if p['images'] else p['question'])
    if set(fixes)-ids:
        raise ValueError('渲染反馈中有未知页面')
    return spec


def notes(plan):
    out = ['# 逐页计划', '', '由同一份制稿计划导出。相对路径以计划文件所在目录为准。']
    for p in plan['pages']:
        assets = ordered(i['file'] for i in p['images']+[p.get('scale', {})] if 'file' in i)
        assets += ordered(c['csv'] for c in p['charts']+[p.get('table', {})] if c.get('csv'))
        out.extend(['', f"## {p['number']:02d}　{p['title']} · {p['name']}", '', p['question'], '',
                    p['reason'], '', '条件　'+p['conditions'], '','来源　'+p['source'], '',
                    '证据　'+'、'.join(assets), '',
                    '主证据　'+p['primary'], '',
                    '几何　'+json.dumps(p['options'], ensure_ascii=False),
                    *(['','列宽权重　'+str(p['table']['widths'])] if p.get('table') else []),
                    *['\n核查　'+v for v in p['warnings']],
                    *(['', '实页修正　'+p['revision']] if p.get('revision') else [])])
    return '\n'.join(out)+'\n'
