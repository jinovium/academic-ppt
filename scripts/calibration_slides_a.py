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
    cond = h.keep_units('平板 600 × 360 mm　｜　c = 30 mm/ms　｜　A（蓝实线）100 kPa，a = 50 mm　｜　B（青虚线）50 kPa，a = 100 mm　｜　合成误差棒')
    rows = [['t (ms)', 'A (kPa)', 'B (kPa)', 'A (kN)', 'B (kN)', '合力相对差']]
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
        '测点与合力　10 ms 时，B 的测点峰值比 A 低一半。压力带展宽补偿了部分峰值损失，整板合力仅低 0.07%。\n'
        '板边截断　2 ms 时，B 的宽带更多落在板外，合力比 A 低 13.19%。在 18 ms，差距仍有 10.87%。\n'
        '计算口径　测点压力取解析值，合力用 1 mm 网格梯形求积。合成误差棒只示范画法，不代表实测波动。')
    return cond, rows, s_p, s_f, analysis


def build_condition_matrix_slide(prs, page_num, ds, panels):
    """Slide 2 — 多工况矩阵 (condition-matrix): Same-source Pair A."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与展宽后的载荷响应'
    hdr = h.resolve_header('heu-reference', chapter_label='结果分析', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)
    z = compose_body('condition-matrix',body,options=dict(conditionHeight=30,matrixShare=.535,sideWeights=[26,26,20,28]))['zones']
    cond, rows, s_p, s_f, analysis = _shared_results_payload(ds)

    cx, cy, cw, ch = z['condition']
    h.add_rule(slide, cx, cy + 3, cx, cy + ch - 3, 2.4, '#004EA2', name='条件锚线')
    h.add_textbox(slide, [cx + 8, cy, cw - 8, ch - 2], cond, font='微软雅黑', pt=12.5, color='#25384B',
                  pad=(2,0,2,0), name='证据/results_cond', highlights=[('A（蓝实线）',h.BLUE,True),('B（青虚线）','#006F7D',True)])
    h.add_rule(slide, cx, cy + ch, cx + cw, cy + ch, 0.7, '#D4DEE8', name='条件底线')

    mx, my, mw, mh = z['matrix']
    open_heading(slide, [mx, my, mw, 22], '01', '双方案压力分布与前缘放大   x、y 坐标单位为 mm', pt=13, name='模块/矩阵')
    gw, gh = (mw - 12) / 2.0, (mh - 87 - 6) / 2.0
    for idx, key in enumerate(('t02', 't10', 't18', 'zoom02')):
        r, c = divmod(idx, 2)
        fit_pic(slide, panels[key], [mx + c * (gw + 12), my + 25 + r * (gh + 6), gw, gh], name=f'面板/{key}')
    fit_pic(slide, panels['cbar'], [mx, my + mh - 56, mw, 55], name='面板/色标')

    h.add_xy_chart(slide, z['chartA'], s_p, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 120, 'step': 40, 'grid': True, 'label': 'p_M (kPa)'},
                   title='测点 M(300, 0) 压力时程', legend=False, axis_pt=10.5, plot=(.151,.27,.785,.39), name='图表/测点压力')
    h.add_xy_chart(slide, z['chartB'], s_f, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 2.4, 'step': 0.8, 'fmt': '0.0', 'grid': True, 'label': '合力 F (kN)'},
                   title='整板法向合力时程 F(t)', legend=False, axis_pt=10.5, plot=(.151,.27,.785,.39), name='图表/整板合力')
    h.add_table(slide, z['table'], [0.95, 1.12, 1.12, 0.96, 0.96, 1.38], rows, style='three',
                pt=11.8, head_pt=11.5, row_heights=[1.1, 1, 1, 1],
                highlight_cells={(1, 5), (2, 5)}, name='对比表/压力与合力')
    ax, ay, aw, ah = z['analysis']
    h.text(slide,[ax,ay,aw,ah],analysis,13,name='证据/results_analysis',
           highlights=[(label,h.BLUE,True) for label in ('测点与合力','板边截断','计算口径')])
    h.add_notes(slide, ['建议用时：45 秒。构图：多工况矩阵（左全高 2×2 面板矩阵 + 右纵列双曲线、三线表与分析），与第 3 页共享完全相同科研证据。'],
                ['解析压力场 + 1 mm 复合梯形积分 + 合成误差棒；排版示例，非科研结果。'])
    return slide


def build_temporal_linked_slide(prs, page_num, ds, panels):
    """Slide 3 — 时序联动 (temporal-linked): Same-source Pair B (byte-identical evidence to Slide 2)."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与展宽后的载荷响应'
    hdr = h.resolve_header('heu-reference', chapter_label='结果分析', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)
    z = compose_body('temporal-linked',body,options=dict(conditionHeight=30,timelineShare=.47,curvesShare=.53,quantWeights=[48,52]))['zones']
    cond, rows, s_p, s_f, analysis = _shared_results_payload(ds)

    cx, cy, cw, ch = z['condition']
    h.add_rule(slide, cx, cy + 3, cx, cy + ch - 3, 2.4, '#004EA2', name='条件锚线')
    h.add_textbox(slide, [cx + 8, cy, cw - 8, ch - 2], cond, font='微软雅黑', pt=12.5, color='#25384B',
                  pad=(2,0,2,0), name='证据/results_cond', highlights=[('A（蓝实线）',h.BLUE,True),('B（青虚线）','#006F7D',True)])
    h.add_rule(slide, cx, cy + ch, cx + cw, cy + ch, 0.7, '#D4DEE8', name='条件底线')

    tx, ty, tw, th = z['timeline']
    open_heading(slide, [tx, ty, tw, 22], '01', '压力峰线通过板面的三个时刻与前缘局部放大   x、y 坐标单位为 mm', pt=13, name='模块/时间轴')
    pw, ph = (tw - 36) / 4.0, th - 78
    for idx, key in enumerate(('t02', 't10', 't18', 'zoom02')):
        fit_pic(slide, panels[key], [tx + idx * (pw + 12), ty + 24, pw, ph], name=f'面板/{key}')
    fit_pic(slide, panels['cbar'], [tx + 250, ty + th - 54, tw - 500, 53], name='面板/色标')

    h.add_xy_chart(slide, z['curveTop'], s_p, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 120, 'step': 40, 'grid': True, 'label': 'p_M (kPa)'},
                   title='测点 M(300, 0) 压力时程', legend=False, axis_pt=10.5, name='图表/测点压力')
    h.add_xy_chart(slide, z['curveBot'], s_f, {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 2.4, 'step': 0.8, 'fmt': '0.0', 'grid': True, 'label': '合力 F (kN)'},
                   title='整板法向合力时程 F(t)', legend=False, axis_pt=10.5, name='图表/整板合力')
    tbx, tby, tbw, tbh = z['table']
    open_heading(slide, [tbx, tby, tbw, 22], '02', '关键时刻的测点压力与整板合力', pt=13, rule=False, name='模块/对比表')
    h.add_table(slide, [tbx, tby + 25, tbw, tbh - 25], [0.85, 1.05, 1.05, 1.0, 1.0, 1.18], rows, style='three',
                pt=12.2, head_pt=11.8, highlight_cells={(1, 5), (2, 5)}, name='对比表/压力与合力')
    ax, ay, aw, ah = z['analysis']
    h.text(slide,[ax,ay,aw,ah],analysis,13,name='证据/results_analysis',
           highlights=[(label,h.BLUE,True) for label in ('测点与合力','板边截断','计算口径')])
    h.add_notes(slide, ['建议用时：45 秒。构图：时序联动（上部 1232 px 通栏四图时间序列 + 下左双时间曲线并排 + 下右定量表与解释），与第 2 页同源对照。'],
                ['解析压力场 + 1 mm 复合梯形积分 + 合成误差棒；排版示例，非科研结果。'])
    return slide


def build_hero_figure_slide(prs, page_num, ds, fig_mech):
    """Give the field its own axes. Draw both quantitative comparisons as editable XY charts."""
    from calibration_assets import pressure_field
    from page_planner import paragraphs, ensure_fit
    import numpy as np

    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与压力带展宽'
    hdr = h.resolve_header('heu-reference', chapter_label='机理分析', page_title=title)
    x, y, w, height = h.draw_header(slide, hdr, '机理分析', title, notice=NOTICE, page_num=page_num)
    cond = 't = 10 ms　｜　A（蓝实线）100 kPa，半宽 50 mm　｜　B（青虚线）50 kPa，半宽 100 mm　｜　P·a = 5000 kPa·mm'
    h.text(slide, [x,y,w,29], cond, 13.5, highlights=[('A（蓝实线）',h.BLUE,True),('B（青虚线）','#006F7D',True)])
    r2, r10 = ds['summary'][:2]
    panel = [
        ('压差分区', '两条黑虚线之间，A 的压力更高，两翼则是 B 更高。若沿 x 从负无穷积分至正无穷，P·a 相同使两方案的压力积分相等。'),
        ('有限板长', f"对全板作 1 mm 梯形求积，A、B 的合力分别为 {r10['FA']:.4f} 和 {r10['FB']:.4f} kN，B 仅低 {abs(r10['relF']):.2f}%。在 2 ms，宽带更多地落在板外，差距扩大到 {abs(r2['relF']):.2f}%。"),
    ]
    top = [('峰值变化', '在测点 M，B 比 A 低 50 kPa。令两条高斯剖面相等，得到交点距峰线 50√(4 ln 2 / 3) ≈ 48.1 mm。')]
    i = ds['band_d'].index(60)
    low = [('积分范围', f"当 d = 60 mm 时，带内积分占全长积分的比例为 A  {ds['cum_A'][i]:.2f}%、B {ds['cum_B'][i]:.2f}%。B 的压力分布更分散。")]
    # Match the field aspect to the space left by its two measured paragraphs.
    body = [x,y+34,w,height-34]
    with Image.open(fig_mech) as im:
        aspect = im.width / im.height
    def fit(width):
        rem = body[3]-40-paragraphs(panel,width,13)[1]
        return min(width,rem*aspect)
    width = max(range(584,696,4),key=fit)
    right = w-width-24
    notes = [paragraphs(p,right,13)[1] for p in (top,low)]
    chart_h = (body[3]-12-sum(notes))/2-35
    ensure_fit(166,chart_h,'中心线坐标和图例')
    z = compose_body('hero-figure',body,options={
        'bottom':False, 'colGap':24, 'heroShare':width/(w-24),
        'railWeights':[chart_h+35+ht for ht in notes]})['zones']
    x,y,w,height = h.heading(slide,z['hero'],1,'板面压差 Δp（方案 A 减方案 B）')
    note_h = paragraphs(panel,w,13)[1]
    fig_h = height-note_h-6
    fit_pic(slide, fig_mech, [x,y,w,fig_h], name='主图/板面压差场')
    h.explain(slide,[x,y+fig_h+6,w,note_h],panel)
    h.add_rule(slide,x+w+12,y-29,x+w+12,y+height-4,.7,'#CCD8E6',name='图组分隔')
    u = np.linspace(-180.,180.,361)
    profile, cumulative = [], []
    for case, col in [('A',h.BLUE),('B','#008B9C')]:
        style = dict(color=col, dash='dash' if case=='B' else None)
        profile.append(dict(name='方案 '+case, x=u.tolist(), marker=False,
                            y=pressure_field(300+u,0,10,case).tolist(), **style))
        cumulative.append(dict(name=f'方案 {case} 累积占比', x=ds['band_d'], y=ds['cum_'+case], **style))
    for idx,(key,heading,series,axis,unit,parts) in enumerate([
            ('auxChart','中心线压力剖面   y = 0',profile,(-180,180,'相对峰线位置  x − 300 (mm)'),'压力 p (kPa)',top),
            ('readout','中心线压力积分的累积占比',cumulative,(0,180,'以峰线为中心的半带宽 d (mm)'),'累积占比 (%)',low)]):
        x,y,w,height = h.heading(slide,z[key],idx+2,heading)
        h.add_xy_chart(slide,[x,y,w,height-notes[idx]-1],series,
                       dict(min=axis[0],max=axis[1],step=60,label=axis[2]),
                       dict(min=0,max=105,step=25,grid=True,label=unit),
                       axis_pt=11.5, legend=False, name='剖面/中心线压力' if idx==0 else '辅图/累积占比')
        h.explain(slide,[x,y+height-notes[idx],w,notes[idx]],parts)
    h.add_notes(slide, ['建议用时：45 秒。指向压差零线，沿 y = 0 读取峰差，再比较带内占比和整板合力。压差取 A 减 B，合力相对差取 (B−A)/A。'],
                ['解析场见 calibration_assets.pressure_field。中心线以 x = 300 mm 为原点，分子在 ±d 内用 401 点梯形求积，分母在 ±300 mm 内用 2401 点求积。整板合力另在 600 × 360 mm 域内求积。排版示例，非科研结果。'])
    return slide


def build_paired_comparison_slide(prs, page_num, ds, pair_figs):
    """Slide 5 — 双方案逐项对照 (paired-comparison): Bilateral tier-locked symmetry across central spine + bottom table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '压力分布与横向积分线载荷'
    hdr = h.resolve_header('heu-reference', chapter_label='方案对比', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '方案对比', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    comp = compose_body('paired-comparison', body, options=dict(upperShare=.655,tierWeights=[54,46],rowGap=7))
    z, spine_x = comp['zones'], comp['spineX']

    lt, rt, lm, rm, stb = z['leftTop'], z['rightTop'], z['leftMid'], z['rightMid'], z['summaryTable']
    h.add_rule(slide, spine_x, lt[1], spine_x, lm[1] + lm[3], 0.9, '#C4D2E0', name='双方案中轴线')
    open_heading(slide, [lt[0], lt[1], lt[2], 22], 'A1', '方案 A　峰值 100 kPa，半宽 50 mm', pt=13, name='A1标题')
    fit_pic(slide, pair_figs['A'], [lt[0], lt[1] + 24, lt[2], lt[3] - 24], name='图/方案A压力场')
    open_heading(slide, [rt[0], rt[1], rt[2], 22], 'B1', '方案 B　峰值 50 kPa，半宽 100 mm', pt=13, accent='#008B9C', name='B1标题')
    fit_pic(slide, pair_figs['B'], [rt[0], rt[1] + 24, rt[2], rt[3] - 24], name='图/方案B压力场')

    qmax_a, qmax_b = max(ds['q_A']), max(ds['q_B'])
    rel_q = 100.0 * (qmax_b - qmax_a) / qmax_a
    s02, s10 = ds['summary'][0], ds['summary'][1]
    x_cfg = {'min': 0, 'max': 600, 'step': 150, 'label': '纵向位置 x (mm)'}
    y_cfg = {'min': 0, 'max': 20, 'step': 5, 'grid': True, 'label': 'q (N/mm)'}
    h.add_xy_chart(slide, lm, [{'name': 'q_A(x) 线载荷密度', 'x': ds['qx'], 'y': ds['q_A'], 'color': '#004EA2', 'msize': 4}],
                   x_cfg, y_cfg, title=f'A2  方案 A 横向积分线载荷（采样峰值 {qmax_a:.2f} N/mm）', legend=False, axis_pt=11, plot=(.13,.24,.82,.47), name='图表/线载荷A')
    h.add_xy_chart(slide, rm, [{'name': 'q_B(x) 线载荷密度', 'x': ds['qx'], 'y': ds['q_B'], 'color': '#008B9C', 'dash': 'dash', 'msize': 4}],
                   x_cfg, y_cfg, title=f'B2  方案 B 横向积分线载荷（采样峰值 {qmax_b:.2f} N/mm）', legend=False, axis_pt=11, plot=(.13,.24,.82,.47), name='图表/线载荷B')

    open_heading(slide, [stb[0], stb[1], stb[2], 22], '03', '局部读数与全板积分   P·a = 5000 kPa·mm，相对差以 A 为基准', pt=13, rule=False, name='底表标题')
    rows = [
        ['比较维度与单位', '方案 A', '方案 B', '相对差 (B−A)/A', '对应证据层', '对照与解释'],
        ['中心峰值压力 P (kPa)', '100.00', '50.00', '−50.00%', 'A1 ↔ B1 场图', '测点峰压降低一半，未计算结构应力。'],
        ['线载荷采样峰值 (N/mm)', f'{qmax_a:.2f}', f'{qmax_b:.2f}', f'{rel_q:+.2f}%', 'A2 ↔ B2 曲线', '同一截面跨过峰顶与两翼，横向积分后降幅小于 50%。'],
        ['10 ms 整板合力 (kN)', f"{s10['FA']:.4f}", f"{s10['FB']:.4f}", f"{s10['relF']:+.2f}%", '全板积分', '大部分压力带留在板内，展宽抵消了大部分峰值损失。'],
        ['2 ms 整板合力 (kN)', f"{s02['FA']:.4f}", f"{s02['FB']:.4f}", f"{s02['relF']:+.2f}%", '板边截断效应', 'B 在左缘以外的压力占比更大，板内合力相应减小。'],
    ]
    h.add_table(slide, [stb[0], stb[1] + 25, stb[2], stb[3] - 25], [225,94,94,144,136,539], rows,
                style='three', font='微软雅黑', pt=12.5, head_pt=12.5,
                align_cols=['left', 'center', 'center', 'center', 'center', 'left'],
                highlight_cells={(1, 3), (3, 3), (4, 3)}, name='表/双方案逐项对照')
    h.add_notes(slide, ['建议用时：45 秒。构图：双方案逐项对照（左右对称分轨：第一层二维分布同标尺对照、第二层线载荷曲线同轴对照，底部通栏汇总差异与边界代价）。'],
                ['解析场与横向梯形积分计算，排版示例，非科研结果。'])
    return slide
