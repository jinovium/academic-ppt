"""Material-aware planning. Codex reads the sources; these functions measure and verify."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path

import re
from functools import lru_cache

from PIL import Image, ImageFont
from calibration_ppt_helpers import keep_units
from compositions_py import compose_body, split_cols, COMPOSITION_CATALOG
from header_profiles_py import estimate_width, resolve_header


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
    p.setdefault('tableHeading', False)
    if p['tableHeading'] and not p.get('table',{}).get('title'):
        raise ValueError('启用表题需要真实表格与标题')
    if any(not isinstance(pair,list) or len(pair)!=2 for pair in p.get('chartNotes', [])):
        raise ValueError('图旁分析须使用标签和对应段落')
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
                for ax in ['x','y']:
                    axis = obj[ax]
                    axis.setdefault('step',(axis['max']-axis['min'])/5)
                if not xs or xs != sorted(set(xs)):
                    raise ValueError('折线横坐标须单调且唯一，先核查重复或缺测')
                if obj.get('labelAt') is not None and (
                    obj['labelAt'] not in xs or len(obj['series']) != 1 or
                    not all(obj[ax].get('unit') for ax in ('x','y'))):
                    raise ValueError('峰值标注需要真实采样、唯一曲线和两轴单位')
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
        p['table'].setdefault('widths', [round(max(estimate_width(str(v), 12.5) for v in col) + 22)
                                        for col in zip(*rows)])
    p.setdefault('figureTitle', p['question'])
    if p.get('table'):
        p['table'].setdefault('title', '参数与读数')
    p.setdefault('conditions', '')
    p.setdefault('equations', [])


def relative(file, dest):
    return Path(os.path.relpath(file.resolve(), dest.resolve())).as_posix()


# Use the exact same line breaks, line pitch and paragraph spacing for planning
# and DrawingML. The renderer disables further wrapping and auto-shrinking.
PARA_GAP = 5
BODY_PT = 13
PHASE_H = 28


@lru_cache(maxsize=64)
def _face(pt, bold):
    try:
        return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc', round(4*pt))
    except OSError:
        return None


@lru_cache(maxsize=8192)
def _advance(ch, pt, bold):
    font = _face(pt, bold)
    return font.getlength(ch)/3 if font else estimate_width(ch, pt)*(1.05 if bold else 1)


def ink_width(s, pt, bold=False):
    return sum(_advance(c, pt, bold) for c in str(s))


def flow(s, width, pt=BODY_PT, bold=False):
    """Protect units, Latin tokens and closing punctuation. Heights are 96-dpi units."""
    s = keep_units(str(s))
    budget = width - max(3, width*.018)
    result = []
    for para in s.split('\n'):
        tokens = re.findall(r'[−+±]?\d+(?:[.,]\d+)*(?:\u00a0(?:kPa·mm²|[A-Za-z/²³]+)|%)?|(?:kPa·mm²|[a-zA-Z][\w./−]*)|.',
                            para, flags=re.ASCII)
        chunks = []
        for tok in tokens:
            if chunks and (tok in '，。！？、；：）】》」,.!?:;)]%' or chunks[-1][-1] in '（【《「(['):
                chunks[-1] += tok
            else:
                chunks.append(tok)
        line, used = '', 0
        for tok in chunks:
            size = ink_width(tok, pt, bold)
            if line and used+size > budget:
                result.append(line.rstrip())
                tok = tok.lstrip()
                line, used, size = '', 0, ink_width(tok, pt, bold)
            if size > budget:
                raise ValueError(f'不可断开的标注过宽 {tok[:30]}，请加宽分区')
            line += tok
            used += size
        result.append(line.rstrip())
    pitch = round(1.23*pt*4/3, 2)
    return '\n'.join(result), pitch, len(result)*pitch+1


def paragraphs(parts, width, pt=BODY_PT):
    heights = [flow(a+'　'+b, width, pt)[2] for a, b in parts]
    return heights, sum(heights)+PARA_GAP*max(0,len(heights)-1)


def table_heights(obj, width, pt=13, head_pt=12.5):
    weights = obj['widths']
    if len(weights) != len(obj['rows'][0]) or min(weights) <= 0:
        raise ValueError('表格列宽权重必须与列一一对应且为正')
    # Native cells have 5 px left/right margins, 2 px top/bottom.
    widths = [width*weight/sum(weights)-10 for weight in weights]
    return [max(flow(value,w,head_pt if i==0 else pt,i==0)[2] for value,w in zip(row,widths))+4
            for i,row in enumerate(obj['rows'])]


def phase_label(phase, unit):
    lo, hi = phase['start'], phase['end']
    return (f'{lo:g}' if lo == hi else f'{lo:g}–{hi:g}')+f" {unit}　{phase['label']}"


def phase_spans(p, cols):
    if not p.get('phases'):
        return
    times = [im['time'] for im in p['images']]
    last = -1
    for phase in p.get('phases', []):
        first, end = times.index(phase['start']), times.index(phase['end'])
        if not phase.get('label') or first <= last or first > end:
            raise ValueError('时序分段标签缺失、逆序或重复覆盖')
        if first//cols != end//cols:
            raise ValueError('阶段标注不能跨越图组换行，调整列数或分段')
        last = end
        yield first, end, phase_label(phase, p['timeUnit'])


def chart_height(obj, width):
    """Reserve actual axes, tick labels and legend lines before sizing adjacent text."""
    ticks = []
    for axis in (obj['x'], obj['y']):
        step, span = axis.get('step', (axis['max']-axis['min'])/5), axis['max']-axis['min']
        if step <= 0 or span <= 0:
            raise ValueError('坐标单位步长及范围必须为正')
        ticks.append(int(span/step+.0001)+1)
    xt = obj['x']
    tick_w = max(ink_width(str(xt[k]), 11.5) for k in ('min','max')) + 10
    if width < max(195, 85+tick_w*(ticks[0]-1)):
        raise ValueError('横坐标刻度过密，请调整曲线宽度或刻度间隔')
    names = obj['series']
    legend = 0
    if len(names)>1:
        legend = 27*math.ceil(sum(ink_width(s['name'],11.5)+54 for s in names)/max(1,width-24))
    return 34+80+max(72, (ticks[1]-1)*17)+legend


def ensure_fit(required, available, label):
    if required > available + .25:
        raise ValueError(f'{label} 需要 {required:.1f}，可用 {available:.1f}，请调整分区或按问题拆页')


def body_for(p, header):
    area = list(resolve_header(header, chapter_label=p['chapter'], page_title=p['title'], tone='light')['body'])
    height = 0
    if p.get('conditions'):
        height = math.ceil(flow(p['conditions'], area[2]-14, 13.5)[2]+8)
        area[1] += height+7
        area[3] -= height+7
    return area, height


def ordered(items):
    return list(dict.fromkeys(items))


def choose(p):
    imgs, charts = p['images'], p['charts']
    if p.get('stages'):
        return 'roadmap-swimlane', '横读前后依赖，纵读并行任务，末列给出各自交付物。'
    if p.get('equations'):
        return 'derivation-ladder', '每步方程对应同一高度的几何、参数或物理解释，假设与限制紧邻相关步骤。'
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
    if p.get('scale'):
        # A page range is an explicit declaration by the author after reading the originals.
        bounds = p.get('range') or p['scale'].get('range')
        if not bounds or any(item.get('range', bounds)!=bounds for item in [p['scale'], *imgs]):
            raise ValueError('共用色标需要核实相同变量、单位、空间范围和量程')
        for key in ('variable','unit','limits','extent','palette'):
            declared = [item[key] for item in [p['scale'], *imgs] if key in item]
            if declared and any(a != declared[0] for a in declared):
                raise ValueError(f'色标或范围不一致 {key}，请分别标注')
    if (p.get('phases') or p.get('chartNotes')) and kind!='temporal-linked':
        raise ValueError('时序分段和曲线说明需要相应的时序证据')
    if p.get('columnNotes') and kind!='condition-matrix':
        raise ValueError('列注必须与工况矩阵中的列一一对应')
    if p.get('chartNotes') and len(p['charts'])!=1:
        raise ValueError('图旁解释需要明确关联一条响应图，双图可按证据问题分组')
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


def group_needs(p, text_w, chart_w):
    temporal = p['kind'] == 'temporal-linked'
    nc, table = len(p['charts']), p.get('table')
    chart_sizes = [chart_height(c, chart_w) for c in p['charts']]
    table_h = sum(table_heights(table, text_w))+2 if table else 0
    if p.get('tableHeading'):
        table_h += 34
    need = paragraphs(p['analysis'], text_w)[1]+2
    note_h = paragraphs(p.get('chartNotes', []), chart_w)[1]
    # Native chart plot area, tick labels, titles and legend cannot share space with prose.
    if temporal:
        total = max(max(chart_sizes, default=0)+(note_h+8 if note_h else 0),
                    table_h+need+(6 if table else 0))
    else:
        total = sum(chart_sizes)+table_h+need+(nc+int(bool(table)))*6
    return math.ceil(total+2), math.ceil(table_h), note_h, chart_sizes


def group_metrics(p, o):
    """Recheck concrete zones, including feedback overrides and inherited group geometry."""
    z = compose_body(p['kind'],p['area'],options=o)['zones']
    temporal = p['kind'] == 'temporal-linked'
    x,y,w,h = z['timeline' if temporal else 'matrix']
    h -= 34 + (44 if p.get('scale') else 0) + (32 if p.get('columnNotes') else 0)
    rows, cols, gap = o['gridRows'],o['gridCols'],o['gridGap']
    if not temporal:
        w -= 68
        h -= 30
    cw = (w-gap*(cols-1))/cols
    ch = (h-gap*(rows-1))/rows - (26 if temporal else 0) - (PHASE_H if p.get('phases') else 0)
    if min(cw,ch) <= 0:
        raise ValueError('图框面积不足')
    for start,end,label in phase_spans(p,cols):
        ensure_fit(ink_width(label,12.5,True)+16, (end-start+1)*(cw+gap)-gap, '阶段标签')
    fits = []
    for im in p['images']:
        iw, ih = im['pixels']
        factor = min(cw/iw, ch/ih, 1 if im.get('limited') else math.inf)
        if im.get('detailPx'):
            ensure_fit(14, im['detailPx']*factor, '图内关键标注')
        fits.append((iw*factor,ih*factor))
    for c, key in zip(p['charts'], ('curveTop','curveBot') if temporal else ('chartA','chartB')):
        ensure_fit(chart_height(c,z[key][2]), z[key][3], '曲线、坐标与图例')
    if p.get('table'):
        box = z['table']
        ensure_fit(sum(table_heights(p['table'], box[2]))+34*bool(p.get('tableHeading')),box[3],'表格及表题')
    budget = {}
    for key, parts in [('analysis',p['analysis']),('curveTopNotes',p.get('chartNotes'))]:
        if parts:
            if key not in z:
                raise ValueError('缺少分析区 '+key)
            _, _, tw, th = z[key]
            required = paragraphs(parts,tw)[1]
            ensure_fit(required,th,key)
            budget[key] = [round(required,1),round(th,1)]
    return fits, budget


def grid_fit(p, area, kind):
    """Reserve space for the full argument first. Fit actual images into feasible grids."""
    w, h = area[2:]
    n, nc = len(p['images']), len(p['charts'])
    temporal = kind == 'temporal-linked'
    table = p.get('table')
    grids = ([(r,n//r) for r in (1,2,3) if n%r == 0] if temporal
             else [(len(p['rows']),len(p['columns']))])
    shares = ([.39,.43,.47] if nc == 1 else [.51,.55,.59]) if temporal else [.55,.59,.63]
    if temporal and not nc:
        shares = [0]
    winner, best, failures = None,-1,[]
    for r,c in grids:
        for share in shares:
            o = dict(conditionHeight=0,gridRows=r,gridCols=c,gridGap=8,rowGap=6)
            try:
                tw = (w-16)*(1-share) if share else w
                cw = ((w-16)*share-10*(nc-1))/nc if temporal and nc else tw
                lower, th, notes, charts = group_needs(p,tw,cw)
                if temporal:
                    reserved = 34+44*bool(p.get('scale'))+8*(r-1)+r*(26+PHASE_H*bool(p.get('phases')))
                    ideal = reserved + r*(w-8*(c-1))/c/min(im['aspect'] for im in p['images'])
                    top = min(ideal, h-6-lower)
                    ensure_fit(reserved+r*52,top,'时序图与时间标注')
                    below = h-6-top
                    o.update(timelineShare=round(top/(h-6),6), curves=nc,
                             quantItems=(['table'] if table else [])+['analysis'],
                             quantWeights=([th] if table else [])+[round(below-th-6,2)])
                    if nc:
                        o['curvesShare'] = share
                    if notes:
                        o['curveNotesShare'] = round((notes+1)/(below-6),6)
                else:
                    ensure_fit(lower,h,'工况页右侧曲线、表格和分析')
                    surplus = h-lower
                    chart_sizes = [v+min(38,surplus/(nc+1)) for v in charts]
                    note = h-sum(chart_sizes)-th-(nc+int(bool(table)))*6
                    o.update(matrixShare=share, sideItems=['chartA','chartB'][:nc]+
                             (['table'] if table else [])+['analysis'],
                             sideWeights=chart_sizes+([th] if table else [])+[note])
                fits, budget = group_metrics(p,o)
                score = min(a*b for a,b in fits)**.5
                # Prefer the most readable data area, then avoid stranding caption space.
                if temporal:
                    score += .01*min(tw,cw)-.012*sum(v[1]-v[0] for v in budget.values())
                if score > best:
                    winner, best = o, score
            except ValueError as exc:
                failures.append(str(exc))
    if not winner:
        raise ValueError(f"{p['title']} 无可读候选，请调整相邻关系、改构图或拆页。"+' / '.join(ordered(failures))[:260])
    return winner

def _gutter(options, axis, default):
    return options.get(axis+'Gap', options.get('gap', default))


def _zones(p, defaults, fixed):
    return compose_body(p['kind'], p['area'], options=defaults | fixed)['zones']


def _reading_size(p, fixed, measure, base):
    """Enlarge type on light pages only when the actual wrapped rows still fit.
    Preserve reviewed geometry and shared-page typography.
    """
    if fixed or p.get('group'):
        return measure(p,fixed,base)
    for pt in (17, 16, 15):
        try:
            options = measure(p,fixed,pt)
        except ValueError:
            continue
        p['readingPt'] = pt
        return options
    return measure(p,fixed,base)


def _roadmap(p, fixed, pt):
    """Column widths affect every line break. Measure the tallest cell of each row."""
    head = ['任务', *p['stages'], '交付物']
    rows = [head, *p['lanes']]
    opt = dict(stages=len(p['stages']), lanes=len(p['lanes']), bottom=True)
    if any(fixed.get(k,v) != v for k,v in opt.items()):
        raise ValueError('泳道数、阶段数与分析分区须对应原材料')
    widths = [max(ink_width(v, pt+1 if not i else pt, not i or not j)
                  for i,v in enumerate(col))+12 for j,col in enumerate(zip(*rows))]
    # Give short task names and headings a legible minimum before weighting long prose.
    opt['columnWeights'] = [max(72,w)**.75 for w in widths]
    z = _zones(p,opt,fixed)
    needed = [max(flow(value,cell[2],pt+1 if not i else pt,not i or not j)[2]
                  for j,(cell,value) in enumerate(zip(z['headCols'],row)))+8
              for i,row in enumerate(rows)]
    gap = _gutter(fixed,'row',8)
    footer = paragraphs(p['analysis'],p['area'][2],pt-1)[1]+8
    if pt>14:
        needed[0] += 12
        footer += 12
    body = p['area'][3]-2*gap-needed[0]-footer
    ensure_fit(sum(needed[1:])+(len(p['lanes'])-1)*_gutter(fixed,'row',10),body,'技术路线泳道')
    opt.update(rowWeights=[needed[0],body,footer],laneWeights=needed[1:])
    z = _zones(p,opt,fixed)
    for height,box in zip(needed+[footer],[z['stageHead'],*(r['row'] for r in z['lanes']),z['footer']]):
        ensure_fit(height-8,box[3],'技术路线表头、任务或说明')
    return opt


def _literature(p, fixed, pt):
    parts, w, h = p['analysis'], *p['area'][2:]
    if not fixed.get('bottom',True):
        raise ValueError('文献分析需要紧邻证据表')
    question = flow(p['question'],w,17,True)[2]
    table = sum(table_heights(p['table'],w,pt,pt-.5))
    available = h-2*_gutter(fixed,'row',12)
    # A single analysis spans both columns. Otherwise share width according to wrapping.
    candidates = [fixed['gapShare']] if 'gapShare' in fixed else [.5,.4,.6,.3,.7]
    opt, best = None, math.inf
    for share in candidates:
        trial = dict(bottom=True,gapShare=share)
        z = _zones(p,trial,fixed)
        try:
            left = paragraphs(parts[:1],w if len(parts)==1 else z['gap'][2],pt)[1]
            right = paragraphs(parts[1:],z['entry'][2],pt)[1]
        except ValueError:
            continue
        if max(left,right) < best:
            opt, best = trial,max(left,right)
    ensure_fit(question+table+best,available,'文献问题、证据表与分析')
    padding = min(8 if pt==13 else pt*1.8,(available-question-table-best)/2)
    opt['rowWeights'] = [question+padding, available-question-best-2*padding, best+padding]
    z = _zones(p,opt,fixed)
    for key,need in [('question',question),('matrix',table),('gap',best)]:
        ensure_fit(need,z[key][3],'文献问题、证据表与分析')
    return opt


def _picture_height(item):
    """Smallest height required by the author's finest annotation, at original aspect."""
    return 14*item['pixels'][1]/item['detailPx'] if item.get('detailPx') else 0


def picture_box(item, box):
    """Use the same native-size cap and annotation check in planning and placement."""
    iw,ih = item['pixels']
    x,y,w,h = box
    if min(w,h)<=0:
        raise ValueError('图框面积不足，请调整分区或拆页')
    if item.get('limited'):
        box = [x+max(0,w-iw)/2,y+max(0,h-ih)/2,min(iw,w),min(ih,h)]
    if 'detailPx' in item and item['detailPx']*min(box[2]/iw,box[3]/ih) < 14:
        raise ValueError('图内关键标注过小，请扩大图框或换原稿 '+item['file'])
    return box


def step_layout(p, index, row, measure_only=False):
    """Plan and draw the same compact equation group. Keep a note even beside a figure."""
    item = p['equations'][index]
    parts = [a for a,j in zip(p['analysis'],p.get('analysisSteps',[])) if j==index+1]
    image = p['images'][index] if index<len(p['images']) else None
    table = p.get('table') if index==len(p['equations'])-1 else None
    x,y,w,h = row['eq']
    nx,ny,nw,nh = row['note']
    if not (image or table or item.get('note')):
        w = nx+nw-x
    title = max(31,flow(item['title'],w,16,True)[2])
    meaning = flow(item['meaning'],w,14)[2]
    analysis = paragraphs(parts,w)[1]
    number = flow(f'{index+1:02}',row['step'][2],23,True)[2]
    ensure_fit(number,40,'推导步骤号')
    # Linear OMML has 6 px horizontal margins. It must fit without clipping or shrinking.
    formula = re.sub(r'_(?:\{([^{}]+)\}|([a-zA-Z0-9]))',r'\1\2',item['math'])
    ensure_fit(ink_width(formula,18)+12,w,'原生公式 '+item['title'])
    text_h = 3+title+meaning+analysis+6
    note_h = flow(item['note'],nw,14)[2] if item.get('note') else 0
    pad = note_h+6 if note_h and (image or table) else 0
    evidence_h = sum(table_heights(table,nw)) if table else _picture_height(image) if image else 0
    minimum = max(text_h+46,note_h,evidence_h+pad)
    if measure_only:
        target = max(minimum,nw/image['aspect']+pad) if image else minimum
        return minimum,target
    ensure_fit(minimum,h,'推导步骤 '+item['title'])
    middle = min(66,h-text_h)
    y += (h-text_h-middle)/2
    out = dict(step=[row['step'][0],y,row['step'][2],40],title=[x,y+3,w,title],
               math=[x,y+3+title,w,middle],meaning=[x,y+3+title+middle,w,meaning],
               analysis=[x,y+text_h+middle-analysis,w,analysis],parts=parts,
               note=[nx,ny+nh-note_h,nw,note_h] if pad else row['note'],
               evidence=[nx,ny,nw,nh-pad])
    if image:
        picture_box(image,out['evidence'])
    return out


def _ladder(p, fixed):
    n = len(p['equations'])
    order = p.setdefault('analysisSteps',[min(j+1,n) for j in range(len(p['analysis']))])
    if len(order)!=len(p['analysis']) or any(type(j)!=int or not 1<=j<=n for j in order):
        raise ValueError('分析段须对应已有推导步骤')
    if fixed.get('steps',n)!=n:
        raise ValueError('推导层数与实际方程不符')
    opt = dict(steps=n,bottom=False)
    available = p['area'][3]-(n-1)*_gutter(fixed,'row',10)
    # Try the familiar split first. Wide expressions and dense parameter tables may
    # each need the extra column width. A reviewed split is never replaced.
    candidates = [[5,48,47],[5,58,37],[5,40,55],[5,68,27]]
    if 'rungWeights' in fixed:
        candidates = [fixed['rungWeights']]
    for weights in candidates:
        opt.update(rungWeights=weights)
        try:
            z = _zones(p,opt,fixed)
            minima,targets = zip(*(step_layout(p,i,z[f'rung{i+1}'],True) for i in range(n)))
            ensure_fit(sum(minima),available,'方程、物理意义与逐步说明')
            extra = available-sum(minima)
            desired = sum(targets)-sum(minima)
            share = min(1,extra/desired) if desired>0 else 0
            opt['stepWeights'] = [a+(b-a)*share+max(0,extra-desired)/n for a,b in zip(minima,targets)]
            z = _zones(p,opt,fixed)
            for i in range(n):
                step_layout(p,i,z[f'rung{i+1}'])
            return opt
        except ValueError as exc:
            failure = exc
    raise failure


def hero_boxes(p, z, opt):
    """An unaccompanied portrait can share its full height with the analysis."""
    main, data = z['hero'], z.get('readout')
    if 'summary' not in z:
        share = opt.get('analysisShare')
        if not share or p.get('table') or p['charts']:
            raise ValueError('主图缺少分析或定量证据区')
        main, notes = split_cols(main,[1-share,share],_gutter(opt,'col',18))
    else:
        notes = z['summary']
        if p.get('table') and data is None:
            data, notes = split_cols(notes,opt.get('bottomWeights',[40,60]),24)
    return main, data, notes


def _hero(p, fixed):
    item, table = p['images'][0], p.get('table')
    ratio = item['aspect']
    w,h = p['area'][2:]
    rail = (['auxChart'] if p['charts'] else [])+(['readout'] if table and ratio<2.4 else [])
    opt = dict(bottom=True,rail=rail,heroShare=1)
    usable = w-_gutter(fixed,'col',18)
    title = 30+(ink_width(p['figureTitle'],14,True)+3)/.982
    ideal_w = max(title,(h-34)*ratio)
    # An explicit horizontal split or reviewed feedback takes precedence.
    if 'analysisShare' in fixed and (rail or table or fixed.get('bottom') or 'upperShare' in fixed):
        raise ValueError('图旁分析与上下分区或辅助证据冲突，请明确调整分区')
    if (not rail and not table and (ideal_w<usable or 'analysisShare' in fixed) and
            (not any(k in fixed for k in ('upperShare','bottom','heroShare')) or 'analysisShare' in fixed)):
        side = dict(opt,bottom=False,analysisShare=round(1-ideal_w/usable,6))
        try:
            main,_,notes = hero_boxes(p,_zones(p,side,fixed),side | fixed)
            ensure_fit(flow(p['figureTitle'],main[2]-30,14,True)[2],28,'主图题')
            ensure_fit(paragraphs(p['analysis'],notes[2],14)[1],notes[3],'图旁分析')
            picture_box(item,[*main[:3],main[3]-34])
            return side
        except ValueError:
            if 'analysisShare' in fixed:
                raise
    if not fixed.get('bottom',True):
        raise ValueError('主图缺少分析区')
    height = h-_gutter(fixed,'row',14)
    if rail:
        opt['heroShare'] = min(.72,max(title/usable,ratio*(height-34)/usable))
    z = _zones(p,opt,fixed)
    main,data,notes = hero_boxes(p,z,opt | fixed)
    if (p['charts'] and 'auxChart' not in z) or ('readout' in rail and data is None):
        raise ValueError('主图缺少辅助证据区')
    ensure_fit(flow(p['figureTitle'],main[2]-30,14,True)[2],28,'主图题')
    if notes[2]>950 and len(p['analysis'])==2:
        need = max(paragraphs([part],box[2],14)[1] for part,box in
                   zip(p['analysis'],split_cols(notes,[1,1],28)))
    else:
        need = paragraphs(p['analysis'],notes[2],14)[1]
    chart_h = chart_height(p['charts'][0],z['auxChart'][2])-34 if p['charts'] else 0
    table_h = sum(table_heights(table,data[2])) if table else 0
    if 'readout' not in rail:
        need,table_h = max(need,table_h),0
    if len(rail)==2:
        opt['railWeights'] = [chart_h,table_h]
    rail_need = chart_h+table_h+(_gutter(fixed,'row',12) if len(rail)==2 else 0)
    # A reviewed lower table split used the original 32 px heading allowance.
    reviewed = not rail and 'bottomWeights' in fixed
    ideal = height*round((main[2]/ratio+32)/h,3) if reviewed else main[2]/ratio+34
    upper = min(height-need-6,max(ideal,rail_need,34+_picture_height(item)))
    ensure_fit(35,upper,'主图高度')
    opt['upperShare'] = round(upper/height,6)
    z = _zones(p,opt,fixed)
    main,data,notes = hero_boxes(p,z,opt | fixed)
    picture_box(item,[*main[:3],main[3]-34])
    ensure_fit(need,notes[3],'主图分析及读数')
    if table:
        ensure_fit(sum(table_heights(table,data[2])),data[3],'主图读数表')
    if p['charts']:
        ensure_fit(chart_h,z['auxChart'][3],'辅助曲线、坐标与图例')
    return opt


def detail_boxes(item, box):
    """Keep an uncertain fragment with its qualification, including at native size."""
    if not item.get('unknown'):
        return box,None
    x,y,w,h = box
    note = flow(item['unknown'],w,13)[2]
    ensure_fit(note+6+max(1,_picture_height(item)),h,'局部图与条件缺失说明')
    image = min(h-note-6,w/item['aspect'],item['pixels'][1] if item.get('limited') else math.inf)
    y += (h-note-6-image)/2
    return [x,y,w,image],[x,y+image+6,w,note]


def _geometry(p, fixed):
    imgs,table,charts = p['images'],p.get('table'),p['charts']
    right = int(bool(table))+int(bool(charts))
    opt = dict(bottom=False,leftCount=len(imgs),rightCount=right)
    if any(fixed.get(k)!=opt[k] for k in ('leftCount','rightCount') if k in fixed):
        raise ValueError('示意图周围的说明与辅助证据数量不符')
    available = p['area'][2]-_gutter(fixed,'col',16)*(1+bool(right))
    target = p['area'][3]*imgs[0]['aspect']/available
    # Start with the entire attainable height. Widen side columns if their contents need it.
    candidates = [fixed['centerShare']] if 'centerShare' in fixed else [
        min(target,share) for share in (.8,.7,.6,.5,.4,.3,.2)]
    for share in ordered(candidates):
        try:
            opt['centerShare'] = share
            z = _zones(p,opt,fixed)
            picture_box(imgs[0],z['center'])
            local = p['analysis'][:-1] if 'datum' in z else p['analysis']
            if 'datum' in z:
                ensure_fit(paragraphs(p['analysis'][-1:],z['datum'][2],15)[1],z['datum'][3],'几何说明')
            w,h = z['leftTop'][2],z['center'][3]
            gap = _gutter(fixed,'row',16)
            if local:
                ensure_fit(flow(p['figureTitle'],w-30,14,True)[2],28,'示意图题')
            need = paragraphs(local,w,14)[1]+34
            if len(imgs)>1:
                detail = imgs[1]
                ensure_fit(flow(detail['caption'],w-30,14,True)[2],28,'局部图题')
                note = flow(detail['unknown'],w,13)[2]+6 if detail.get('unknown') else 0
                ideal = min(w/detail['aspect'],detail['pixels'][1] if detail.get('limited') else math.inf)
                top = max(need,h-gap-34-note-ideal)
                ensure_fit(top+34+note+max(1,_picture_height(detail)),h-gap,'图旁说明及局部图')
                if 'leftWeights' not in fixed:
                    opt['leftWeights'] = [top,h-gap-top]
            if right:
                rw = z['rightTop'][2]
                if table:
                    ensure_fit(flow(table['title'],rw-30,14,True)[2],28,'参数表题')
                    th = sum(table_heights(table,rw))+34
                if charts:
                    ensure_fit(flow(charts[0]['title'],rw-30,14,True)[2],28,'辅助曲线题')
                    ch = chart_height(charts[0],rw)
                if right==2:
                    ensure_fit(th+ch,h-gap,'示意图旁参数表与曲线')
                    opt['rightWeights'] = [th,h-gap-th]
            z = _zones(p,opt,fixed)
            ensure_fit(need,z['leftTop'][3],'图旁分析')
            if len(imgs)>1:
                x,y,w,h = z['leftBot' if local else 'leftTop']
                picture_box(detail,detail_boxes(detail,[x,y+34,w,h-34])[0])
            if table:
                ensure_fit(th,z['rightTop'][3],'示意图旁参数表')
            if charts:
                ensure_fit(ch,z['rightBot' if table else 'rightTop'][3],'示意图旁辅助曲线')
            return opt
        except ValueError as exc:
            failure = exc
    raise failure


def adapt(p, area, kind, fixed=None):
    imgs, charts, table = p['images'], p['charts'], p.get('table')
    fixed = fixed or {}
    if kind in ('temporal-linked', 'condition-matrix'):
        return grid_fit(p, area, kind)
    if kind == 'hero-figure':
        return _hero(p,fixed)
    if kind == 'center-callout':
        return _geometry(p,fixed)
    if kind == 'derivation-ladder':
        return _ladder(p,fixed)
    if kind == 'paired-comparison':
        width = (area[2]-18)/2 if table else area[2]
        need = max(paragraphs(p['analysis'],width,14)[1]+8,
                   sum(table_heights(table,width))+10 if table else 0)
        return dict(tiers=len(imgs)//2, bottom=True, summary=True,
                    upperShare=min(.8 if table else .9,1-need/(area[3]-14)))
    if kind == 'validation-stack':
        # Fit the two aligned plots by their individual tick and legend budgets.
        available = area[3]
        if table:
            available -= 12+sum(table_heights(table,area[2]))+5
        for share in (.63,.56,.49):
            chart_w = (area[2]-18)*share
            try:
                minima = [chart_height(c,chart_w)+1 for c in charts]
                need = paragraphs(p['analysis'],area[2]-18-chart_w)[1]+1
                ensure_fit(max(need,sum(minima)+8*(len(charts)-1)),available,'基准、残差及统计')
            except ValueError:
                continue
            opts = dict(stackShare=share,diag=True,residual=len(charts)>1,stats=bool(table))
            if table:
                opts['upperShare'] = available/(area[3]-12)
            if len(minima)==2:
                opts['refShare'] = minima[0]/sum(minima)
            return opts
        raise ValueError('基准、残差或统计表空间不足，请调整或分解问题')
    if kind == 'roadmap-swimlane':
        return _reading_size(p,fixed,_roadmap,14)
    return _reading_size(p,fixed,_literature,13)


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
        p.pop('readingPt', None)  # derived from measured content, never a raw override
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
        if 'widths' in fix:
            if not p.get('table'):
                raise ValueError('没有表格，不能指定列宽')
            p['table']['widths'] = fix['widths']
        if fix:
            if not fix.get('reason'):
                raise ValueError('记录实际渲染问题与修正依据')
            p['revision'] = fix['reason']
        fixed = {**p.get('options',{}), **fix.get('options',{})}
        if prior:
            if signature(p) != signature(prior):
                raise ValueError(f"{p['id']} 同组证据、尺度或比较变量漂移，核实来源及分组")
            if any(prior['options'].get(k)!=v for k,v in fix.get('options',{}).items()):
                raise ValueError('同组几何请在首张比较页修正')
            fixed = prior['options'].copy()
            if p.get('table'):
                p['table']['widths'] = prior['table']['widths']
            reason = f"沿用第 {prior['number']} 页的图序、尺度与位置，便于直接翻页比较。"
        elif p.get('group'):
            groups[p['group']] = p
        expected = adapt(p, p['area'], kind, fixed)
        opts = fixed if prior else expected | fixed
        p['options'] = opts
        if expected.get('bottom') and not opts.get('bottom'):
            raise ValueError('该分区承载实质分析或比较表，撤区前请先重新安放证据')
        for k in ('leftCount','rightCount','diag','residual','stats','rail','summary'):
            if k in expected and opts[k] != expected[k]:
                raise ValueError(f'{k} 与实际材料不匹配，请只调整几何比例')
        if kind == 'roadmap-swimlane' and (opts['stages'] != len(p['stages']) or opts['lanes'] != len(p['lanes'])):
            raise ValueError('任务数、阶段数与泳道材料不符')
        if kind in ('condition-matrix','temporal-linked'):
            keys = ('curves', 'quantItems') if kind == 'temporal-linked' else ('sideItems',)
            if kind=='temporal-linked' and bool(opts.get('curveNotesShare'))!=bool(p.get('chartNotes')):
                raise ValueError('曲线说明须与实际分析对应')
            if any(opts[k] != expected[k] for k in keys):
                raise ValueError('可调整比例，不能删除证据或保留空模块')
            if opts['gridRows']*opts['gridCols'] != len(p['images']) or (
                kind == 'condition-matrix' and opts['gridCols'] != len(p['columns'])):
                raise ValueError('行列数与证据不匹配')
        zones = compose_body(kind, p['area'], options=opts)['zones']
        if kind in ('condition-matrix','temporal-linked'):
            fits, budget = group_metrics(p,opts)
            p['fit'] = {'imageMinPx':[round(min(s),1) for s in zip(*fits)], 'textRequiredAvailable':budget}
        if kind == 'hero-figure' and 'auxChart' not in zones and p['charts']:
            raise ValueError('已有曲线需要保留辅助区')
        if kind == 'hero-figure' and 'analysisShare' in opts:
            reason += '主图与分析并排，保留原图比例和完整净高。'
        elif kind == 'hero-figure' and 'auxChart' not in zones and 'readout' not in zones:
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
                    '几何　'+json.dumps(p['options'], ensure_ascii=False,default=str),
                    *(['','正文字号　'+str(p['readingPt'])+' pt'] if 'readingPt' in p else []),
                    *(['','最小帧宽高（1280 × 720 设计坐标）　'+' × '.join(map(str,p['fit']['imageMinPx']))] if p.get('fit') else []),
                    *(['','阶段　'+'、'.join(phase_label(v,p['timeUnit']) for v in p['phases'])] if p.get('phases') else []),
                    *(['','图旁说明　'+'、'.join(k for k,_ in p['chartNotes'])] if p.get('chartNotes') else []),
                    *(['','列宽权重　'+str(p['table']['widths'])] if p.get('table') else []),
                    *['\n核查　'+v for v in p['warnings']],
                    *(['', '实页修正　'+p['revision']] if p.get('revision') else [])])
    return '\n'.join(out)+'\n'
