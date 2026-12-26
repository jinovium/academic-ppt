"""Pure-white (#FFFFFF) body composition builders — Part B (Slides 6–10).
Covers derivation-ladder, center-callout, literature-matrix, validation-stack, and roadmap-swimlane.
"""
from pathlib import Path
import calibration_ppt_helpers as h
from calibration_slides_a import NOTICE, add_blank_slide, fit_pic, open_heading
from compositions_py import compose_body

OMML_XC = (
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub>'
    '<m:r><m:t>(y, t) = c t − </m:t></m:r>'
    '<m:f><m:num><m:sSup><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:num>'
    '<m:den><m:r><m:t>ℓ</m:t></m:r></m:den></m:f>'
)
OMML_P = (
    '<m:r><m:t>p(x, y, t) = P exp</m:t></m:r>'
    '<m:d><m:dPr><m:begChr m:val="["/><m:endChr m:val="]"/></m:dPr><m:e><m:r><m:t>−</m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>x − </m:t></m:r>'
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub></m:num>'
    '<m:den><m:r><m:t>a</m:t></m:r></m:den></m:f></m:e></m:d></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup>'
    '<m:r><m:t> − </m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>y</m:t></m:r></m:num><m:den><m:r><m:t>b</m:t></m:r></m:den></m:f></m:e></m:d></m:e>'
    '<m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:e></m:d>'
)
OMML_F = (
    '<m:r><m:t>F(t) = </m:t></m:r>'
    '<m:sSup><m:e><m:r><m:t>10</m:t></m:r></m:e><m:sup><m:r><m:t>−6</m:t></m:r></m:sup></m:sSup>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>−180</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>180</m:t></m:r></m:sup><m:e>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>0</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>600</m:t></m:r></m:sup><m:e><m:r><m:t>p(x, y, t) dx dy</m:t></m:r></m:e></m:nary></m:e></m:nary>'
)


def build_derivation_ladder_slide(prs, page_num, fig_geom):
    """Slide 6 — 公式推导阶梯 (derivation-ladder): 3 stepped horizontal OMML rungs + paired physical meaning/table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '移动压力场控制方程与合力推导阶梯'
    hdr = h.resolve_header('heu-reference', chapter_label='研究方法', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '研究方法', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('derivation-ladder', body)['zones']

    rungs = [
        (z['rung1'], 'STEP 01', '峰脊轨迹', OMML_XC, 'x_c(y,t) = ct - y^2/l', '↓ 代入瞬时峰线位置 x_c(y, t)'),
        (z['rung2'], 'STEP 02', '压力分布', OMML_P, 'p(x,y,t) = P exp[-((x-x_c)/a)^2-(y/b)^2]', '↓ 二维面积分与量纲换算'),
        (z['rung3'], 'STEP 03', '整板合力', OMML_F, 'F(t) = 10^-6 int int p(x,y,t) dx dy', ''),
    ]
    for idx, (rg, st_code, st_name, omml, fb, link_txt) in enumerate(rungs, 1):
        rx, ry, rw, rh = rg['row']
        sx, sy, sw, sh = rg['step']
        ex, ey, ew, eh = rg['eq']
        h.add_rule(slide, rx, ry, rx + rw, ry, 1.0 if idx == 1 else 0.75, '#004EA2' if idx == 1 else '#CBD7E3', name=f'阶梯线/{idx}')
        h.add_textbox(slide, [sx, sy + 8, sw, 22], st_code, font='Bahnschrift', pt=11.5, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name=f'阶号/{idx}')
        h.add_textbox(slide, [sx, sy + 30, sw, 26], st_name, font='微软雅黑', pt=12, color='#122436', bold=True, pad=(0, 0, 0, 0), name=f'阶名/{idx}')
        h.add_rule(slide, ex - 6, ey + 10, ex - 6, ey + eh - 10, 0.75, '#D2DCE6', name=f'阶左竖线/{idx}')
        h.add_omml_box(slide, [ex, ey + 8, ew, eh - 36], omml, fallback_text=fb, pt=16.0, color='#12202E', name=f'原生公式/{idx}')
        if link_txt:
            h.add_textbox(slide, [ex + 6, ey + eh - 26, ew - 12, 22], link_txt, font='微软雅黑', pt=9.5, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name=f'推导衔接/{idx}')
        else:
            h.add_textbox(slide, [ex + 6, ey + eh - 26, ew - 12, 22], h.keep_units('量纲核验：1 kPa · 1 mm² = 10⁻⁶ kN，输出整板法向合力 F(t)'),
                          font='微软雅黑', pt=9.5, color='#465A6E', pad=(0, 0, 0, 0), name='量纲核验')

    # Paired right-side physical meaning / diagram / parameter table for each rung
    n1 = z['rung1']['note']
    fit_pic(slide, fig_geom, [n1[0], n1[1] + 6, 236, n1[3] - 10], name='图/推导几何缩略')
    h.add_textbox(slide, [n1[0] + 246, n1[1] + 10, n1[2] - 246, n1[3] - 16], h.keep_units(
        '物理含义与几何定位：\n• c = 30 mm/ms 为纵向恒定移速；t = 0 ms 顶点在左边界 x = 0，t = 10 ms 抵达中心测点 M(300, 0) mm。\n'
        '• ℓ = 200 mm 控制抛物线后掠曲率，板边 y = ±180 mm 处峰线滞后顶点 162 mm。'),
        font='微软雅黑', pt=9.8, color='#1E3042', valign='middle', pad=(0, 0, 0, 0), line_spacing=1.2, name='证据/eq_note_1')

    n2 = z['rung2']['note']
    p_rows = [
        ['符号与单位', '方案 A', '方案 B', '控制作用与守恒约束'],
        ['峰值 P (kPa)', '100', '50', '峰脊中心最大幅值（B 减半）'],
        ['纵向半宽 a (mm)', '50', '100', '沿 x 衰减至 P/e 尺度（B 加倍）'],
        ['横向半宽 b (mm)', '120', '120', '沿 y 对称衰减；两方案保持 P·a = 5000 kPa·mm'],
    ]
    h.add_table(slide, [n2[0], n2[1] + 10, n2[2], n2[3] - 18], [1.25, 0.65, 0.65, 2.35], p_rows,
                style='three', font='微软雅黑', pt=9.6, head_pt=9.8,
                align_cols=['left', 'center', 'center', 'left'], highlight_cells={(1, 2), (2, 2)}, name='参数表/双算例')

    n3 = z['rung3']['note']
    h.add_textbox(slide, [n3[0], n3[1] + 10, n3[2], n3[3] - 16], h.keep_units(
        '离散积分口径与边界效应：\n'
        '• 积分域固定为 Ω = [0, 600] × [−180, 180] mm，采用 Δx = Δy = 1 mm（601 × 361 节点）二维复合梯形求积作为参考基准。\n'
        '• 当 |c·t − 300| 较大时，高斯翼部落出 [0, 600] mm 板域外，形成可定量追踪的有限板长边界截断损耗。'),
        font='微软雅黑', pt=10.0, color='#1E3042', valign='middle', pad=(0, 0, 0, 0), line_spacing=1.24, name='证据/eq_note_3')

    ax, ay, aw, ah = z['assumptions']
    h.add_rule(slide, ax, ay, ax + aw, ay, 1.0, '#B84C08', name='假设顶线')
    h.add_textbox(slide, [ax, ay + 6, aw, ah - 8], h.keep_units(
        '成立前提与比较基准：假设平板刚性固定，忽略流固弹性耦合与负压空化；全稿以方案 A（P = 100 kPa, a = 50 mm）为分母基准，'
        '检验单点测压峰值 p_M(t) 与面积分合力 F(t) 对“幅值—展宽”变化的敏感性差异（排版示例，非科研结果）。'),
        font='微软雅黑', pt=10.2, color='#233547', valign='middle', pad=(0, 0, 0, 0), line_spacing=1.2, name='证据/method_assump',
        highlights=[('成立前提与比较基准：', '#B84C08', True)])
    h.add_notes(slide, ['建议用时：45 秒。构图：公式推导阶梯（三层通宽推导阶梯自上而下递进，每阶左序号、中原生 OMML 方程、右配几何图或参数表，底部列假设）。'],
                ['解析模型定义自 calibration_assets.py，公式为原生 OMML，排版示例，非科研结果。'])
    return slide



def build_center_callout_slide(prs, page_num, fig_center):
    """Slide 7 — 中心示意展开 (center-callout): Centered plate diagram + 4 leader-linked modules + bottom datum."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '平板计算域组成与四处关键区域定位'
    hdr = h.resolve_header('heu-reference', chapter_label='模型与测点', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '模型与测点', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('center-callout', body)['zones']

    cx, cy, cw, ch = z['center']
    pic = fit_pic(slide, fig_center, z['center'], name='中心图/平板系统与锚点')
    # Compute exact pixel coordinates of plot axes inside fitted central image for true leader targeting
    ix, iy, iw, ih = pic.left / h.EMU_PER_PX, pic.top / h.EMU_PER_PX, pic.width / h.EMU_PER_PX, pic.height / h.EMU_PER_PX
    ax_l, ax_r = ix + 0.14 * iw, ix + 0.96 * iw
    ax_t, ax_b = iy + 0.10 * ih, iy + 0.75 * ih
    to_xy = lambda dx, dy: (ax_l + (dx / 600.0) * (ax_r - ax_l), ax_t + ((180.0 - dy) / 360.0) * (ax_b - ax_t))

    modules = [
        (z['leftTop'], '①', '#004EA2', '前缘局部放大与截断区',
         '空间范围：x ∈ [0, 180] mm，|y| ≤ 55 mm（白色虚框）。\n作用：t = 2 ms 时峰脊刚进入左边界，宽带方案 B 约 21% 能量尚在 x < 0 域外，决定早期合力偏差（−13.19%）。',
         'L', to_xy(62, 38)),
        (z['leftBot'], '②', '#004EA2', '抛物线移动压力峰脊',
         '轨迹方程：x_c(y, t) = 30 t − y²/200（白虚线）。\n作用：模拟弧形砰击锋面推进；沿中心线 y = 0 率先到达，两侧翼部随 y² 呈对称后掠滞后。',
         'L', to_xy(102, -135)),
        (z['rightTop'], '③', '#B84C08', '板心基准测点 M(300, 0)',
         '几何位置：x = 300 mm, y = 0 mm（黑色圆点）。\n作用：t = 10 ms 峰脊顶点精确扫过该点，记录单点压力峰值 p_M(t)，用于对比局部测压与整板积分响应。',
         'R', to_xy(342, 28)),
        (z['rightBot'], '④', '#008B9C', '横向对称衰减边界',
         '边界位置：y = ±180 mm（板宽 W = 360 mm 侧缘）。\n作用：横向半宽 b = 120 mm 使侧缘残余幅值降至 10.5%，两方案横向截断比例严格一致。',
         'R', to_xy(492, -148)),
    ]
    for box, badge, col, head, desc, side, (tx, ty) in modules:
        mx, my, mw, mh = box
        open_heading(slide, [mx, my + 6, mw, 24], badge, head, accent=col, pt=11.5, name=f'模块/{badge}')
        h.add_textbox(slide, [mx, my + 34, mw, mh - 40], h.keep_units(desc), font='微软雅黑', pt=10.0,
                      color='#1E3042', valign='top', pad=(0, 2, 0, 2), line_spacing=1.22, name=f'说明/{badge}')
        sy = my + 30
        if side == 'L':
            elbow_x = mx + mw + 8
            h.add_rule(slide, mx + mw, sy, elbow_x, sy, 1.0, col, name=f'引线横1/{badge}')
            h.add_rule(slide, elbow_x, min(sy, ty), elbow_x, max(sy, ty), 1.0, col, name=f'引线竖/{badge}')
            h.add_rule(slide, elbow_x, ty, tx, ty, 1.0, col, name=f'引线横2/{badge}')
        else:
            elbow_x = mx - 8
            h.add_rule(slide, elbow_x, sy, mx, sy, 1.0, col, name=f'引线横1/{badge}')
            h.add_rule(slide, elbow_x, min(sy, ty), elbow_x, max(sy, ty), 1.0, col, name=f'引线竖/{badge}')
            h.add_rule(slide, tx, ty, elbow_x, ty, 1.0, col, name=f'引线横2/{badge}')

    dx, dy, dw, dh = z['datum']
    h.add_rule(slide, dx, dy, dx + dw, dy, 1.0, '#004EA2', name='口径栏顶线')
    items = [
        ('坐标与原点', '左缘中点 O(0, 0)，+x 顺移速方向，+y 横向对称展开'),
        ('有效积分域 Ω', '[0, 600] × [−180, 180] mm，面积 2.16 × 10⁵ mm²'),
        ('时间与步长口径', 't ∈ [0, 24] ms（Δt = 2 ms），空间基准 Δx = Δy = 1 mm'),
        ('对照守恒不变量', 'A/B 保持 P·a = 5000 kPa·mm，b = 120 mm, ℓ = 200 mm'),
    ]
    iw4 = (dw - 48) / 4.0
    for i, (k_lbl, v_lbl) in enumerate(items):
        ix4 = dx + i * (iw4 + 16)
        if i > 0:
            h.add_rule(slide, ix4 - 8, dy + 10, ix4 - 8, dy + dh - 8, 0.7, '#D2DCE6', name=f'口径竖线/{i}')
        h.add_textbox(slide, [ix4, dy + 7, iw4, 20], k_lbl, font='微软雅黑', pt=10.2, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name=f'口径名/{i}')
        h.add_textbox(slide, [ix4, dy + 28, iw4, dh - 32], h.keep_units(v_lbl), font='微软雅黑', pt=9.6, color='#223446', valign='top', pad=(0, 0, 0, 0), line_spacing=1.18, name=f'口径值/{i}')
    h.add_notes(slide, ['建议用时：45 秒。构图：中心示意展开（居中平板计算域与锚点主图 + 左右四组无框编号模块经引线精准指向对应部位 + 底栏全域定量口径）。'],
                ['几何与参数定义自 calibration_assets.py，排版示例，非科研结果。'])
    return slide


def build_literature_matrix_slide(prs, page_num):
    """Slide 8 — 文献证据矩阵 (literature-matrix): Top framing thesis + dominant full-width matrix + bottom dual-column gap/entry."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '冲击载荷四类建模路线的维度比较'
    hdr = h.resolve_header('heu-reference', chapter_label='研究综述', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '研究综述', title, title_kind='rubric', notice=NOTICE + '（文献分类为结构示意）', page_num=page_num)
    comp = compose_body('literature-matrix', body)
    z, spine_x = comp['zones'], comp['spineX']

    qx, qy, qw, qh = z['question']
    h.add_rule(slide, qx, qy + 4, qx, qy + qh - 4, 2.8, '#004EA2', name='核心问题锚线')
    h.add_textbox(slide, [qx + 10, qy, qw - 10, qh], h.keep_units(
        '核心审视问题：既有砰击与移动冲击建模路线如何在“局部尖峰保真”与“整板积分载荷效率”之间取舍？\n'
        '比较口径：统一从控制理论框架、典型适用对象、局部峰值保真度、积分载荷与算力代价、以及尚待检验的缺口五个维度展开（结构示意，真实课题须替换为实引文献）。'),
        font='微软雅黑', pt=10.2, color='#1A2C3E', valign='middle', pad=(2, 0, 2, 0), line_spacing=1.2, name='顶部问题阐述',
        highlights=[('核心审视问题：', '#004EA2', True), ('比较口径：', '#122436', True)])

    mx, my, mw, mh = z['matrix']
    open_heading(slide, [mx, my, mw, 22], '01', '代表性冲击载荷建模路线五维证据比较矩阵（通栏主表，纯白底细线分层）', name='模块/文献主表')
    lit_rows = [
        ['建模路线类别（示意）', '控制框架与离散特征', '典型适用对象与工况', '局部峰值特征', '整板合力与计算代价', '尚存局限与待检验缺口'],
        ['势流 / Wagner 渐近解析', '速度势匹配 + 射流根部渐近展开', '二维楔体或平板小斜升角初期砰击', '闭式连续、无数值耗散', '解析或低维积分，毫秒级复算', '难处理自由面破碎、气垫掺气与复杂三维附体'],
        ['欧拉网格 VOF / Level-Set', '有限体积守恒离散 + 界面几何重构', '中等航速船体剖面入水与波浪砰击', '依赖近壁加密，易受界面涂抹影响', '守恒性好，三维局部加密算力高', '剧烈飞溅区网格畸变与时间步受 CFL 严苛限制'],
        ['弱可压 SPH / δ-SPH', '拉格朗日粒子核近似 + 人工密度耗散', '大变形自由面翻卷、喷溅与流固冲击', '粗粒子间距下易出现峰值削平与高频噪声', '天然追踪飞溅，千万粒子级耗时大', '近壁核截断修正与整板冲量收敛阶缺乏联合标定'],
        ['分区耦合 / 闭式基准定标', '解析场精确积分定标 + 局部高阶数值求解', '多尺度冲击峰值与整板合力协同校核', '提供无离散误差的峰值与半宽对照基准', '快速隔离空间截断与求积步长误差', '真实黏性空化与弹性板响应仍需水池试验独立验证'],
    ]
    h.add_table(slide, [mx, my + 26, mw, mh - 26], [1.28, 1.45, 1.35, 1.18, 1.28, 1.68], lit_rows,
                style='grid', font='微软雅黑', pt=10.2, head_pt=10.5,
                align_cols=['left', 'left', 'left', 'left', 'left', 'left'],
                highlight_cells={(4, 0), (4, 3), (4, 5)}, row_heights=[0.92, 1.0, 1.0, 1.0, 1.05], name='表/文献证据矩阵')

    gx, gy, gw, gh = z['gap']
    ex, ey, ew, eh = z['entry']
    h.add_rule(slide, spine_x, gy + 4, spine_x, gy + gh - 4, 0.8, '#CBD7E3', name='底部双栏中线')
    open_heading(slide, [gx, gy, gw, 22], '02', '横向归纳的共性研究缺口', accent='#B84C08', name='模块/共性缺口')
    h.add_textbox(slide, [gx, gy + 25, gw, gh - 25], h.keep_units(
        '现有报告常单独汇报单测点峰值误差，忽视“峰值降低但作用带展宽”引发的面积分补偿，以及进出有限板边时的空间截断损失，易造成强度与冲量评估口径割裂。'),
        font='微软雅黑', pt=10.2, color='#1E3042', valign='top', pad=(0, 2, 4, 2), line_spacing=1.22, name='说明/共性缺口')
    open_heading(slide, [ex, ey, ew, 22], '03', '本校准稿切入点与证据边界', accent='#004EA2', name='模块/切入点')
    h.add_textbox(slide, [ex, ey + 25, ew, eh - 25], h.keep_units(
        '以闭式移动高斯压力场建立精确可复算对照，联立追踪测点 p_M(t)、线载荷 q(x)、整板合力 F(t) 及求积步长残差 ΔF(t)；所有演示严守证据边界，不冒充真实求解器或试验结论。'),
        font='微软雅黑', pt=10.2, color='#1E3042', valign='top', pad=(0, 2, 0, 2), line_spacing=1.22, name='说明/切入点')
    h.add_notes(slide, ['建议用时：45 秒。构图：文献证据矩阵（顶部研究问题界定 → 中部 68% 面积通栏五维白底主表 → 底部双栏对称归纳共性缺口与切入点）。'],
                ['文献分类矩阵为学术版式结构示意，排版示例，非科研结果。'])
    return slide



def build_validation_stack_slide(prs, page_num, ds):
    """Slide 9 — 验证纵向对齐 (validation-stack): Top benchmark vs coarse curves + middle shared-axis residual + bottom norms."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '积分步长收敛对照与残差时序定位'
    hdr = h.resolve_header('heu-reference', chapter_label='验证与误差', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '验证与误差', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('validation-stack', body)['zones']

    s_ref = [
        {'name': '基准 (h = 1 mm)', 'x': ds['t'], 'y': ds['F_A'], 'color': '#004EA2', 'width': 2.3, 'msize': 4},
        {'name': '粗步长 (h = 120 mm)', 'x': ds['t'], 'y': ds['F_h120'], 'color': '#B84C08', 'dash': 'dash', 'msize': 4},
        {'name': '中步长 (h = 60 mm)', 'x': ds['t'], 'y': ds['F_h60'], 'color': '#008B9C', 'dash': 'dot', 'msize': 4},
    ]
    h.add_xy_chart(slide, z['refChart'], s_ref,
                   {'min': 0, 'max': 24, 'step': 4, 'label': ''},
                   {'min': 0, 'max': 2.4, 'step': 0.6, 'fmt': '0.0', 'grid': True, 'label': '法向合力 F (kN)'},
                   title='01  二维梯形求积基准 (h = 1 mm) 与粗/中步长合力时程对照（方案 A，a = 50 mm）', name='图表/基准对照')

    s_res = [
        {'name': 'ΔF (h = 120 mm)', 'x': ds['t'], 'y': ds['res_h120'], 'color': '#B84C08', 'msize': 4},
        {'name': 'ΔF (h = 60 mm)', 'x': ds['t'], 'y': ds['res_h60'], 'color': '#008B9C', 'dash': 'dash', 'msize': 4},
        {'name': '零残差基线', 'x': ds['t'], 'y': [0.0] * len(ds['t']), 'color': '#64748B', 'dash': 'dot', 'marker': False, 'width': 1.2},
    ]
    h.add_xy_chart(slide, z['resChart'], s_res,
                   {'min': 0, 'max': 24, 'step': 4, 'label': '时间 t (ms)  [与上图严格共用横轴，垂直对齐追查残差峰值时刻]'},
                   {'min': -0.8, 'max': 0.8, 'step': 0.4, 'fmt': '0.0', 'grid': True, 'label': '残差 ΔF (kN)'},
                   title='02  逐时刻求积残差 ΔF(t) = F_h(t) − F_ref(t)（同横轴纵向对齐）', name='图表/残差时序')

    dx, dy, dw, dh = z['diag']
    open_heading(slide, [dx, dy, dw, 22], '03', '误差口径定义与残差来源定位', name='模块/误差追查')
    diag_txt = h.keep_units(
        '误差统计口径（参考真值：h = 1 mm 细网格积分 F_ref）：\n'
        '• 最大绝对残差：‖ΔF‖_∞ = max_t |F_h(t) − F_ref(t)|\n'
        '• 相对二范数误差：ε_L2 = ‖F_h − F_ref‖_2 / ‖F_ref‖_2 × 100%\n\n'
        '残差波峰成因（上下对照 t = 8, 12, 16 ms）：\n'
        '• 欠采样相位振荡：h = 120 mm 超过全宽 2a = 100 mm（h/a = 2.4），峰脊过节点（t = 12 ms，+0.27 kN）与过单元中点（t = 8, 16 ms，−0.63 kN）交替失真。\n'
        '• 加密收敛阈值：当 h ≤ 30 mm（h/a ≤ 0.6）时每半宽含 ≥ 1.7 个积分段，振荡幅值衰减 97.6%（‖ΔF‖_∞ ≤ 0.015 kN）。\n\n'
        '边界声明：本页为闭式解析场的数值求积收敛真实验算，非流体求解器网格或水池试验结果。'
    )
    h.add_textbox(slide, [dx, dy + 28, dw, dh - 28], diag_txt, font='微软雅黑', pt=9.7, color='#1D2F40',
                  valign='top', pad=(0, 2, 0, 2), line_spacing=1.2, name='说明/误差来源定位',
                  highlights=[('误差统计口径', '#004EA2', True), ('残差波峰成因', '#B84C08', True), ('边界声明：', '#122436', True)])

    sx, sy, sw, sh = z['statsTable']
    open_heading(slide, [sx, sy, sw, 20], '04', '不同求积步长 h 的统计范数与适用范围判定表（方案 A：a = 50 mm, P = 100 kPa）', pt=11, name='模块/统计表')
    verdicts = [
        '欠采样失真区（h/a = 2.4 > 1，禁止用于合力定量）',
        '临界过渡区（h/a = 1.2，残差约 2.3%，仅作粗略趋势）',
        '工程可用阈值（h/a = 0.6，相对 L₂ < 0.6%，满足常规校核）',
        '高精度收敛区（h/a = 0.3，相对 L₂ = 0.14%，曲线重合）',
        '参考基准步长（h/a = 0.02，作为本稿合力比较真值分母）',
    ]
    t_rows = [['求积步长 h (mm)', '无量纲比 h / a', '积分节点数', '峰值合力 F_max (kN)', '最大残差 ‖ΔF‖_∞ (kN)', '相对 L₂ 误差', '收敛判据与适用范围']]
    for qr, vd in zip(ds['quad_rows'], verdicts):
        t_rows.append([f"{qr['h']}", f"{qr['h']/50.0:.2f}", qr['nodes'], f"{qr['fmax']:.4f}",
                       f"{qr['linf']:.4f}", f"{qr['rel_l2']:.2f}%", vd])
    h.add_table(slide, [sx, sy + 23, sw, sh - 23], [0.95, 0.9, 0.9, 1.1, 1.15, 0.9, 2.55], t_rows,
                style='three', font='微软雅黑', pt=9.4, head_pt=9.6,
                align_cols=['center', 'center', 'center', 'center', 'center', 'center', 'left'],
                highlight_cells={(3, 0), (3, 5), (3, 6)}, name='表/求积收敛统计')
    h.add_notes(slide, ['建议用时：45 秒。构图：验证纵向对齐（左上部基准对照与中部残差曲线严格共用时间横轴 → 右侧追查欠采样振荡来源 → 下部通栏统计范数与适用范围表）。'],
                ['数据由 calibration_assets.py 对解析场按不同步长实算复现，排版示例，非科研结果。'])
    return slide


def build_roadmap_swimlane_slide(prs, page_num):
    """Slide 10 — 技术路线泳道 (roadmap-swimlane): 4 horizontal stages x 3 parallel task lanes + convergence arrows + criteria."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '三线并行研究任务与阶段交汇判据'
    hdr = h.resolve_header('heu-reference', chapter_label='总结与计划', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '总结与计划', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('roadmap-swimlane', body)['zones']

    sh = z['stageHead']
    h.add_rule(slide, sh[0], sh[1], sh[0] + sh[2], sh[1], 1.3, '#142536', name='泳道表顶线')
    h.add_rule(slide, sh[0], sh[1] + sh[3], sh[0] + sh[2], sh[1] + sh[3], 1.0, '#004EA2', name='泳道表头线')
    headers = ['并行任务泳道', '阶段一 · 基准建模', '阶段二 · 离散校核', '阶段三 · 多工况联动', '阶段四 · 准则收束', '末端交付与判据']
    for col_box, h_txt in zip(z['headCols'], headers):
        h.add_textbox(slide, col_box, h_txt, font='微软雅黑', pt=10.8, color='#004EA2' if '阶段' in h_txt else '#122436',
                      bold=True, align='left', valign='middle', pad=(4, 0, 2, 0), name=f'阶段头/{h_txt[:3]}')

    lane_specs = [
        ('泳道 A\n解析与机理基准', '#004EA2', [
            'A1 定义移动高斯压力场与 P·a 恒定约束',
            'A2 导出 Δp = 0 弯曲边界与剖面补偿关系',
            'A3 量化有限板长前/尾缘空间截断效应',
            'A4 建立局部峰值与整板冲量双指标口径',
        ], '闭式基准集\n恒等式与量纲 100% 闭合'),
        ('泳道 B\n数值求积与误差', '#008B9C', [
            'B1 构建 Δx = 1 mm 复合梯形参考求积器',
            'B2 扫描 h = 120→1 mm 残差与 L₂/L∞ 范数',
            'B3 生成测点时程、线载荷 q(x) 与误差棒',
            'B4 标定 h/a ≤ 0.6 收敛阈值与适用边界',
        ], '求积核验表\nh ≤ 30 mm 时相对 L₂ < 0.6%'),
        ('泳道 C\n构图实现与回归', '#B84C08', [
            'C1 锁定原生首尾保护与单行正式页眉规范',
            'C2 解耦实现纯白底 9 类正文空间构图接口',
            'C3 同源双构图、误差棒与字形覆盖率回归',
            'C4 实渲整稿核查、备注溯源与公开仓库交付',
        ], '白底构图库\n首尾 0 像素差且全检通过'),
    ]
    for l_idx, (lane_z, (l_title, col, tasks, deliv)) in enumerate(zip(z['lanes'], lane_specs)):
        lr = lane_z['row']
        if l_idx > 0:
            h.add_rule(slide, lr[0], lr[1] - 5, lr[0] + lr[2], lr[1] - 5, 0.75, '#CBD7E3', name=f'泳道分隔/{l_idx}')
        lb = lane_z['label']
        h.add_rule(slide, lb[0], lb[1] + 10, lb[0], lb[1] + lb[3] - 10, 2.6, col, name=f'泳道色标/{l_idx}')
        h.add_textbox(slide, [lb[0] + 8, lb[1], lb[2] - 8, lb[3]], l_title, font='微软雅黑', pt=10.5,
                      color=col, bold=True, valign='middle', pad=(2, 0, 2, 0), line_spacing=1.2, name=f'泳道名/{l_idx}')
        for s_idx, (sb, t_txt) in enumerate(zip(lane_z['stages'], tasks)):
            h.add_rule(slide, sb[0], sb[1] + 12, sb[0] + sb[2] - 14, sb[1] + 12, 1.4, col, name=f'节点顶线/{l_idx}_{s_idx}')
            h.add_textbox(slide, [sb[0], sb[1] + 16, sb[2] - 14, sb[3] - 24], h.keep_units(t_txt), font='微软雅黑', pt=9.8,
                          color='#1C2E40', valign='top', pad=(2, 2, 2, 2), line_spacing=1.22, name=f'节点/{l_idx}_{s_idx}',
                          highlights=[(t_txt[:2], col, True)])
            if s_idx < 3:
                h.add_textbox(slide, [sb[0] + sb[2] - 13, sb[1] + 28, 20, 24], '→', font='微软雅黑', pt=12.5,
                              color='#64788C', bold=True, align='center', pad=(0, 0, 0, 0), name=f'横向推进/{l_idx}_{s_idx}')
        db = lane_z['deliverable']
        h.add_rule(slide, db[0] - 4, db[1] + 10, db[0] - 4, db[1] + db[3] - 10, 0.8, '#CBD7E3', name=f'交付竖线/{l_idx}')
        h.add_textbox(slide, [db[0] + 4, db[1] + 8, db[2] - 4, db[3] - 16], h.keep_units(deliv), font='微软雅黑', pt=9.6,
                      color='#142638', valign='middle', pad=(2, 0, 2, 0), line_spacing=1.2, name=f'交付物/{l_idx}',
                      highlights=[(deliv.split('\n')[0], col, True)])

    # Explicit cross-lane dependency connectors at real convergence junctions (A2->B2, A3->B3, B3->C3, B4->C4)
    for up_lane, lo_lane, st_i, tag in ((0, 1, 1, '↓ 理论真值'), (0, 1, 2, '↓ 截断口径'), (1, 2, 2, '↓ 数据入稿'), (1, 2, 3, '↓ 误差闭环')):
        ub, lb2 = z['lanes'][up_lane]['stages'][st_i], z['lanes'][lo_lane]['stages'][st_i]
        ym = ub[1] + ub[3] - 12
        h.add_textbox(slide, [ub[0] + 14, ym, ub[2] - 32, 22], tag, font='微软雅黑', pt=8.8,
                      color='#004EA2', bold=True, align='center', pad=(0, 0, 0, 0), name=f'跨线依赖/{up_lane}_{st_i}')

    fx, fy, fw, fh = z['footer']
    h.add_rule(slide, fx, fy, fx + fw, fy, 1.1, '#142536', name='泳道表底线')
    h.add_textbox(slide, [fx, fy + 6, fw, fh - 8], h.keep_units(
        '依赖与阶段说明：横向箭头（→）表示同一泳道内的先后递进，纵向标注（↓）仅连接真实跨线输入输出（如 A2 闭式解供给 B2 残差基准、B3 实算数据集驱动 C3 同源双构图回归）；'
        '未虚构日历日期，正式课题可将泳道 A/B 替换为水池试验与求解器开发阶段（排版示例，非科研结果）。'),
        font='微软雅黑', pt=9.8, color='#233547', valign='middle', pad=(0, 0, 0, 0), line_spacing=1.2, name='底栏/路线说明',
        highlights=[('依赖与阶段说明：', '#004EA2', True)])
    h.add_notes(slide, ['建议用时：45 秒。构图：技术路线泳道（四阶段横向推进 × 三条并行任务泳道分行，交汇处标明真实跨线依赖，右端列交付物与可检验判据）。'],
                ['路线图展示校准体系自身依赖结构，无虚构日期，排版示例，非科研结果。'])
    return slide
