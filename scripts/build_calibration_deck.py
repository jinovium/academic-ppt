"""Single reproducible generator for the 10-slide header & multi-body calibration PPTX.
Preserves authentic HEU bookends (Slides 1 & 10) via template.py restore.
Combines closed-form analytic pressure fields, 2D numerical force quadrature, and clearly
labeled synthetic trends (demo only, visibly marked on every body slide).
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from PIL import Image
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration_assets as ca
import calibration_ppt_helpers as h
import template as tpl

ROOT = Path(__file__).resolve().parents[1]
BOOKENDS = ROOT / 'assets' / 'heu-bookends.pptx'
NOTICE = '排版示例，非科研结果'
COVER_FIELDS = {
    '15': ['学术页眉构图校准'],
    '16': ['哈尔滨工程大学'],
    '13': ['类型', '：', '校准稿'],
    '14': ['说明：', '排版示例（非科研）'],
}


def add_blank_slide(prs):
    blank = min(prs.slide_layouts, key=lambda lo: len(lo.placeholders))
    slide = prs.slides.add_slide(blank)
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)
    return slide


def add_picture_fit(slide, img_path: Path, box, name='示意图'):
    with Image.open(img_path) as im:
        iw, ih = im.size
    bx, by, bw, bh = box
    scale = min(bw / iw, bh / ih)
    w, ht = iw * scale, ih * scale
    pic = slide.shapes.add_picture(str(img_path), h.px(bx + (bw - w) / 2), h.px(by + (bh - ht) / 2),
                                   width=h.px(w), height=h.px(ht))
    pic.name = name
    return pic


def move_slide_to_end(prs, slide_index):
    sldIdLst = prs.slides._sldIdLst
    el = sldIdLst[slide_index]
    sldIdLst.remove(el)
    sldIdLst.append(el)


def add_section_heading(slide, box, label, accent='#004EA2', pt=12, name='局部标题'):
    """Clean white-grounded academic module heading: thin left accent bar + bold title + bottom hairline."""
    x, y, w, ht = box
    h.add_rect(slide, [x, y + 3, 4, ht - 6], fill_hex=accent, name=f'{name}/标')
    h.add_textbox(slide, [x + 9, y, w - 9, ht - 2], label, font='微软雅黑', pt=pt,
                  color='#122436', bold=True, pad=(0, 0, 0, 0), name=name)
    h.add_rule(slide, x, y + ht - 1, x + w, y + ht - 1, 0.75, '#D0DCE7', name=f'{name}/底线')


def build_results_slide(prs, profile_id, page_num, ds, fig_matrix):
    """Hard Page 1 (Slides 2 & 3): Concise single-line claim title + condition bar + 6-panel matrix + 2 charts w/ errBars + table + analysis."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '峰值减半与半宽加倍下的测点与合力响应'
    hdr = h.resolve_header(profile_id, chapter_label='结果分析', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)

    # Compact shared-condition ribbon (pure white base with thin rule & blue left anchor)
    cond_txt = h.keep_units('模型条件：600 × 360 mm 平板解析压力场  |  固定移速 c = 30 mm/ms  |  方案 A：P = 100 kPa, a = 50 mm  |  方案 B：P = 50 kPa, a = 100 mm  |  误差棒为合成示例')
    h.add_rect(slide, [bx, by, 3.5, 24], fill_hex='#004EA2', name='条件栏锚线')
    h.add_textbox(slide, [bx + 4, by, bw - 4, 24], cond_txt, font='微软雅黑', pt=10.5, color='#25384B',
                  fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.65, pad=(8, 0, 8, 0), name='证据/results_cond')
    top = by + 30
    rem_h = bh - 30
    lw = round(bw * 0.615, 1)
    rw = bw - lw - 16
    rx = bx + lw + 16

    # Left top: 2x3 matrix + zoom inset
    add_section_heading(slide, [bx, top, lw, 24], '01  多时刻压力场演化与 t = 2 ms 局部放大（统一色标 0–100 kPa）', name='局部标题/场图')
    mat_h = round(rem_h * 0.59, 1)
    add_picture_fit(slide, fig_matrix, [bx, top + 26, lw, mat_h], name='图组/多时刻压力场')

    # Left bottom: quantitative summary table (native editable pure-white three-line table)
    tb_top = top + 28 + mat_h + 6
    tb_h = rem_h - (tb_top - top)
    add_section_heading(slide, [bx, tb_top, lw, 22], '02  关键时刻测点压力与整板法向合力定量对照（基准：方案 A）', pt=11.5, name='局部标题/对比表')
    rows = [['时刻 t (ms)', 'p_M(A) (kPa)', 'p_M(B) (kPa)', 'F_A (kN)', 'F_B (kN)', '(F_B−F_A)/F_A']]
    for row in ds['summary']:
        rows.append([f"{row['t']}", f"{row['pA']:.2f}", f"{row['pB']:.2f}",
                     f"{row['FA']:.4f}", f"{row['FB']:.4f}", f"{row['relF']:+.2f}%"])
    h.add_table(slide, [bx, tb_top + 24, lw, tb_h - 24], [1.0, 1.15, 1.15, 1.0, 1.0, 1.25], rows,
                style='three', pt=11, head_pt=11, highlight_cells={(1, 5), (2, 5)}, name='对比表/压力与合力')

    # Right: two native editable XY charts with embedded xlsx & c:errBars + structured analysis
    ch_h = round(rem_h * 0.365, 1)
    s_p = [
        {'name': '方案 A (P=100, a=50)', 'x': ds['t'], 'y': ds['pM_A'], 'color': '#004EA2', 'err': ds['err_pA']},
        {'name': '方案 B (P=50, a=100)', 'x': ds['t'], 'y': ds['pM_B'], 'color': '#008B9C', 'dash': 'dash', 'err': ds['err_pB']},
    ]
    h.add_xy_chart(slide, [rx, top, rw, ch_h], s_p,
                   {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 120, 'step': 40, 'grid': True, 'label': 'p_M (kPa)'},
                   title='测点 M(300, 0) 压力时程（含误差棒）', compact=True, name='图表/测点压力')
    s_f = [
        {'name': '方案 A 合力', 'x': ds['t'], 'y': ds['F_A'], 'color': '#004EA2', 'err': ds['err_FA']},
        {'name': '方案 B 合力', 'x': ds['t'], 'y': ds['F_B'], 'color': '#008B9C', 'dash': 'dash', 'err': ds['err_FB']},
    ]
    h.add_xy_chart(slide, [rx, top + ch_h + 4, rw, ch_h], s_f,
                   {'min': 0, 'max': 24, 'step': 6, 'label': '时间 t (ms)'},
                   {'min': 0, 'max': 2.2, 'step': 1.0, 'fmt': '0.0', 'grid': True, 'label': '合力 F (kN)'},
                   title='整板法向合力时程 F(t)（含误差棒）', compact=True, name='图表/整板合力')

    an_top = top + 2 * ch_h + 10
    an_h = rem_h - (an_top - top)
    h.add_rect(slide, [rx, an_top, 4, an_h], fill_hex='#004EA2', name='分析饰条')
    analysis = h.keep_units(
        '关联分析：t = 10 ms 时方案 B 中心解析峰值减半（50 vs 100 kPa），但纵向半宽加倍使翼部展宽补偿，数值积分合力仅低 0.07%；t = 2 ms 时方案 B 压力带更多落出板外，合力偏低 13.19%。\n'
        '来源与限定：压力场与测点值为闭式解析计算，合力为 1 mm 步长梯形数值积分，曲线误差棒为合成示例；单点峰值不能替代整板积分，非实测或求解器验证。'
    )
    h.add_textbox(slide, [rx + 6, an_top, rw - 6, an_h], analysis, font='微软雅黑', pt=10.3, color='#1D2F40',
                  valign='middle', fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.65, pad=(8, 4, 8, 4),
                  line_spacing=1.16, name='证据/results_analysis',
                  highlights=[('关联分析：', '#004EA2', True), ('仅低 0.07%', '#B84C08', True),
                              ('偏低 13.19%', '#B84C08', True), ('来源与限定：', '#98401D', True)])
    h.add_notes(slide,
                [f'建议用时：50 秒。本页采用{hdr["name"]}（简短单行结论型页题 + 共用条件栏），对比固定移速平板解析压力场在幅值减半、半宽加倍时的测点响应与整板数值积分合力。'],
                ['数据来源分三层：① 压力场与测点 M 为闭式解析计算；② 合力 F(t) 为 1 mm 复合梯形数值积分；③ 曲线误差棒为合成不确定度示例（用于检验 c:errBars）。排版示例，非科研结果。'])
    return slide


OMML_XC = (
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub>'
    '<m:r><m:t>(y, t) = c t − </m:t></m:r>'
    '<m:f><m:num><m:sSup><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:num>'
    '<m:den><m:r><m:t>ℓ</m:t></m:r></m:den></m:f>'
)

OMML_P = (
    '<m:r><m:t>p(x, y, t) = P exp</m:t></m:r>'
    '<m:d><m:dPr><m:begChr m:val="["/><m:endChr m:val="]"/></m:dPr><m:e>'
    '<m:r><m:t>−</m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>x − </m:t></m:r>'
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub></m:num>'
    '<m:den><m:r><m:t>a</m:t></m:r></m:den></m:f></m:e></m:d></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup>'
    '<m:r><m:t> − </m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>y</m:t></m:r></m:num>'
    '<m:den><m:r><m:t>b</m:t></m:r></m:den></m:f></m:e></m:d></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup>'
    '</m:e></m:d>'
)

OMML_F = (
    '<m:r><m:t>F(t) = </m:t></m:r>'
    '<m:sSup><m:e><m:r><m:t>10</m:t></m:r></m:e><m:sup><m:r><m:t>−6</m:t></m:r></m:sup></m:sSup>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>−180</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>180</m:t></m:r></m:sup><m:e>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>0</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>600</m:t></m:r></m:sup><m:e><m:r><m:t>p(x, y, t) dx dy</m:t></m:r></m:e></m:nary>'
    '</m:e></m:nary>'
)


def build_method_slide(prs, profile_id, page_num, fig_geom):
    """Hard Page 2 (Slides 4 & 5): 3 native OMML equations + geometry diagram + parameter table + assumptions."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '移动压力场控制方程与积分口径'
    hdr = h.resolve_header(profile_id, chapter_label='研究方法', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '研究方法', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    lw = round(bw * 0.495, 1)
    rw = bw - lw - 22
    rx = bx + lw + 22

    # Left column: 3 native OMML equations + variable meanings + pure-white assumptions card
    add_section_heading(slide, [bx, by, lw, 26], '01  控制方程与整板法向合力积分（原生可编辑 OMML）', pt=12.5, name='局部标题/方程')
    eq_specs = [
        ('(1) 压力峰线轨迹方程', OMML_XC, 'x_c(y,t) = ct - y^2/l',
         't = 0 ms 时峰线顶点位于左边界 x = 0；参数 ℓ 控制横向后掠弯曲程度。', 102),
        ('(2) 二维移动压力场分布', OMML_P, 'p(x,y,t) = P exp[-((x-x_c)/a)^2 - (y/b)^2]',
         '沿 x 偏离峰线 a 时压力衰减至 1/e；参数 b 控制沿横向 y 的展宽衰减。', 120),
        ('(3) 整板法向合力积分', OMML_F, 'F(t) = 10^-6 int int p(x,y,t) dx dy',
         '压力单位 kPa，面积 mm²，系数 10⁻⁶ 换算合力为 kN；x、y 均取 1 mm 步长复合梯形积分。', 124),
    ]
    cy = by + 34
    for idx, (lbl, omml, fb, note, block_h) in enumerate(eq_specs, 1):
        h.add_rect(slide, [bx, cy, lw, block_h], fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.75, name=f'公式框/{idx}')
        h.add_textbox(slide, [bx + 10, cy + 4, lw - 20, 20], lbl, font='微软雅黑', pt=11.5,
                      color='#004EA2', bold=True, pad=(0, 0, 0, 0), name=f'公式标号/{idx}')
        h.add_omml_box(slide, [bx + 14, cy + 25, lw - 28, block_h - 62], omml, fallback_text=fb,
                       pt=15.5, color='#12202E', name=f'原生公式/{idx}')
        h.add_textbox(slide, [bx + 10, cy + block_h - 36, lw - 20, 32], h.keep_units(note),
                      font='宋体', latin_font='Times New Roman', pt=11, color='#344658', valign='middle',
                      pad=(0, 0, 0, 0), line_spacing=1.12, name=f'证据/eq_note_{idx}')
        cy += block_h + 10

    assump_h = (by + bh) - cy
    h.add_rect(slide, [bx, cy, 4, assump_h], fill_hex='#B84C08', name='假设饰条')
    assump_txt = h.keep_units(
        '核心假设与比较基准：① 刚性平板域 x ∈ [0, 600] mm、y ∈ [−180, 180] mm，忽略流固弹性变形与空化回弹；'
        '② 方案 A 与 B 保持乘积 P·a = 5000 kPa·mm 恒定（A 峰高带窄，B 峰半带宽），以方案 A 为比较基准检验测点峰值与整板合力的响应差异。'
    )
    h.add_textbox(slide, [bx + 6, cy, lw - 6, assump_h], assump_txt, font='微软雅黑', pt=10.8, color='#1E3042',
                  valign='middle', fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.7, pad=(8, 4, 8, 4),
                  line_spacing=1.18, name='证据/method_assump',
                  highlights=[('核心假设与比较基准：', '#B84C08', True), ('P·a = 5000 kPa·mm', '#004EA2', True)])

    # Right top: geometry & probe diagram
    add_section_heading(slide, [rx, by, rw, 26], '02  计算域几何、测点 M 与压力峰线位置', pt=12.5, name='局部标题/几何')
    geom_h = round(bh * 0.49, 1)
    add_picture_fit(slide, fig_geom, [rx, by + 28, rw, geom_h], name='图/计算域几何')

    # Right bottom: native pure-white parameter table
    pt_top = by + 32 + geom_h + 6
    pt_h = (by + bh) - pt_top
    add_section_heading(slide, [rx, pt_top, rw, 24], '03  两组对照算例参数与物理含义', pt=12, name='局部标题/参数表')
    p_rows = [
        ['参数与符号', '方案 A', '方案 B', '物理含义与控制作用'],
        ['峰值压力 P (kPa)', '100', '50', '中心峰脊最大载荷幅值（B 减半）'],
        ['纵向半宽 a (mm)', '50', '100', '沿 x 衰减特征尺度（B 加倍）'],
        ['横向半宽 b (mm)', '120', '120', '沿板宽 y 方向对称衰减宽度'],
        ['峰线曲率 ℓ (mm)', '200', '200', '决定抛物线后掠弧度'],
        ['峰脊移速 c (mm/ms)', '30', '30', 't = 10 ms 时峰顶扫过中心点 M'],
    ]
    h.add_table(slide, [rx, pt_top + 26, rw, pt_h - 26], [1.65, 0.72, 0.72, 2.3], p_rows,
                style='tinted', font='微软雅黑', pt=10.8, head_pt=11,
                align_cols=['left', 'center', 'center', 'left'], highlight_cells={(1, 2), (2, 2)}, name='参数表/双算例')
    h.add_notes(slide,
                [f'建议用时：45 秒。本页采用{hdr["name"]}（单行标准版），从三条控制方程对应到右图几何测点与算例参数表。'],
                ['解析模型定义自 calibration_assets.py，公式采用原生 OMML 编码，排版示例，非科研结果。'])
    return slide


def build_literature_slide(prs, page_num):
    """Slide 6: heu-reference + pure-white 3-card & 4D literature comparison matrix (layout demo)."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '冲击载荷建模路线四维对比（版式示意）'
    hdr = h.resolve_header('heu-reference', chapter_label='研究综述', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '研究综述', title, title_kind='rubric', notice=NOTICE + '（文献条目为结构示意）', page_num=page_num)

    # Top row: 3 pure-white editorial problem cards with crisp top accent rules
    card_h = 136
    cw = (bw - 28) / 3.0
    cards = [
        ('#004EA2', '01 评价口径问题（示意）',
         '移动冲击载荷兼具局部高峰与空间展宽；单点压力峰值难以独立代表整板合力，须联合考察时空分布。'),
        ('#008B9C', '02 常见建模路线特点（示意）',
         '解析方法便于复算但几何受限；网格法与粒子法各有界面追踪、离散耗散与算力代价权衡，须按真实问题验证。'),
        ('#B84C08', '03 本校准稿演示脉络',
         '用可复算平板解析压力场演示图文联动与公式推导（第 2–5、7 页），并用合成趋势校准验证与敏感性版式（第 7–8 页）。'),
    ]
    for i, (accent, head, body_txt) in enumerate(cards):
        cx = bx + i * (cw + 14)
        h.add_rect(slide, [cx, by, cw, card_h], fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.8, name=f'卡片/{i+1}')
        h.add_rect(slide, [cx, by, cw, 3.5], fill_hex=accent, name=f'卡片顶条/{i+1}')
        h.add_textbox(slide, [cx + 12, by + 10, cw - 24, 24], head, font='微软雅黑', pt=12.5,
                      color=accent, bold=True, pad=(0, 0, 0, 0), name=f'卡片标题/{i+1}')
        h.add_textbox(slide, [cx + 12, by + 36, cw - 24, card_h - 44], h.keep_units(body_txt),
                      font='微软雅黑', pt=11.2, color='#1E3042', valign='top', pad=(0, 2, 0, 2),
                      line_spacing=1.22, name=f'卡片正文/{i+1}')

    # Middle: pure-white grid comparison table (illustrative method taxonomy)
    mid_top = by + card_h + 14
    mid_h = 310
    add_section_heading(slide, [bx, mid_top, bw, 24], '代表性建模路线四维比较（结构示意，具体文献引用按真实课题替换）', pt=12, name='局部标题/文献矩阵')
    lit_rows = [
        ['建模路线（示意类别）', '典型代表与控制框架', '已验证对象与条件', '主要优势', '现有局限与待检验缺口'],
        ['势流 / Wagner 渐近理论', '自相似冲击与射流根部匹配', '规则二维楔体、小斜升角初期入水', '解析可复算、无离散耗散', '难以处理喷溅破碎、回落及三维复杂附体'],
        ['欧拉网格 VOF / Level-Set', '有限体积界面重构与自适应网格', '中等航速砰击压力与水柱爬升', '守恒性好、壁面边界层易局部加密', '剧烈飞溅需极高网格代价，存在数值涂抹'],
        ['弱可压 SPH / δ-SPH', '拉格朗日核插值 + 密度耗散项', '大变形入水喷溅与多相流固耦合', '天然追踪飞溅液滴与移动边界', '粗粒子间距下峰值削平、壁面压力振荡显著'],
        ['混合偶合与多尺度核修正', '近壁高阶核修正 + 分区耦合求解', '多航速入水峰值与整板合力联动', '兼顾局部峰值精度与计算代价', '跨工况收敛阶与不确定度界仍缺系统对比'],
    ]
    h.add_table(slide, [bx, mid_top + 28, bw, mid_h - 28], [1.45, 1.55, 1.45, 1.45, 1.9], lit_rows,
                style='grid', font='微软雅黑', pt=10.8, head_pt=11.2,
                align_cols=['left', 'left', 'left', 'left', 'left'],
                highlight_cells={(4, 0), (4, 4)}, row_heights=[1.05, 1.0, 1.0, 1.0, 1.05], name='文献对比矩阵')

    # Bottom synthesis strip (pure white base with blue anchor bar & thin border)
    bot_top = mid_top + mid_h + 14
    bot_h = (by + bh) - bot_top
    h.add_rect(slide, [bx, bot_top, 4.5, bot_h], fill_hex='#004EA2', name='切入饰条')
    gap_txt = (
        '版式结构说明 → 本校准稿内容衔接：正式报告应在此归纳真实文献的共同缺口并引出可检验问题。'
        '本演示稿不虚构未执行的试验或求解器结论，后续页面严格区分解析场计算（第 2–5、7 页左）与合成趋势版式示例（第 7 页右、第 8 页）。'
    )
    h.add_textbox(slide, [bx + 7, bot_top, bw - 7, bot_h], gap_txt, font='微软雅黑', pt=11.3, color='#1E3042',
                  valign='middle', fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.75, pad=(12, 4, 12, 4),
                  line_spacing=1.2, name='研究切入结论',
                  highlights=[('版式结构说明 → 本校准稿内容衔接：', '#004EA2', True)])
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示纯白底下的三卡片加四维文献对比矩阵版式，通过顶条与细线建立分区层级。'],
                ['文献分类表为学术框架排版示意，非具体实测文献数据；排版示例，非科研结果。'])
    return slide


def build_mechanism_slide(prs, page_num, ds, fig_mech):
    """Slide 7: formal-academic (pure white #FFFFFF) + analytic A/B compensation figure + synthetic trend."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '幅值—半宽补偿机理与合成趋势'
    hdr = h.resolve_header('formal-academic', chapter_label='机理分析', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '机理分析', title, title_kind='rubric', notice=NOTICE + '（右图为合成趋势）', page_num=page_num)

    lw = round(bw * 0.515, 1)
    rw = bw - lw - 20
    rx = bx + lw + 20

    # Left: pure-white exact analytic 2D delta-p (with curved Delta p = 0 contour) + 1D y=0 profile comparison
    add_picture_fit(slide, fig_mech, [bx, by, lw, bh], name='图/解析补偿机理')

    # Right top: native editable pure-white XY chart with synthetic trend & synthetic error bars
    ch_h = round(bh * 0.535, 1)
    s_conv = [
        {'name': '合成基线趋势（示例）', 'x': ds['scale_s'], 'y': ds['trend_base'], 'color': '#B84C08', 'err': ds['trend_base_u']},
        {'name': '合成参照趋势（示例）', 'x': ds['scale_s'], 'y': ds['trend_alt'], 'color': '#004EA2', 'dash': 'dash', 'err': ds['trend_alt_u']},
    ]
    h.add_xy_chart(slide, [rx, by, rw, ch_h], s_conv,
                   {'min': 0, 'max': 8.5, 'step': 2, 'label': '合成无量纲尺度参数 s'},
                   {'min': 0, 'max': 14, 'step': 2, 'grid': True, 'label': '合成偏差趋势 (%)'},
                   title='合成参数衰减趋势与合成误差棒（白底图表版式示例，非求解器）', dark=False, name='图表/合成参数趋势')

    # Right bottom: two pure-white cards with thin rules & left accent bars
    c_top = by + ch_h + 14
    c_h = (bh - ch_h - 24) / 2.0
    m1 = h.keep_units(
        '左图严格按解析公式计算（t = 10 ms）：Δp = 0 等值线沿抛物线峰线弯曲，满足 |x − x_c(y)| = 48.1 mm；'
        '核心区 B 峰低 50 kPa，而两侧负差翼部 B 持续高于 A，整板积分合力由此接近（1.8198 vs 1.8211 kN）。'
    )
    m2 = h.keep_units(
        '本页严格区分两类材料：① 左图为闭式解析压差与剖面；② 右上曲线及误差棒为手工合成趋势，仅用于校准白底图表与 c:errBars 校验。'
        '未执行任何真实核算法求解，不构成核截断因果证明或求解器验证。'
    )
    for idx, (accent, head, body_txt) in enumerate([
        ('#004EA2', '01 解析可复算机理：峰顶降幅与翼部展宽的积分补偿', m1),
        ('#B84C08', '02 证据来源界定与演示边界（非真实算法验证）', m2),
    ]):
        y = c_top + idx * (c_h + 10)
        h.add_rect(slide, [rx, y, rw, c_h], fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.8, name=f'机理卡片/{idx+1}')
        h.add_rect(slide, [rx, y, 4, c_h], fill_hex=accent, name=f'机理饰条/{idx+1}')
        h.add_textbox(slide, [rx + 12, y + 6, rw - 20, 22], head, font='微软雅黑', pt=11.8,
                      color=accent, bold=True, pad=(0, 0, 0, 0), name=f'机理小标题/{idx+1}')
        h.add_textbox(slide, [rx + 12, y + 29, rw - 20, c_h - 34], body_txt, font='微软雅黑', pt=10.5,
                      color='#1E3042', valign='top', pad=(0, 1, 0, 1), line_spacing=1.18, name=f'机理正文/{idx+1}')
    h.add_notes(slide,
                ['建议用时：45 秒。纯白底左右分栏：左图展示 A/B 解析压差场与真实 Δp = 0 弯曲等值线，右上图以明确标注的合成趋势演示白底曲线与误差棒。'],
                ['左图来自闭式解析函数 p(x,y,t)；右上曲线与误差棒为 calibration_assets.py 合成趋势数列，非真实求解器或核算法验证。排版示例，非科研结果。'])
    return slide


def build_validation_slide(prs, page_num, ds):
    """Slide 8: heu-reference + pure-white asymmetric left summary column + right validation chart & matrix."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '误差口径、合成趋势与代价矩阵（版式）'
    hdr = h.resolve_header('heu-reference', chapter_label='验证与误差', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '验证与误差', title, title_kind='rubric', notice=NOTICE + '（全页数值为合成趋势）', page_num=page_num)

    # Left asymmetric white column (28.5% width) framed by thin rule & blue top accent (no dark block)
    sw = round(bw * 0.285, 1)
    rw = bw - sw - 20
    rx = bx + sw + 20
    h.add_rect(slide, [bx, by, sw, bh], fill_hex='#FFFFFF', line_hex='#D2DCE6', line_pt=0.85, name='左侧要点栏')
    h.add_rect(slide, [bx, by, sw, 3.5], fill_hex='#004EA2', name='侧栏顶条')
    h.add_textbox(slide, [bx + 16, by + 14, sw - 32, 24], '合成参照读数示例（尺度 s = 1.0）',
                  font='微软雅黑', pt=12, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name='侧栏标题')
    h.add_textbox(slide, [bx + 16, by + 42, sw - 32, 48], '0.42% ± 0.07%',
                  font='Bahnschrift', pt=28, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name='大数指标/误差')
    h.add_textbox(slide, [bx + 16, by + 92, sw - 32, 42], h.keep_units('相对合成基线 1.18% 差 −64.4%（演示定量限定写法，非实测精度）'),
                  font='微软雅黑', pt=10.5, color='#283B4E', valign='top', pad=(0, 0, 0, 0), line_spacing=1.18, name='指标限定/1')
    h.add_rule(slide, bx + 16, by + 146, bx + sw - 16, by + 146, 0.8, '#D2DCE6', name='侧栏分隔1')

    h.add_textbox(slide, [bx + 16, by + 158, sw - 32, 24], '误差口径与数据性质说明',
                  font='微软雅黑', pt=12, color='#004EA2', bold=True, pad=(0, 0, 0, 0), name='侧栏小节2')
    err_def = h.keep_units(
        '标准相对误差口径：\nε = |x − x_ref| / |x_ref| × 100%\n\n'
        '数据性质声明：\n本页曲线、误差棒与耗时均为手工构造的合成趋势数列，仅用于校准“白底非对称侧栏 + 收敛图 + 矩阵表”排版结构。\n\n'
        '不代表任何实际求解器的收敛阶、改进精度或工程选参推荐。'
    )
    h.add_textbox(slide, [bx + 16, by + 186, sw - 32, 226], err_def, font='微软雅黑', pt=10.5,
                  color='#1E3042', valign='top', pad=(0, 0, 0, 0), line_spacing=1.2, name='误差口径说明')
    h.add_rule(slide, bx + 16, by + 424, bx + sw - 16, by + 424, 0.8, '#D2DCE6', name='侧栏分隔2')

    h.add_textbox(slide, [bx + 16, by + 436, sw - 32, 24], '真实算法验证前置条件',
                  font='微软雅黑', pt=12, color='#B84C08', bold=True, pad=(0, 0, 0, 0), name='侧栏小节3')
    fail_txt = h.keep_units('真实报告作出精度或参数推荐前，须接入可复现求解器输出、独立解析或试验基准、误差分母及失败工况。')
    h.add_textbox(slide, [bx + 16, by + 462, sw - 32, bh - 474], fail_txt, font='微软雅黑', pt=10.5,
                  color='#3B2A1E', valign='top', pad=(0, 0, 0, 0), line_spacing=1.2, name='失效边界说明')

    # Right top: native editable XY synthetic trend chart with error bars
    ch_h = round(bh * 0.54, 1)
    s_val = [
        {'name': '合成基线趋势 (%)', 'x': ds['scale_s'], 'y': ds['trend_base'], 'color': '#B84C08', 'err': ds['trend_base_u']},
        {'name': '合成参照趋势 (%)', 'x': ds['scale_s'], 'y': ds['trend_alt'], 'color': '#004EA2', 'dash': 'dash', 'err': ds['trend_alt_u']},
    ]
    h.add_xy_chart(slide, [rx, by, rw, ch_h], s_val,
                   {'min': 0, 'max': 8.5, 'step': 1.0, 'fmt': '0.0', 'label': '合成无量纲尺度参数 s'},
                   {'min': 0, 'max': 14, 'step': 2, 'grid': True, 'label': '合成偏差趋势 (%)'},
                   title='合成参数衰减趋势与合成误差棒（验证页图表版式示例，非实算验证）', name='图表/合成验证趋势')

    # Right bottom: native pure-white sensitivity & cost matrix table
    tb_top = by + ch_h + 12
    tb_h = (by + bh) - tb_top
    add_section_heading(slide, [rx, tb_top, rw, 24], '合成参数敏感性与耗时矩阵结构示例（全部数列为合成演示，非工程推荐）', pt=11.8, name='局部标题/误差表')
    v_rows = [['合成尺度 s', '合成基线 (%)', '合成参照 (%)', '相对差值', '合成耗时 (h)', '版式判据占位示例（非推荐）']]
    verdicts = ['示意：粗尺度高偏差区', '示意：过渡尺度区间', '示意：中间高亮对照行', '示意：细尺度低偏差区', '示意：极细尺度高耗时区']
    for sc, es, ei, eu_s, eu_i, ch_cost, vd in zip(ds['scale_s'], ds['trend_base'], ds['trend_alt'], ds['trend_base_u'], ds['trend_alt_u'], ds['cost_h'], verdicts):
        drop = (es - ei) / es * 100.0
        v_rows.append([f'{sc:.1f}', f'{es:.2f} ± {eu_s:.2f}', f'{ei:.2f} ± {eu_i:.2f}',
                       f'−{drop:.1f}%', f'{ch_cost:.2f}', vd])
    h.add_table(slide, [rx, tb_top + 28, rw, tb_h - 28], [1.0, 1.25, 1.25, 0.9, 1.0, 2.1], v_rows,
                style='clean', font='微软雅黑', pt=10.5, head_pt=10.6,
                align_cols=['center', 'center', 'center', 'center', 'center', 'left'],
                highlight_cells={(3, 0), (3, 2), (3, 5)}, name='表/合成敏感性矩阵')
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示纯白底下的非对称左右分栏（左要点与误差口径细线栏 + 右收敛图与白底细线矩阵表）；全页数列为合成趋势。'],
                ['全页曲线、误差棒与耗时均为 calibration_assets.py 合成数列，仅用于演示验证页版式与误差口径写法，非真实算法收敛验证或工程推荐。排版示例，非科研结果。'])
    return slide


def build_roadmap_slide(prs, page_num):
    """Slide 9: formal-academic (light) + upper 4-column contribution matrix + lower 4-stage roadmap & milestone table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '核心工作对应关系与阶段计划'
    hdr = h.resolve_header('formal-academic', chapter_label='总结与计划', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '总结与计划', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    # Upper section (48%): Problem -> Method Change -> Evidence -> Limitation pure-white three-line matrix
    up_h = round(bh * 0.47, 1)
    add_section_heading(slide, [bx, by, bw, 24], '01  核心工作与证据边界对应表（具体问题 → 方法改动 → 对应证据 → 剩余局限）', pt=12, name='局部标题/贡献矩阵')
    c_rows = [
        ['校准问题与展示目标', '本仓库实现与版式设计', '对应页面与可复核证据', '数据属性与明确局限'],
        ['单点测压峰值不能独立反映整板法向冲击合力', '构建平板解析压力场 + 1 mm 复合梯形积分联合演示', '第 2–5、7 页左：t = 10 ms 峰减半而合力差 −0.07%', '闭式解析与数值积分，不含真实流固耦合或空化'],
        ['统一纯白底与科学证据来源须同步清晰区分', '全稿统一 #FFFFFF 与白底细线表，明确区分解析与合成', '第 6–8 页纯白多构图、Δp = 0 弯曲等值线与合成趋势表', '未执行真实核算法求解，不构成精度或工程推荐'],
        ['页眉层级统一与跨版证据语义防漏检', '简短单行页题配条件栏分工 + 误差棒与结论标题自动核对', '第 2–5 页同内容对照与 compare_evidence.py 回归', '自动核对不替代人工复核原始来源与实际投影观感'],
    ]
    h.add_table(slide, [bx, by + 28, bw, up_h - 28], [1.55, 1.75, 1.75, 1.75], c_rows,
                style='three', font='微软雅黑', pt=10.6, head_pt=11,
                align_cols=['left', 'left', 'left', 'left'],
                highlight_cells={(1, 2), (2, 2), (3, 2)}, name='表/创新贡献矩阵')

    # Lower section (49%): pure-white 4-stage dependency roadmap cards + white milestone table
    lo_top = by + up_h + 14
    lo_h = (by + bh) - lo_top
    add_section_heading(slide, [bx, lo_top, bw, 24], '02  任务依赖技术路线与阶段可检验里程碑（按阶段编排，未虚构具体日历日期）', pt=12, name='局部标题/技术路线')

    stages = [
        ('#004EA2', '阶段一 · 解析基准定标', '完成控制方程、积分口径与误差定义冻结；输出闭式解校验集。'),
        ('#0070C0', '阶段二 · 纯白版式校准', '完成两套正式页眉、误差棒校验回归与六类纯白正文版式定型。'),
        ('#008B9C', '阶段三 · 水池试验独立对照', '接入落体/拖曳水池高速摄像与压力阵列，校核喷溅高度与合力。'),
        ('#B84C08', '阶段四 · 不确定度与结题', '量化试验—计算综合偏差，界定外推边界并形成论文与答辩稿。'),
    ]
    st_top = lo_top + 30
    st_h = 94
    gap = 22
    sw = (bw - 3 * gap) / 4.0
    for i, (col, st_head, st_desc) in enumerate(stages):
        sx = bx + i * (sw + gap)
        h.add_rect(slide, [sx, st_top, sw, st_h], fill_hex='#FFFFFF', line_hex='#CBD7E3', line_pt=0.9, name=f'阶段卡/{i+1}')
        h.add_rect(slide, [sx, st_top, sw, 3.5], fill_hex=col, name=f'阶段顶条/{i+1}')
        h.add_textbox(slide, [sx + 10, st_top + 8, sw - 20, 22], st_head, font='微软雅黑', pt=11,
                      color=col, bold=True, pad=(0, 0, 0, 0), name=f'阶段名/{i+1}')
        h.add_textbox(slide, [sx + 10, st_top + 32, sw - 20, st_h - 36], st_desc, font='微软雅黑', pt=10.2,
                      color='#223344', valign='top', pad=(0, 1, 0, 1), line_spacing=1.16, name=f'阶段内容/{i+1}')
        if i < 3:
            h.add_textbox(slide, [sx + sw + 2, st_top + 32, gap - 4, 28], '→', font='微软雅黑', pt=16,
                          color='#5A7188', bold=True, align='center', pad=(0, 0, 0, 0), name=f'依赖箭头/{i+1}')

    mt_top = st_top + st_h + 10
    mt_h = (by + bh) - mt_top
    m_rows = [
        ['阶段', '前置依赖', '阶段交付成果', '可检验判据 / 通过条件', '当前状态'],
        ['阶段一', '问题定义与几何口径冻结', '闭式压力场与合力积分脚本', '积分误差 < 0.05%，单位量纲闭环', '解析演示已完成'],
        ['阶段二', '阶段一基准与规范冻结', '两套正式页眉、六类纯白版式与误差棒校验', '短页题层级清晰、首尾 0 误差、误差棒回归全过', '版式校准已完成'],
        ['阶段三', '接入真实课题求解器与试验', '多工况数值计算与试验同步对照集', '自由面形态、测点压力与合力偏差可独立复核', '待真实数据接入'],
        ['阶段四', '阶段三独立试验校核完成', '完整不确定度预算与局限清单', '失败工况、敏感性与适用域完整入档', '计划中'],
    ]
    h.add_table(slide, [bx, mt_top, bw, mt_h], [0.75, 1.6, 1.75, 1.9, 0.85], m_rows,
                style='clean', font='微软雅黑', pt=10.2, head_pt=10.5,
                align_cols=['center', 'left', 'left', 'left', 'center'],
                highlight_cells={(1, 4), (2, 4)}, name='表/阶段里程碑')
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示正式学术左齐式页眉搭配“上四列贡献映射 + 下阶段依赖路线图与里程碑表”的通栏结构。'],
                ['贡献映射与阶段计划为排版结构示例，明确区分“演示已完成”与“拟开展/计划中”，排版示例，非科研结果。'])
    return slide


def update_cover_fields(cover_slide, fields):
    A_T = '{http://schemas.openxmlformats.org/drawingml/2006/main}t'
    for sh in cover_slide.shapes:
        cnv = sh._element.xpath('.//*[local-name()="cNvPr"]')
        if not cnv:
            continue
        sid = cnv[0].get('id')
        if sid not in fields:
            continue
        t_nodes = list(sh._element.iter(A_T))
        runs = fields[sid]
        if len(t_nodes) != len(runs):
            raise ValueError(f'Cover field {sid} run count mismatch: {len(t_nodes)} vs {len(runs)}')
        for node, text in zip(t_nodes, runs):
            node.text = text


def build_deck(output_pptx: Path, fields_json: Path, fig_dir: Path, font: str = None):
    output_pptx = output_pptx.resolve()
    fields_json = fields_json.resolve()
    fig_dir = fig_dir.resolve()
    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    fields_json.parent.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    font_info = ca.configure_cjk_font(preferred=font)
    print(f'FONT_CHECK: selected={font_info["selectedFont"]} ({font_info["fontPath"]}), '
          f'checked={font_info["checkedChars"]} chars, missing={len(font_info["missingChars"])}')
    ds = ca.compute_dataset()
    fig_matrix = ca.render_field_matrix(fig_dir)
    fig_geom = ca.render_geometry_figure(fig_dir)
    fig_mech = ca.render_mechanism_figure(fig_dir)

    prs = Presentation(str(BOOKENDS))
    update_cover_fields(prs.slides[0], COVER_FIELDS)

    # Slides 2 & 3: Hard Page 1 (same content, heu-reference vs formal-academic, pure white #FFFFFF)
    build_results_slide(prs, 'heu-reference', 2, ds, fig_matrix)
    build_results_slide(prs, 'formal-academic', 3, ds, fig_matrix)
    # Slides 4 & 5: Hard Page 2 (same content, heu-reference vs formal-academic, 3 OMML equations + geometry + params)
    build_method_slide(prs, 'heu-reference', 4, fig_geom)
    build_method_slide(prs, 'formal-academic', 5, fig_geom)
    # Slides 6..9: 4 more distinct pure-white #FFFFFF body compositions
    build_literature_slide(prs, 6)
    build_mechanism_slide(prs, 7, ds, fig_mech)
    build_validation_slide(prs, 8, ds)
    build_roadmap_slide(prs, 9)

    # Move original HEU closing slide (currently index 1) to final slide (Slide 10)
    move_slide_to_end(prs, 1)

    fields_json.write_text(json.dumps(COVER_FIELDS, ensure_ascii=False, indent=2), encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmpd:
        draft = Path(tmpd) / 'draft.pptx'
        prs.save(str(draft))
        if output_pptx.exists():
            output_pptx.unlink()
        report = tpl.endpoints(draft, COVER_FIELDS, out=output_pptx)
    print(f'GENERATED: {output_pptx} ({report["pages"]} slides, matchedBookends={report["matchedBookends"]})')
    print(f'FIELDS: {fields_json}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'out' / 'header-body-calibration.pptx')
    parser.add_argument('--fields', type=Path, default=ROOT / 'out' / 'calibration-fields.json')
    parser.add_argument('--fig-dir', type=Path, default=ROOT / 'out' / 'figs')
    parser.add_argument('--font', default=None, help='显式指定中文绘图字体名称或 .ttf/.otf/.ttc 文件路径')
    args = parser.parse_args()
    build_deck(args.output, args.fields, args.fig_dir, font=args.font)


if __name__ == '__main__':
    main()
