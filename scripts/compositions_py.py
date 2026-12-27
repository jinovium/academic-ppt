"""Nine pure-white (#FFFFFF) body spatial composition skeletons (1:1 mirror of scripts/compositions.mjs).
Decoupled from header_profiles_py and background color: each composition returns concrete
[left, top, width, height] zones with distinct scale hierarchy, cross-column spans, and reading order.
"""

import math

COMPOSITION_CATALOG = {
    'hero-figure': ('主图统领', '大主图识现象 → 右侧窄栏查曲线与读数 → 对照机理分析与边界'),
    'condition-matrix': ('多工况矩阵', '顶行读共用条件 → 左全高矩阵横纵比对 → 右纵列查曲线、定量表与解释'),
    'temporal-linked': ('时序联动', '顶行条件 → 上部通栏按时间轴横向读演化 → 下左对齐时间曲线 → 下右查表与分析'),
    'paired-comparison': ('双方案逐项对照', '左右双轨按证据层逐级横向对照（分布 → 响应）→ 逐项核查差异与代价'),
    'derivation-ladder': ('公式推导阶梯', '自上而下按推导阶梯推进，每阶左读方程、右核物理含义或几何参数 → 核对各步假设'),
    'center-callout': ('中心示意展开', '锚定居中系统/几何主图 → 沿引线分读左右编号局部模块 → 对照全域定量口径'),
    'literature-matrix': ('文献证据矩阵', '顶部明确核心问题 → 中部通栏主表按维度纵横比对 → 对照缺口与切入点'),
    'validation-stack': ('验证纵向对齐', '上部基准对照与中部残差曲线共用横轴上下定位 → 右侧与下部查统计量及适用范围'),
    'roadmap-swimlane': ('技术路线泳道', '横向按阶段推进、纵向分并行任务泳道追踪交汇依赖 → 右端核对交付物与判据'),
}


def _number(value, name):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError(f'{name} 须为非负有限数')
    return value


def _box(box):
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        raise ValueError('正文区域需要左、上、宽、高四个量')
    x, y, w, h = [_number(v, '区域坐标') for v in box]
    if min(w, h) < 0.1:
        raise ValueError('分区没有可用空间，请调整比例或拆页')
    return [x, y, w, h]


def _weights(ws, n):
    if not isinstance(ws, (list, tuple)) or len(ws) != n or n < 1:
        raise ValueError(f'需要 {n} 个分区权重')
    if any(_number(v, '权重') == 0 for v in ws):
        raise ValueError('分区权重必须为正')
    return ws


def _split(box, weights, gap, axis):
    box = _box(box)
    _weights(weights, len(weights))
    total = sum(weights)
    available = box[axis+2] - _number(gap, '间隔') * (len(weights) - 1)
    pieces = []
    for weight in weights:
        length = available * weight / total
        piece = box.copy()
        piece[axis+2] = length
        pieces.append(_box([round(float(v), 1) for v in piece]))
        box[axis] += length + gap
    return pieces


def split_rows(box, weights, gap=12.0):
    return _split(box, weights, gap, 1)


def split_cols(box, weights, gap=16.0):
    return _split(box, weights, gap, 0)


def compose_body(kind: str, body_area, gap: float = 16.0, condition_height: float = 24.0, *, options=None) -> dict:
    """Mirror composeBody(kind, area, options). The caller determines evidence semantics.

    Shares divide usable space after gutters. Empty lists remove optional blocks.
    Use bottom=False when no independent bottom evidence needs its own region.
    This does not remove conditions, quantitative side panels or validation stats.
    curveNotesShare reserves space under each existing temporal response curve.
    grid and tableCols are subdivisions of existing zones, never extra panels.
    Keep positional gap / condition_height for the original calibration decks.
    """
    if not isinstance(kind, str) or kind not in COMPOSITION_CATALOG:
        raise ValueError(f'未知的正文构图类型 {kind}，可选：{", ".join(COMPOSITION_CATALOG)}')
    o = {} if options is None else options
    if not isinstance(o, dict):
        raise ValueError('options 须为对象')
    name, reading = COMPOSITION_CATALOG[kind]
    b = _box(body_area)
    x, y, w, h = b
    z = {}
    result = {'kind': kind, 'name': name, 'reading': reading, 'zones': z}
    for key in ('gap', 'colGap', 'rowGap', 'gridGap'):
        if key in o:
            _number(o[key], key)

    def count(key, default, minimum=1, maximum=1000):
        n = o.get(key, default)
        if type(n) is not int or not minimum <= n <= maximum:
            raise ValueError(f'{key} 须为 {minimum} 到 {maximum} 之间的整数')
        return n

    def flag(key):
        val = o.get(key, True)
        if type(val) is not bool:
            raise ValueError(f'{key} 须为布尔值')
        return val

    def share(key, default, allow_full=False):
        ratio = _number(o.get(key, default), key)
        if not 0 < ratio < 1 and not (allow_full and ratio == 1):
            raise ValueError(f'{key} 比例超界')
        return ratio * 100

    def ratio(key, default):
        first = share(key, default)
        return [first, 100-first]

    def rows(area, weights, gutter):
        return split_rows(area, weights, o.get('rowGap', o.get('gap', gutter)))

    def cols(area, weights, gutter):
        return split_cols(area, weights, o.get('colGap', o.get('gap', gutter)))

    def weights(key, defaults):
        return _weights(o.get(key, defaults), len(defaults))

    def items(key, defaults):
        keys = o.get(key, list(defaults))
        if (not isinstance(keys, list) or any(not isinstance(k, str) or k not in defaults for k in keys)
                or len(set(keys)) != len(keys)):
            raise ValueError(f'{key} 须为互异分区名列表，可选 {list(defaults)}')
        return keys

    def fill(area, keys, defaults, option, gutter):
        sizes = weights(option, [defaults[k] for k in keys])
        z.update(zip(keys, rows(area, sizes, gutter)))

    bottom = flag('bottom')

    def bands(defaults, gutter):
        # Without a footer, accept two explicit weights or merge the old last
        # weight into the evidence band, preserving the header's share.
        supplied = o.get('rowWeights', defaults)
        if not bottom and isinstance(supplied, (list, tuple)) and len(supplied) == 2:
            sizes = _weights(supplied, 2)
        else:
            sizes = weights('rowWeights', defaults)
            if not bottom:
                sizes = [sizes[0], sizes[1]+sizes[2]]
        parts = rows(b, sizes, gutter)
        return parts if bottom else [*parts, None]

    if kind in ('temporal-linked', 'condition-matrix'):
        ch = _number(o.get('conditionHeight', condition_height), 'conditionHeight')
        if ch:
            pad = o.get('rowGap', o.get('gap', 8))
            z['condition'] = _box([round(float(v), 1) for v in [x, y, w, ch]])
            b = _box([round(float(v), 1) for v in [x, y+ch+pad, w, h-ch-pad]])

    if kind == 'hero-figure':
        upper, summary = rows(b, ratio('upperShare', .75), 14) if bottom else (b, None)
        defaults = {'auxChart': 58, 'readout': 42}
        rail = items('rail', defaults)
        pct = share('heroShare', .68, True)
        if rail and pct < 100:
            z['hero'], right = cols(upper, [pct, 100-pct], 18)
            fill(right, rail, defaults, 'railWeights', 12)
            if len(rail) == 1:
                result['reading'] = '定位主图 → 核查右侧辅助证据 → 结合相邻分析核查边界'
        else:
            z['hero'] = upper
            result['reading'] = '通栏主图识别现象 → 结合相邻分析核查边界'
        if summary:
            z['summary'] = summary
        else:
            result['reading'] = '定位主图 → 核查右侧辅助证据' if rail and pct < 100 else '通栏主图识别现象'

    elif kind == 'condition-matrix':
        defaults = {'chartA': 31, 'chartB': 31, 'table': 19, 'analysis': 19}
        side = items('sideItems', defaults)
        if side:
            z['matrix'], z['side'] = cols(b, ratio('matrixShare', .61), gap)
            fill(z['side'], side, defaults, 'sideWeights', 8)
        else:
            z['matrix'] = b
        if o:
            result['reading'] = '按行列因素交叉比较' + (' → 对照右侧证据' if side else '')

    elif kind == 'temporal-linked':
        n = count('curves', 2, 0, 2)
        notes = _number(o.get('curveNotesShare', 0), 'curveNotesShare')
        if notes > .9:
            raise ValueError('curveNotesShare 比例须在 0 到 0.9 之间')
        defaults = {'table': 52, 'analysis': 48}
        quant = items('quantItems', defaults)
        if n or quant:
            z['timeline'], lower = rows(b, ratio('timelineShare', .45), 12)
            if n and quant:
                charts, data = cols(lower, ratio('curvesShare', .54), gap)
            else:
                charts = data = lower
            if n:
                for key, pane in zip(('curveTop', 'curveBot'), cols(charts, [1]*n, 10)):
                    if notes:
                        z[key], z[key+'Notes'] = rows(pane, [1-notes, notes], 8)
                    else:
                        z[key] = pane
            if quant:
                fill(data, quant, defaults, 'quantWeights', 10)
        else:
            z['timeline'] = b
        if o:
            result['reading'] = '沿真实时刻读演化' + (' → 对应响应曲线' if n else '') + (' → 核查下方定量解释' if quant else '')

    elif kind == 'paired-comparison':
        n = count('tiers', 2)
        tiers, summary = b, None
        if flag('summary') and bottom:
            tiers, summary = rows(b, ratio('upperShare', .68), 14)
        tier_rows = rows(tiers, weights('tierWeights', [52, 48] if n == 2 else [1]*n), 12)
        pairs = [dict(zip(('left', 'right'), cols(row, [1, 1], 24))) for row in tier_rows]
        if 'tiers' in o:
            z['tiers'] = pairs
        else:
            for suffix, pair in zip(('Top', 'Mid'), pairs):
                z.update({k+suffix: v for k, v in pair.items()})
        if summary:
            z['summaryTable'] = summary
        result['spineX'] = round(float(x+w/2), 1)
        if o:
            result['reading'] = '同一层左右对照 → 自上向下核查各项证据'

    elif kind == 'derivation-ladder':
        n = count('steps', 3)
        heights = weights('stepWeights', [1]*n)
        if bottom:
            pct = share('ladderShare', .87)
            total = sum(heights)
            heights = [pct*v/total for v in heights] + [100-pct]
        levels = rows(b, heights, 10)
        for i, row in enumerate(levels[:n], 1):
            st, eq, note = cols(row, weights('rungWeights', [7, 43, 50]), 14)
            z[f'rung{i}'] = {'row': row, 'step': st, 'eq': eq, 'note': note}
        if bottom:
            z['assumptions'] = levels[-1]
        else:
            result['reading'] = '自上而下推导 → 逐步对照方程、物理含义和参数'

    elif kind == 'center-callout':
        arena, datum = rows(b, ratio('arenaShare', .85), 12) if bottom else (b, None)
        left, right = count('leftCount', 2, 0), count('rightCount', 2, 0)
        pct = share('centerShare', .48)
        edge = (100-pct) / max(1, bool(left)+bool(right))
        boxes = cols(arena, ([edge] if left else []) + [pct] + ([edge] if right else []), 16)
        z['center'] = boxes[bool(left)]
        for side, n, col in [('left', left, boxes[0]), ('right', right, boxes[-1])]:
            if n:
                for i, part in enumerate(rows(col, weights(side+'Weights', [1]*n), 16)):
                    z[side + (('Top', 'Bot')[i] if i < 2 else str(i+1))] = part
        if datum:
            z['datum'] = datum
        if not bottom or not left or not right:
            result['reading'] = '定位几何主图 → 核对测点与边界'

    elif kind == 'literature-matrix':
        z['question'], z['matrix'], low = bands([11, 68, 21], 12)
        if low:
            z['gap'], z['entry'] = cols(low, ratio('gapShare', .5), 24)
            result['spineX'] = round((z['gap'][0]+z['gap'][2]+z['entry'][0])/2, 1)
        else:
            result['reading'] = '核对核心问题 → 按相同维度比对各行证据'

    elif kind == 'validation-stack':
        upper, stats, diag = b, None, None
        if flag('stats'):
            upper, stats = rows(b, ratio('upperShare', .72), 12)
        stack = upper
        if flag('diag'):
            stack, diag = cols(upper, ratio('stackShare', .66), 18)
        if flag('residual'):
            z['refChart'], z['resChart'] = rows(stack, ratio('refShare', .53), 8)
        else:
            z['refChart'] = stack
        if diag:
            z['diag'] = diag
        if stats:
            z['statsTable'] = stats
        if o:
            result['reading'] = '对照基准与计算结果' + (' → 同轴定位残差' if 'resChart' in z else '') + (' → 核查统计量' if 'statsTable' in z else '')

    else:  # roadmap-swimlane
        stages, lanes = count('stages', 4), count('lanes', 3)
        z['stageHead'], area, footer = bands([9, 79, 12], 8)
        widths = weights('columnWeights', [14] + [72/stages]*stages + [14])
        z['headCols'] = cols(z['stageHead'], widths, 10)
        z['lanes'] = []
        for row in rows(area, weights('laneWeights', [1]*lanes), 10):
            cs = cols(row, widths, 10)
            z['lanes'].append({'row': row, 'label': cs[0], 'stages': cs[1:-1], 'deliverable': cs[-1]})
        if footer:
            z['footer'] = footer

    if 'gridRows' in o or 'gridCols' in o:
        grid = z.get('matrix', z.get('timeline'))
        nr, nc = count('gridRows', None), count('gridCols', None)
        if not grid or nr*nc > 10000:
            raise ValueError('请为矩阵或时序页指定可用的图组行列数')
        gutter = o.get('gridGap', 6)
        result['grid'] = [split_cols(r, [1]*nc, gutter) for r in split_rows(grid, [1]*nr, gutter)]
    if 'tableWeights' in o:
        area = next((z[k] for k in ('table', 'statsTable', 'summaryTable') if k in z), None)
        if kind == 'literature-matrix':
            area = z['matrix']
        if not area or not isinstance(o['tableWeights'], list):
            raise ValueError('需要表格分区和列宽权重数组')
        result['tableCols'] = split_cols(area, o['tableWeights'], 0)
    return result
