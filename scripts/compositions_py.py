"""Nine pure-white (#FFFFFF) body spatial composition skeletons (1:1 mirror of scripts/compositions.mjs).
Decoupled from header_profiles_py and background color: each composition returns concrete
[left, top, width, height] zones with distinct scale hierarchy, cross-column spans, and reading order.
"""

COMPOSITION_CATALOG = {
    'hero-figure': ('主图统领', '大主图识现象 → 右侧窄栏查曲线与读数 → 底部通栏收束机理与边界'),
    'condition-matrix': ('多工况矩阵', '顶行读共用条件 → 左全高矩阵横纵比对 → 右纵列查曲线、定量表与解释'),
    'temporal-linked': ('时序联动', '顶行条件 → 上部通栏按时间轴横向读演化 → 下左对齐时间曲线 → 下右查表与分析'),
    'paired-comparison': ('双方案逐项对照', '左右双轨按证据层逐级横向对照（分布 → 响应）→ 底部通栏汇总差异与代价'),
    'derivation-ladder': ('公式推导阶梯', '自上而下按推导阶梯推进，每阶左读方程、右核物理含义或几何参数 → 底栏查假设'),
    'center-callout': ('中心示意展开', '锚定居中系统/几何主图 → 沿引线分读左右编号局部模块 → 底栏核对全域定量口径'),
    'literature-matrix': ('文献证据矩阵', '顶部明确核心问题 → 中部通栏主表按维度纵横比对 → 底部双栏归纳缺口与切入点'),
    'validation-stack': ('验证纵向对齐', '上部基准对照与中部残差曲线共用横轴上下定位 → 右侧与下部查统计量及适用范围'),
    'roadmap-swimlane': ('技术路线泳道', '横向按阶段推进、纵向分并行任务泳道追踪交汇依赖 → 右端核对交付物与判据'),
}


def _r(v):
    return round(float(v), 1)


def split_rows(box, weights, gap=12.0):
    x, y, w, h = box
    n = len(weights)
    avail = h - gap * (n - 1)
    tot = float(sum(weights))
    out, cy = [], float(y)
    for wt in weights:
        rh = avail * wt / tot
        out.append([_r(x), _r(cy), _r(w), _r(rh)])
        cy += rh + gap
    return out


def split_cols(box, weights, gap=16.0):
    x, y, w, h = box
    n = len(weights)
    avail = w - gap * (n - 1)
    tot = float(sum(weights))
    out, cx = [], float(x)
    for wt in weights:
        cw = avail * wt / tot
        out.append([_r(cx), _r(y), _r(cw), _r(h)])
        cx += cw + gap
    return out


def compose_body(kind: str, body_area, gap: float = 16.0, condition_height: float = 24.0) -> dict:
    if kind not in COMPOSITION_CATALOG:
        raise ValueError(f'未知的正文构图类型 {kind}，可选：{", ".join(COMPOSITION_CATALOG)}')
    name, reading = COMPOSITION_CATALOG[kind]
    x, y, w, h = [float(v) for v in body_area]
    b = [x, y, w, h]
    if kind == 'hero-figure':
        upper, summary = split_rows(b, [75, 25], 14)
        hero, rail = split_cols(upper, [68, 32], 18)
        aux_chart, readout = split_rows(rail, [58, 42], 12)
        zones = {'hero': hero, 'auxChart': aux_chart, 'readout': readout, 'summary': summary}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    if kind == 'condition-matrix':
        cond = [_r(x), _r(y), _r(w), _r(condition_height)]
        main = [_r(x), _r(y + condition_height + 8), _r(w), _r(h - condition_height - 8)]
        matrix, side = split_cols(main, [61, 39], gap)
        ca, cb, tb, an = split_rows(side, [31, 31, 19, 19], 8)
        zones = {'condition': cond, 'matrix': matrix, 'side': side, 'chartA': ca, 'chartB': cb, 'table': tb, 'analysis': an}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    if kind == 'temporal-linked':
        cond = [_r(x), _r(y), _r(w), _r(condition_height)]
        rest = [_r(x), _r(y + condition_height + 8), _r(w), _r(h - condition_height - 8)]
        timeline, lower = split_rows(rest, [45, 55], 12)
        curves, quant = split_cols(lower, [54, 46], gap)
        c1, c2 = split_cols(curves, [1, 1], 10)
        tb, an = split_rows(quant, [52, 48], 10)
        zones = {'condition': cond, 'timeline': timeline, 'curveTop': c1, 'curveBot': c2, 'table': tb, 'analysis': an}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    if kind == 'paired-comparison':
        tiers, summary_tb = split_rows(b, [68, 32], 14)
        t1, t2 = split_rows(tiers, [52, 48], 12)
        lt, rt = split_cols(t1, [1, 1], 24)
        lm, rm = split_cols(t2, [1, 1], 24)
        zones = {'leftTop': lt, 'rightTop': rt, 'leftMid': lm, 'rightMid': rm, 'summaryTable': summary_tb}
        return {'kind': kind, 'name': name, 'reading': reading, 'spineX': _r(x + w / 2), 'zones': zones}
    if kind == 'derivation-ladder':
        r1, r2, r3, assump = split_rows(b, [29, 29, 29, 13], 10)
        def _rung(r):
            st, eq, nt = split_cols(r, [7, 43, 50], 14)
            return {'row': r, 'step': st, 'eq': eq, 'note': nt}
        zones = {'rung1': _rung(r1), 'rung2': _rung(r2), 'rung3': _rung(r3), 'assumptions': assump}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    if kind == 'center-callout':
        arena, datum = split_rows(b, [85, 15], 12)
        lc, center, rc = split_cols(arena, [26, 48, 26], 16)
        lt, lb = split_rows(lc, [1, 1], 16)
        rt, rb = split_rows(rc, [1, 1], 16)
        zones = {'center': center, 'leftTop': lt, 'leftBot': lb, 'rightTop': rt, 'rightBot': rb, 'datum': datum}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    if kind == 'literature-matrix':
        q, mat, low = split_rows(b, [11, 68, 21], 12)
        gap_z, ent_z = split_cols(low, [1, 1], 24)
        zones = {'question': q, 'matrix': mat, 'gap': gap_z, 'entry': ent_z}
        return {'kind': kind, 'name': name, 'reading': reading, 'spineX': _r(x + w / 2), 'zones': zones}
    if kind == 'validation-stack':
        upper, stats = split_rows(b, [72, 28], 12)
        stack, diag = split_cols(upper, [66, 34], 18)
        ref_c, res_c = split_rows(stack, [53, 47], 8)
        zones = {'refChart': ref_c, 'resChart': res_c, 'diag': diag, 'statsTable': stats}
        return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
    # roadmap-swimlane
    sh, la, ft = split_rows(b, [9, 79, 12], 8)
    cw = [14, 18, 18, 18, 18, 14]
    hc = split_cols(sh, cw, 10)
    lanes = []
    for lr in split_rows(la, [1, 1, 1], 10):
        cs = split_cols(lr, cw, 10)
        lanes.append({'row': lr, 'label': cs[0], 'stages': cs[1:5], 'deliverable': cs[5]})
    zones = {'stageHead': sh, 'headCols': hc, 'lanes': lanes, 'footer': ft}
    return {'kind': kind, 'name': name, 'reading': reading, 'zones': zones}
