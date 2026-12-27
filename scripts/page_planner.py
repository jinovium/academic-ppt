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
from compositions_py import compose_body, COMPOSITION_CATALOG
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
        p['table']['widths'] = [round(max(estimate_width(str(v), 12.5) for v in col) + 22)
                                for col in zip(*rows)]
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


def table_heights(obj, width):
    weights = obj['widths']
    if len(weights) != len(obj['rows'][0]) or min(weights) <= 0:
        raise ValueError('表格列宽权重必须与列一一对应且为正')
    # Native cells have 5 px left/right margins, 2 px top/bottom.
    widths = [width*weight/sum(weights)-10 for weight in weights]
    return [max(flow(value,w,12.5 if i==0 else 13,i==0)[2] for value,w in zip(row,widths))+4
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

def adapt(p, area, kind):
    imgs, charts, table = p['images'], p['charts'], p.get('table')
    if kind in ('temporal-linked', 'condition-matrix'):
        return grid_fit(p, area, kind)
    if kind == 'hero-figure':
        ratio = imgs[0]['aspect']
        rail = (['auxChart'] if charts else []) + (['readout'] if table and ratio < 2.4 else [])
        upper = min(.77, max(.56, (area[2]/ratio+32)/area[3])) if not rail else .73
        low_w = (area[2]-24)*.6 if table and 'readout' not in rail else area[2]
        need = paragraphs(p['analysis'],low_w,14)[1]+6
        if table and 'readout' not in rail:
            need = max(need,sum(table_heights(table, (area[2]-24)*.4)))
        upper = min(upper,1-need/(area[3]-14))
        ensure_fit(118,upper*(area[3]-14),'主图高度')
        return dict(bottom=True, rail=rail, heroShare=min(.72, max(.42, ratio*.35)) if rail else 1,
                    upperShare=round(upper, 3))
    if kind == 'center-callout':
        size = (area[3]*.79-30)*imgs[0]['aspect']/area[2]
        center = round(min(.52, max(.26, size)),3)
        sides = int(bool(table or charts))+1
        side_w = (area[2]-16*sides)*(1-center)/sides
        need = paragraphs(p['analysis'],side_w,14)[1]+36
        opt = dict(centerShare=center, bottom=False, leftCount=1+int(len(imgs)>1),
                   rightCount=int(bool(table))+int(bool(charts)))
        if len(imgs)>1:
            remain = area[3]-16
            top = max(need, .50*remain)
            ensure_fit(top+118,remain,'图旁分析和辅助图')
            opt['leftWeights'] = [top,remain-top]
        return opt
    if kind == 'derivation-ladder':
        n = len(p['equations'])
        steps = [1.0]*n
        for i, im in enumerate(imgs):
            steps[i] = max(.85, min(1.5, area[2]*.46/im['aspect']/(area[3]*.82/n)))
        if table:
            steps[-1] = max(1, len(table['rows'])*32/(area[3]*.82/n))
        order = p.setdefault('analysisSteps',[min(j+1,n) for j in range(len(p['analysis']))])
        if len(order)!=len(p['analysis']) or any(type(j)!=int or not 1<=j<=n for j in order):
            raise ValueError('分析段须对应已有推导步骤')
        for j in range(n):
            attached = [part for k,part in zip(order,p['analysis']) if k==j+1]
            extra = paragraphs(attached, area[2]*.455,13)[1]
            steps[j] = max(steps[j], (extra+148)*n/area[3])
        return dict(steps=n, rungWeights=[5, 48, 47] if imgs or table else [6, 55, 39],
                    stepWeights=steps, bottom=False)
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
        need = paragraphs(p['analysis'],area[2],14)[1]+8
        return dict(stages=len(p['stages']), lanes=len(p['lanes']), bottom=True,
                    rowWeights=[46,area[3]-62-need,need])
    need = max(paragraphs(p['analysis'][:1],(area[2]-24)/2,14)[1],
               paragraphs(p['analysis'][1:],(area[2]-24)/2,14)[1])+10
    return dict(bottom=True,rowWeights=[56,area[3]-80-need,need])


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
        if 'widths' in fix:
            if not p.get('table'):
                raise ValueError('没有表格，不能指定列宽')
            p['table']['widths'] = fix['widths']
        expected = adapt(p, p['area'], kind)
        opts = expected.copy()
        opts.update(p.get('options', {}))
        if fix:
            if not fix.get('reason'):
                raise ValueError('记录实际渲染问题与修正依据')
            opts.update(fix.get('options', {}))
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
                    '几何　'+json.dumps(p['options'], ensure_ascii=False,default=str),
                    *(['','最小帧宽高（1280 × 720 设计坐标）　'+' × '.join(map(str,p['fit']['imageMinPx']))] if p.get('fit') else []),
                    *(['','阶段　'+'、'.join(phase_label(v,p['timeUnit']) for v in p['phases'])] if p.get('phases') else []),
                    *(['','图旁说明　'+'、'.join(k for k,_ in p['chartNotes'])] if p.get('chartNotes') else []),
                    *(['','列宽权重　'+str(p['table']['widths'])] if p.get('table') else []),
                    *['\n核查　'+v for v in p['warnings']],
                    *(['', '实页修正　'+p['revision']] if p.get('revision') else [])])
    return '\n'.join(out)+'\n'
