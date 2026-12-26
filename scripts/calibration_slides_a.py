"""Pure-white (#FFFFFF) body composition builders — Part A (Slides 2–5).
All slides fix header='heu-reference' and pure white '#FFFFFF' background,
organizing content via open alignment, spacing, font hierarchy, thin rules, and numbering (no boxed cards).
"""
from pathlib import Path
from PIL import Image
import calibration_ppt_helpers as h
from compositions_py import compose_body

NOTICE = '排版示例，非科研结果'


def add_blank_slide(prs):
    blank = min(prs.slide_layouts, key=lambda lo: len(lo.placeholders))
    slide = prs.slides.add_slide(blank)
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)
    return slide


def fit_pic(slide, img_path: Path, box, name='示意图'):
    with Image.open(img_path) as im:
        iw, ih = im.size
    bx, by, bw, bh = box
    sc = min(bw / iw, bh / ih)
    w, ht = iw * sc, ih * sc
    pic = slide.shapes.add_picture(str(img_path), h.px(bx + (bw - w) / 2), h.px(by + (bh - ht) / 2),
                                   width=h.px(w), height=h.px(ht))
    pic.name = name
    return pic


def open_heading(slide, box, num_tag, title, accent='#004EA2', pt=11.5, rule=True, name='模块标题'):
    """Unboxed academic section header: colored number index + dark bold label + optional thin hairline."""
    x, y, w, ht = box
    h.add_textbox(slide, [x, y, 28, ht - 2], num_tag, font='Bahnschrift', pt=pt + 0.5,
                  color=accent, bold=True, pad=(0, 0, 0, 0), name=f'{name}/序号')
    h.add_textbox(slide, [x + 28, y, w - 28, ht - 2], title, font='微软雅黑', pt=pt,
                  color='#122436', bold=True, pad=(0, 0, 0, 0), name=name)
    if rule:
        h.add_rule(slide, x, y + ht - 1, x + w, y + ht - 1, 0.75, '#D2DCE6', name=f'{name}/细线')


def _shared_results_payload(ds):
    cond = h.keep_units('共用条件：600 × 360 mm 平板解析压力场  |  固定移速 c = 30 mm/ms  |  A：P = 100 kPa, a = 50 mm  |  B：P = 50 kPa, a = 100 mm  |  误差棒为合成示例')
    rows = [['时刻 t (ms)', 'p_M(A) (kPa)', 'p_M(B) (kPa)', 'F_A (kN)', 'F_B (kN)', '(F_B−F_A)/F_A']]
    for r in ds['summary']:
        rows.append([f"{r['t']}", f"{r['pA']:.2f}", f"{r['pB']:.2f}", f"{r['FA']:.4f}", f"{r['FB']:.4f}", f"{r['relF']:+.2f}%"])
    s_p = [
        {'name': '方案 A (P=100, a=50)', 'x': ds['t'], 'y': ds['pM_A'], 'color': '#004EA2', 'err': ds['err_pA']},
        {'name': '方案 B (P=50, a=100)', 'x': ds['t'], 'y': ds['pM_B'], 'color': '#008B9C', 'dash': 'dash', 'err': ds['err_pB']},
    ]
    s_f = [
        {'name': '方案 A 合力', 'x': ds['t'], 'y': ds['F_A'], 'color': '#004EA2', 'err': ds['err_FA']},
        {'name': '方案 B 合力', 'x': ds['t'], 'y': ds['F_B'], 'color': '#008B9C', 'dash': 'dash', 'err': ds['err_FB']},
    ]
    analysis = h.keep_units(
        '关联分析：t = 10 ms 方案 B 中心峰值减半（50 vs 100 kPa），纵向半宽加倍使翼部补偿，积分合力仅低 0.07%；t = 2 ms 前缘落出板外，B 合力偏低 13.19%。\n'
        '来源与限定：压力场与测点为闭式解析计算，合力为 1 mm 复合梯形积分，误差棒为合成示例；单点峰值不能替代整板积分（非实测或求解器结果）。'
    )
    return cond, rows, s_p, s_f, analysis


def build_condition_matrix_slide(prs, page_num, ds, panels):
    """Slide 2 — 多工况矩阵 (condition-matrix): Same-source Pair A."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与半宽加倍下的测点与合力响应'
    hdr = h.resolve_header('heu-reference', chapter_label='结果分析', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)
    z = compose_body('condition-matrix', body)['zones']
    cond, rows, s_p, s_f, analysis = _shared_results_payload(ds)

    cx, cy, cw, ch = z['condition']
    h.add_rule(slide, cx, cy + 3, cx, cy + ch - 3, 2.4, '#004EA2', name='条件锚线')
    h.add_textbox(slide, [cx + 8, cy, cw - 8, ch - 2], cond, font='微软雅黑', pt=10.2, color='#25384B',
                  pad=(2, 0, 2, 0), name='证据/results_cond')
    h.add_rule(slide, cx, cy + ch, cx + cw, cy + ch, 0.7, '#D4DEE8', name='条件底线')

    mx, my, mw, mh = z['matrix']
    open_heading(slide, [mx, my, mw, 22], '01', '双方案多工况二维矩阵与局部放大（左全高 2×2 矩阵）', name='模块/矩阵')
    gw, gh = (mw - 12) / 2.0, (mh - 64 - 10) / 2.0
    for idx, key in enumerate(('t02', 't10', 't18', 'zoom02')):
        r, c = divmod(idx, 2)
        fit_pic(slide, panels[key], [mx + c * (gw + 12), my + 25 + r * (gh + 10), gw, gh], name=f'面板/{key}')
    fit_pic(slide, panels['cbar'], [mx + 24, my + mh - 35, mw - 48, 33], name='面板/色标')

    h.add_xy_chart(slide, z['chartA'], s_p, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 120, 'step': 40, 'grid': True, 'label': 'p_M (kPa)'},
                   title='测点 M(300, 0) 压力时程', compact=True, name='图表/测点压力')
    h.add_xy_chart(slide, z['chartB'], s_f, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 2.4, 'step': 0.8, 'fmt': '0.0', 'grid': True, 'label': '合力 F (kN)'},
                   title='整板法向合力时程 F(t)', compact=True, name='图表/整板合力')
    h.add_table(slide, z['table'], [0.95, 1.12, 1.12, 0.96, 0.96, 1.38], rows, style='three',
                pt=9.0, head_pt=8.6, row_heights=[1.45, 1.0, 1.0, 1.0],
                highlight_cells={(1, 5), (2, 5)}, name='对比表/压力与合力')
    ax, ay, aw, ah = z['analysis']
    h.add_rule(slide, ax, ay, ax + aw, ay, 0.75, '#004EA2', name='分析顶线')
    h.add_textbox(slide, [ax, ay + 3, aw, ah - 3], analysis, font='微软雅黑', pt=9.5, color='#1D2F40',
                  valign='top', pad=(2, 2, 2, 2), line_spacing=1.14, name='证据/results_analysis',
                  highlights=[('关联分析：', '#004EA2', True), ('仅低 0.07%', '#B84C08', True),
                              ('偏低 13.19%', '#B84C08', True), ('来源与限定：', '#98401D', True)])
    h.add_notes(slide, ['建议用时：45 秒。构图：多工况矩阵（左全高 2×2 面板矩阵 + 右纵列双曲线、三线表与分析），与第 3 页共享完全相同科研证据。'],
                ['解析压力场 + 1 mm 复合梯形积分 + 合成误差棒；排版示例，非科研结果。'])
    return slide


def build_temporal_linked_slide(prs, page_num, ds, panels):
    """Slide 3 — 时序联动 (temporal-linked): Same-source Pair B (byte-identical evidence to Slide 2)."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与半宽加倍下的测点与合力响应'
    hdr = h.resolve_header('heu-reference', chapter_label='结果分析', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)
    z = compose_body('temporal-linked', body)['zones']
    cond, rows, s_p, s_f, analysis = _shared_results_payload(ds)

    cx, cy, cw, ch = z['condition']
    h.add_rule(slide, cx, cy + 3, cx, cy + ch - 3, 2.4, '#004EA2', name='条件锚线')
    h.add_textbox(slide, [cx + 8, cy, cw - 8, ch - 2], cond, font='微软雅黑', pt=10.2, color='#25384B',
                  pad=(2, 0, 2, 0), name='证据/results_cond')
    h.add_rule(slide, cx, cy + ch, cx + cw, cy + ch, 0.7, '#D4DEE8', name='条件底线')

    tx, ty, tw, th = z['timeline']
    open_heading(slide, [tx, ty, tw, 22], '01', '上部通栏时间演化序列（t = 2 → 10 → 18 ms 横向推进与前缘局部细节）', name='模块/时间轴')
    pw, ph = (tw - 36) / 4.0, th - 58
    for idx, key in enumerate(('t02', 't10', 't18', 'zoom02')):
        fit_pic(slide, panels[key], [tx + idx * (pw + 12), ty + 24, pw, ph], name=f'面板/{key}')
    fit_pic(slide, panels['cbar'], [tx + 250, ty + th - 32, tw - 500, 30], name='面板/色标')

    h.add_xy_chart(slide, z['curveTop'], s_p, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 120, 'step': 40, 'grid': True, 'label': 'p_M (kPa)'},
                   title='测点 M(300, 0) 压力时程', compact=False, name='图表/测点压力')
    h.add_xy_chart(slide, z['curveBot'], s_f, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 2.4, 'step': 0.8, 'fmt': '0.0', 'grid': True, 'label': '合力 F (kN)'},
                   title='整板法向合力时程 F(t)', compact=False, name='图表/整板合力')
    tbx, tby, tbw, tbh = z['table']
    open_heading(slide, [tbx, tby, tbw, 22], '02', '关键时刻测点压力与整板合力定量对照', pt=11, name='模块/对比表')
    h.add_table(slide, [tbx, tby + 25, tbw, tbh - 25], [0.85, 1.05, 1.05, 1.0, 1.0, 1.18], rows, style='three',
                pt=10.2, head_pt=10.2, highlight_cells={(1, 5), (2, 5)}, name='对比表/压力与合力')
    ax, ay, aw, ah = z['analysis']
    h.add_rule(slide, ax, ay, ax + aw, ay, 0.75, '#004EA2', name='分析顶线')
    h.add_textbox(slide, [ax, ay + 4, aw, ah - 4], analysis, font='微软雅黑', pt=10.3, color='#1D2F40',
                  valign='top', pad=(2, 2, 2, 2), line_spacing=1.18, name='证据/results_analysis',
                  highlights=[('关联分析：', '#004EA2', True), ('仅低 0.07%', '#B84C08', True),
                              ('偏低 13.19%', '#B84C08', True), ('来源与限定：', '#98401D', True)])
    h.add_notes(slide, ['建议用时：45 秒。构图：时序联动（上部 1232 px 通栏四图时间序列 + 下左双时间曲线并排 + 下右定量表与解释），与第 2 页同源对照。'],
                ['解析压力场 + 1 mm 复合梯形积分 + 合成误差棒；排版示例，非科研结果。'])
    return slide


def build_hero_figure_slide(prs, page_num, ds, fig_mech):
    """Slide 4 — 主图统领 (hero-figure): Dominant 68%x75% hero figure + right auxiliary rail + full-width bottom synthesis."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '幅值减半与展宽加倍的空间积分补偿'
    hdr = h.resolve_header('heu-reference', chapter_label='机理分析', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '机理分析', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('hero-figure', body)['zones']

    hx, hy, hw, hh = z['hero']
    open_heading(slide, [hx, hy, hw, 22], '01', '主现象图：t = 10 ms 解析压差场 Δp = p_A − p_B 与中心线补偿剖面', name='模块/主图')
    fit_pic(slide, fig_mech, [hx, hy + 25, hw, hh - 25], name='主图/压差与补偿剖面')

    s_cum = [
        {'name': '方案 A 累积占比', 'x': ds['band_d'], 'y': ds['cum_A'], 'color': '#004EA2'},
        {'name': '方案 B 累积占比', 'x': ds['band_d'], 'y': ds['cum_B'], 'color': '#008B9C', 'dash': 'dash'},
    ]
    h.add_xy_chart(slide, z['auxChart'], s_cum,
                   {'min': 0, 'max': 180, 'step': 60, 'label': '离峰半带宽 d (mm)'},
                   {'min': 0, 'max': 105, 'step': 25, 'grid': True, 'label': '累积载荷占比 (%)'},
                   title='沿中心线积分载荷累积占比（闭式解析）', compact=False, name='辅图/累积占比')

    rx, ry, rw, rh = z['readout']
    open_heading(slide, [rx, ry, rw, 22], '02', '关键定量读数（t = 10 ms，基准 A）', pt=11, name='模块/读数')
    hw2 = (rw - 16) / 2.0
    h.add_textbox(slide, [rx, ry + 28, hw2, 34], '−50.0 kPa', font='Bahnschrift', pt=21, color='#B84C08', bold=True, pad=(0, 0, 0, 0), name='读数/峰差')
    h.add_textbox(slide, [rx, ry + 62, hw2, 34], '中心测点 M 峰值变化\n(100.0 → 50.0 kPa)', font='微软雅黑', pt=9.5, color='#2A3D50', valign='top', pad=(0, 0, 0, 0), name='说明/峰差')
    h.add_rule(slide, rx + hw2 + 8, ry + 30, rx + hw2 + 8, ry + 96, 0.75, '#D2DCE6', name='读数竖线')
    h.add_textbox(slide, [rx + hw2 + 16, ry + 28, hw2, 34], '−0.07%', font='Bahnschrift', pt=21, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name='读数/合力差')
    h.add_textbox(slide, [rx + hw2 + 16, ry + 62, hw2, 34], '整板法向合力相对差\n(1.8211 → 1.8198 kN)', font='微软雅黑', pt=9.5, color='#2A3D50', valign='top', pad=(0, 0, 0, 0), name='说明/合力差')
    h.add_rule(slide, rx, ry + 104, rx + rw, ry + 104, 0.7, '#D2DCE6', name='读数横线')
    h.add_textbox(slide, [rx, ry + 109, rw, rh - 109], h.keep_units('弯曲零压差线：|x − x_c(y)| = a_A √(4 ln 2 / 3) = 48.1 mm；d ≤ 60 mm 内 A 已集中 91.0% 载荷，B 仅占 60.4%。'),
                  font='微软雅黑', pt=9.8, color='#1D2F40', valign='top', pad=(0, 1, 0, 1), line_spacing=1.18, name='说明/零线')

    sx, sy, sw, sh = z['summary']
    h.add_rule(slide, sx, sy, sx + sw, sy, 1.1, '#004EA2', name='底栏收束顶线')
    lw = round(sw * 0.57, 1)
    h.add_textbox(slide, [sx, sy + 8, lw, sh - 10], h.keep_units(
        '03  机理收束：保持乘积 P·a = 5000 kPa·mm 恒定且压力带完全位于板内（t = 10 ms）时，'
        '核心窄带 |x − x_c(y)| < 48.1 mm 的峰值削减与两侧宽翼区 |x − x_c(y)| > 48.1 mm 的展宽正补偿在二维面积分下相互抵消。'),
        font='微软雅黑', pt=10.5, color='#182A3C', valign='top', pad=(0, 2, 6, 2), line_spacing=1.24, name='底栏/机理收束',
        highlights=[('03  机理收束：', '#004EA2', True), ('P·a = 5000 kPa·mm', '#004EA2', True)])
    h.add_rule(slide, sx + lw + 10, sy + 10, sx + lw + 10, sy + sh - 8, 0.75, '#D2DCE6', name='底栏分栏竖线')
    h.add_textbox(slide, [sx + lw + 22, sy + 8, sw - lw - 22, sh - 10], h.keep_units(
        '04  适用边界与来源：上述积分守恒仅在特征带宽远小于板边余量时成立；靠近板边（t ≤ 4 ms 或 t ≥ 20 ms）宽带方案截断损失显著增大。'
        '全页数据均由闭式解析式与 1 mm 复合梯形积分复算（排版示例，非科研结果）。'),
        font='微软雅黑', pt=10.3, color='#26384A', valign='top', pad=(0, 2, 0, 2), line_spacing=1.22, name='底栏/边界限定',
        highlights=[('04  适用边界与来源：', '#B84C08', True)])
    h.add_notes(slide, ['建议用时：45 秒。构图：主图统领（左 68%×75% 大主图识现象 → 右侧窄栏辅助累积曲线与双指标读数 → 底部通栏收束机理与适用边界）。'],
                ['全页数据来自闭式解析函数与复合梯形积分，排版示例，非科研结果。'])
    return slide


def build_paired_comparison_slide(prs, page_num, ds, pair_figs):
    """Slide 5 — 双方案逐项对照 (paired-comparison): Bilateral tier-locked symmetry across central spine + bottom table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰高带窄与峰半带宽方案的逐层对照'
    hdr = h.resolve_header('heu-reference', chapter_label='方案对比', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '方案对比', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    comp = compose_body('paired-comparison', body)
    z, spine_x = comp['zones'], comp['spineX']

    lt, rt, lm, rm, stb = z['leftTop'], z['rightTop'], z['leftMid'], z['rightMid'], z['summaryTable']
    h.add_rule(slide, spine_x, lt[1], spine_x, lm[1] + lm[3], 0.9, '#C4D2E0', name='双方案中轴线')
    open_heading(slide, [lt[0], lt[1], lt[2], 22], 'A1', '方案 A（峰高带窄）：二维空间压力分布（t = 10 ms）', name='A1标题')
    fit_pic(slide, pair_figs['A'], [lt[0], lt[1] + 24, lt[2], lt[3] - 24], name='图/方案A压力场')
    open_heading(slide, [rt[0], rt[1], rt[2], 22], 'B1', '方案 B（峰半带宽）：二维空间压力分布（t = 10 ms）', accent='#008B9C', name='B1标题')
    fit_pic(slide, pair_figs['B'], [rt[0], rt[1] + 24, rt[2], rt[3] - 24], name='图/方案B压力场')

    qmax_a, qmax_b = max(ds['q_A']), max(ds['q_B'])
    rel_q = 100.0 * (qmax_b - qmax_a) / qmax_a
    s02, s10 = ds['summary'][0], ds['summary'][1]
    x_cfg = {'min': 0, 'max': 600, 'step': 150, 'label': '纵向位置 x (mm)'}
    y_cfg = {'min': 0, 'max': 20, 'step': 5, 'grid': True, 'label': '线载荷 q (N/mm)'}
    h.add_xy_chart(slide, lm, [{'name': 'q_A(x) 线载荷密度', 'x': ds['qx'], 'y': ds['q_A'], 'color': '#004EA2', 'msize': 4}],
                   x_cfg, y_cfg, title=f'A2  方案 A 横向积分线载荷 q_A(x)（峰值 {qmax_a:.2f} N/mm）', legend=False, name='图表/线载荷A')
    h.add_xy_chart(slide, rm, [{'name': 'q_B(x) 线载荷密度', 'x': ds['qx'], 'y': ds['q_B'], 'color': '#008B9C', 'dash': 'dash', 'msize': 4}],
                   x_cfg, y_cfg, title=f'B2  方案 B 横向积分线载荷 q_B(x)（峰值 {qmax_b:.2f} N/mm）', legend=False, name='图表/线载荷B')

    open_heading(slide, [stb[0], stb[1], stb[2], 22], '03', '双方案同层级指标差异与边界截断代价汇总（P·a = 5000 kPa·mm 恒定，基准：方案 A）', name='底表标题')
    rows = [
        ['比较维度与单位', '方案 A（峰高带窄）', '方案 B（峰半带宽）', '相对差 (B−A)/A', '对应证据层', '差异成因与工程判断口径'],
        ['中心峰值压力 P (kPa)', '100.00', '50.00', '−50.00%', 'A1 ↔ B1 场图', '局部面板强度校核受控于峰值 P，方案 A 局部应力更严酷'],
        ['横向线载荷峰值 q_max (N/mm)', f'{qmax_a:.2f}', f'{qmax_b:.2f}', f'{rel_q:+.2f}%', 'A2 ↔ B2 曲线', '抛物峰脊后掠使单截面 x 同时跨越峰顶与翼部，B 线载荷降幅小于 50%'],
        ['板中段整板合力 F(10 ms) (kN)', f"{s10['FA']:.4f}", f"{s10['FB']:.4f}", f"{s10['relF']:+.2f}%", 'A2/B2 曲线面积', '压力带主体位于板内时纵向积分守恒，整体支反力几乎一致'],
        ['近前缘整板合力 F(2 ms) (kN)', f"{s02['FA']:.4f}", f"{s02['FB']:.4f}", f"{s02['relF']:+.2f}%", '板边截断效应', '宽带方案进出左缘 x = 0 时落出板外比例更高，瞬态合力偏低'],
    ]
    h.add_table(slide, [stb[0], stb[1] + 25, stb[2], stb[3] - 25], [1.45, 0.95, 0.95, 0.88, 0.88, 2.35], rows,
                style='three', font='微软雅黑', pt=9.8, head_pt=10.0,
                align_cols=['left', 'center', 'center', 'center', 'center', 'left'],
                highlight_cells={(1, 3), (3, 3), (4, 3)}, name='表/双方案逐项对照')
    h.add_notes(slide, ['建议用时：45 秒。构图：双方案逐项对照（左右对称分轨：第一层二维分布同标尺对照、第二层线载荷曲线同轴对照，底部通栏汇总差异与边界代价）。'],
                ['解析场与横向梯形积分计算，排版示例，非科研结果。'])
    return slide
