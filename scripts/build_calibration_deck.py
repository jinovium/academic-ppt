"""Single reproducible generator for the 10-slide header & multi-body calibration PPTX.
Preserves authentic HEU bookends (Slides 1 & 10) via template.py restore.
All numerical content is analytically constructed (demo only, visibly marked).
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


def build_results_slide(prs, profile_id, page_num, ds, fig_matrix):
    """Hard Page 1 (Slides 2 & 3): Long two-line claim title + 6-panel matrix + 2 charts w/ errBars + table + analysis."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '不同入水速度（v = 4–10 m/s）下二维楔体自由液面演化、测点压力峰值与整板法向合力响应对比'
    hdr = h.resolve_header(profile_id, chapter_label='结果分析', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '结果分析', title, title_kind='claim', notice=NOTICE, page_num=page_num)

    # Compact shared-condition ribbon
    cond_txt = h.keep_units('统一条件：平板 600 × 360 mm  |  移动速度 c = 30 mm/ms  |  方案 A：P = 100 kPa, a = 50 mm  |  方案 B：P = 50 kPa, a = 100 mm  |  误差棒为合成重复性不确定度')
    h.add_textbox(slide, [bx, by, bw, 24], cond_txt, font='微软雅黑', pt=10.5, color='#2B4157',
                  fill_hex='#EDF4FA', line_hex='#C8D9E8', line_pt=0.6, pad=(8, 0, 8, 0), name='证据/results_cond')
    top = by + 30
    rem_h = bh - 30
    lw = round(bw * 0.615, 1)
    rw = bw - lw - 16
    rx = bx + lw + 16

    # Left top: 2x3 matrix + zoom inset
    h.add_textbox(slide, [bx, top, lw, 24], '01 多时刻压力场演化与 t = 2 ms 局部放大（统一色标 0–100 kPa）',
                  font='微软雅黑', pt=12, color='#FFFFFF', bold=True, fill_hex='#004EA2', pad=(8, 0, 8, 0), name='局部标题/场图')
    mat_h = round(rem_h * 0.59, 1)
    add_picture_fit(slide, fig_matrix, [bx, top + 26, lw, mat_h], name='图组/多时刻压力场')

    # Left bottom: quantitative summary table (native editable three-line table)
    tb_top = top + 28 + mat_h + 6
    tb_h = rem_h - (tb_top - top)
    h.add_textbox(slide, [bx, tb_top, lw, 22], '02 关键时刻测点压力与整板法向合力定量对照（基准：方案 A）',
                  font='微软雅黑', pt=11.5, color='#004EA2', bold=True, fill_hex='#EBF3FA', pad=(8, 0, 6, 0), name='局部标题/对比表')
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
        '关联分析：t = 10 ms 时方案 B 中心峰值减半（50 vs 100 kPa），但纵向宽度加倍抵消了峰值下降，整板合力仅低 0.07%；t = 2 ms 时方案 B 压力带更多落出板外，合力偏低 13.19%。\n'
        '结论限定：单点压力峰值不能直接代表整板法向合力；本页数据为解析压力场构造，仅作页眉与图文联动演示。'
    )
    h.add_textbox(slide, [rx + 6, an_top, rw - 6, an_h], analysis, font='微软雅黑', pt=10.5, color='#1D2F40',
                  valign='middle', fill_hex='#F4F8FC', line_hex='#D2DFEB', line_pt=0.6, pad=(8, 4, 8, 4),
                  line_spacing=1.18, name='证据/results_analysis',
                  highlights=[('关联分析：', '#004EA2', True), ('仅低 0.07%', '#B84C08', True),
                              ('偏低 13.19%', '#B84C08', True), ('结论限定：', '#98401D', True)])
    h.add_notes(slide,
                [f'建议用时：50 秒。本页采用{hdr["name"]}（受控双行长标题变体），对比多时刻压力场、测点曲线与整板合力。'],
                ['解析演示数据源 calibration_assets.py：600×360 mm 移动高斯脊压力场及合成不确定度，排版示例，非科研结果。'])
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
    title = '移动压力场控制方程、积分口径与边界假设'
    hdr = h.resolve_header(profile_id, chapter_label='研究方法', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '研究方法', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    lw = round(bw * 0.495, 1)
    rw = bw - lw - 22
    rx = bx + lw + 22

    # Left column: 3 native OMML equations + variable meanings + assumptions card
    h.add_textbox(slide, [bx, by, lw, 26], '01 控制方程与整板法向合力积分（原生可编辑 OMML）',
                  font='微软雅黑', pt=12.5, color='#FFFFFF', bold=True, fill_hex='#004EA2', pad=(8, 0, 8, 0), name='局部标题/方程')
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
        h.add_rect(slide, [bx, cy, lw, block_h], fill_hex='#F8FBFE', line_hex='#D3E0EC', line_pt=0.75, name=f'公式框/{idx}')
        h.add_textbox(slide, [bx + 10, cy + 4, lw - 20, 20], lbl, font='微软雅黑', pt=11.5,
                      color='#004EA2', bold=True, pad=(0, 0, 0, 0), name=f'公式标号/{idx}')
        h.add_omml_box(slide, [bx + 14, cy + 25, lw - 28, block_h - 62], omml, fallback_text=fb,
                       pt=15.5, color='#12202E', name=f'原生公式/{idx}')
        h.add_textbox(slide, [bx + 10, cy + block_h - 36, lw - 20, 32], h.keep_units(note),
                      font='宋体', latin_font='Times New Roman', pt=11, color='#384B5E', valign='middle',
                      pad=(0, 0, 0, 0), line_spacing=1.12, name=f'证据/eq_note_{idx}')
        cy += block_h + 10

    assump_h = (by + bh) - cy
    h.add_rect(slide, [bx, cy, 4, assump_h], fill_hex='#98401D', name='假设饰条')
    assump_txt = h.keep_units(
        '核心假设与比较基准：① 刚性平板域 x ∈ [0, 600] mm、y ∈ [−180, 180] mm，忽略流固弹性变形与空化回弹；'
        '② 方案 A 与 B 保持乘积 P·a = 5000 kPa·mm 恒定（A 峰高带窄，B 峰半带宽），以方案 A 为比较基准检验测点峰值与整板合力的响应差异。'
    )
    h.add_textbox(slide, [bx + 6, cy, lw - 6, assump_h], assump_txt, font='微软雅黑', pt=10.8, color='#223344',
                  valign='middle', fill_hex='#FDF9F3', line_hex='#E4D6BE', line_pt=0.7, pad=(8, 4, 8, 4),
                  line_spacing=1.18, name='证据/method_assump',
                  highlights=[('核心假设与比较基准：', '#98401D', True), ('P·a = 5000 kPa·mm', '#004EA2', True)])

    # Right top: geometry & probe diagram
    h.add_textbox(slide, [rx, by, rw, 26], '02 计算域几何、测点 M 与压力峰线位置',
                  font='微软雅黑', pt=12.5, color='#004EA2', bold=True, fill_hex='#EBF3FA', pad=(8, 0, 8, 0), name='局部标题/几何')
    geom_h = round(bh * 0.49, 1)
    add_picture_fit(slide, fig_geom, [rx, by + 28, rw, geom_h], name='图/计算域几何')

    # Right bottom: native parameter table
    pt_top = by + 32 + geom_h + 6
    pt_h = (by + bh) - pt_top
    h.add_textbox(slide, [rx, pt_top, rw, 24], '03 两组对照算例参数与物理含义',
                  font='微软雅黑', pt=12, color='#004EA2', bold=True, fill_hex='#EBF3FA', pad=(8, 0, 8, 0), name='局部标题/参数表')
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
    """Slide 6: heu-reference + warm academic literature comparison matrix & research gap."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FAF7F0')
    title = '高速入水冲击建模代表性方法对照与研究切入点'
    hdr = h.resolve_header('heu-reference', chapter_label='研究综述', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '研究综述', title, title_kind='rubric', notice=NOTICE + '（文献条目为结构示意）', page_num=page_num)

    # Top row: 3 editorial problem cards with distinct top accent bars
    card_h = 136
    cw = (bw - 28) / 3.0
    cards = [
        ('#004EA2', '01 工程现象与测量痛点',
         '入水初期喷溅射流薄、自由面剧烈翻转；单点压力传感器常受局部空泡与采样间隔影响，难以单独反推整板法向合力。'),
        ('#008B9C', '02 现有数值方法共性瓶颈',
         '网格法需加密追踪界面且对大变形易畸变；无网格粒子法（SPH）易捕捉飞溅，但粗间距核平滑会削平局部压力峰值。'),
        ('#98401D', '03 本研究的核心切入问题',
         '建立“局部测点峰值—压力场空间展宽—整板合力积分”统一量化口径，并分离离散截断与物理耗散的误差贡献。'),
    ]
    for i, (accent, head, body_txt) in enumerate(cards):
        cx = bx + i * (cw + 14)
        h.add_rect(slide, [cx, by, cw, card_h], fill_hex='#FFFFFF', line_hex='#DDD4C3', line_pt=0.8, name=f'卡片/{i+1}')
        h.add_rect(slide, [cx, by, cw, 4], fill_hex=accent, name=f'卡片顶条/{i+1}')
        h.add_textbox(slide, [cx + 12, by + 10, cw - 24, 24], head, font='微软雅黑', pt=12.5,
                      color=accent, bold=True, pad=(0, 0, 0, 0), name=f'卡片标题/{i+1}')
        h.add_textbox(slide, [cx + 12, by + 36, cw - 24, card_h - 44], h.keep_units(body_txt),
                      font='微软雅黑', pt=11.2, color='#283644', valign='top', pad=(0, 2, 0, 2),
                      line_spacing=1.22, name=f'卡片正文/{i+1}')

    # Middle: warm academic comparison table (illustrative method taxonomy)
    mid_top = by + card_h + 14
    mid_h = 310
    h.add_textbox(slide, [bx, mid_top, bw, 24], '代表性建模路线四维比较（结构示意，具体文献引用按真实课题替换）',
                  font='微软雅黑', pt=12, color='#183450', bold=True, pad=(2, 0, 2, 0), name='局部标题/文献矩阵')
    lit_rows = [
        ['建模路线（示意类别）', '典型代表与控制框架', '已验证对象与条件', '主要优势', '现有局限与待检验缺口'],
        ['势流 / Wagner 渐近理论', '自相似冲击与射流根部匹配', '规则二维楔体、小斜升角初期入水', '解析可复算、无离散耗散', '难以处理喷溅破碎、回落及三维复杂附体'],
        ['欧拉网格 VOF / Level-Set', '有限体积界面重构与自适应网格', '中等航速砰击压力与水柱爬升', '守恒性好、壁面边界层易局部加密', '剧烈飞溅需极高网格代价，存在数值涂抹'],
        ['弱可压 SPH / δ-SPH', '拉格朗日核插值 + 密度耗散项', '大变形入水喷溅与多相流固耦合', '天然追踪飞溅液滴与移动边界', '粗粒子间距下峰值削平、壁面压力振荡显著'],
        ['混合偶合与多尺度核修正', '近壁高阶核修正 + 分区耦合求解', '多航速入水峰值与整板合力联动', '兼顾局部峰值精度与计算代价', '跨工况收敛阶与不确定度界仍缺系统对比'],
    ]
    h.add_table(slide, [bx, mid_top + 26, bw, mid_h - 26], [1.45, 1.55, 1.45, 1.45, 1.9], lit_rows,
                style='warm', font='微软雅黑', pt=10.8, head_pt=11.2,
                align_cols=['left', 'left', 'left', 'left', 'left'],
                highlight_cells={(4, 0), (4, 4)}, row_heights=[1.05, 1.0, 1.0, 1.0, 1.05], name='文献对比矩阵')

    # Bottom synthesis strip
    bot_top = mid_top + mid_h + 14
    bot_h = (by + bh) - bot_top
    h.add_rect(slide, [bx, bot_top, 6, bot_h], fill_hex='#98401D', name='切入饰条')
    gap_txt = (
        '共性缺口归纳 → 本研究切入路线：已有工作多将“测点压力峰值”与“整板合力”分开评估，且较少同时报告离散收敛误差与测量/重复性不确定度。'
        '后续章节依次建立控制方程与积分基准（第 4–5 页）、分析离散核截断机理（第 7 页），并给出精度—代价收敛边界（第 8 页）。'
    )
    h.add_textbox(slide, [bx + 8, bot_top, bw - 8, bot_h], gap_txt, font='微软雅黑', pt=11.5, color='#23313E',
                  valign='middle', fill_hex='#EFE7D8', line_hex='#D4C5AA', line_pt=0.75, pad=(12, 4, 12, 4),
                  line_spacing=1.22, name='研究切入结论',
                  highlights=[('共性缺口归纳 → 本研究切入路线：', '#98401D', True)])
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示学校模板参考式页眉搭配暖底卡片与四维文献对比矩阵，说明页眉统一不限制正文风格。'],
                ['文献分类表为学术框架排版示意，非具体实测文献数据；排版示例，非科研结果。'])
    return slide


def build_dark_mechanism_slide(prs, page_num, ds, fig_dark):
    """Slide 7: formal-academic (tone='dark' w/ frosted logo plate) + dark-field mechanism & convergence."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#071B32')
    title = '粒子间距与核截断导致的峰值衰减机理及跨尺度收敛边界'
    hdr = h.resolve_header('formal-academic', chapter_label='机理分析', page_title=title, tone='dark', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '机理分析', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    lw = round(bw * 0.515, 1)
    rw = bw - lw - 20
    rx = bx + lw + 20

    # Left: dark-navy matched 2D delta-p + 1D kernel smoothing schematic
    add_picture_fit(slide, fig_dark, [bx, by, lw, bh], name='图/暗场核平滑机理')

    # Right top: native editable dark XY chart with c:errBars
    ch_h = round(bh * 0.535, 1)
    s_conv = [
        {'name': '标准核格式（相对误差）', 'x': ds['dx'], 'y': ds['err_std'], 'color': '#FF9F43', 'err': ds['err_std_u']},
        {'name': '改进高阶核（相对误差）', 'x': ds['dx'], 'y': ds['err_imp'], 'color': '#5CE1E6', 'dash': 'dash', 'err': ds['err_imp_u']},
    ]
    h.add_xy_chart(slide, [rx, by, rw, ch_h], s_conv,
                   {'min': 0, 'max': 8.5, 'step': 2, 'label': '离散粒子间距 dx (mm)'},
                   {'min': 0, 'max': 14, 'step': 2, 'grid': True, 'label': '峰值相对误差 (%)'},
                   title='不同离散间距下的峰值相对误差（含不确定度误差棒）', dark=True, name='图表/暗场收敛曲线')

    # Right bottom: two dark translucent structured mechanism & competing-explanation cards
    c_top = by + ch_h + 14
    c_h = (bh - ch_h - 24) / 2.0
    m1 = h.keep_units(
        '当离散间距 dx = 8 mm（约为特征半宽 a = 50 mm 的 16%）时，紧支核平滑使峰顶削平 −11.8 kPa，同时把能量横向展宽至翼部；'
        '加密至 dx = 1 mm 后，改进核误差收敛至 0.42% ± 0.07%，较标准核降低 64.4%。'
    )
    m2 = h.keep_units(
        '需排除两类替代解释：① 时间欠采样导致的漏峰（通过加密输出步长分离）；② 物理黏性耗散（本解析基准无黏）。'
        '当前判据仅适用于单峰光滑冲击波阵面，含气泡夹带或二次破碎时需另行校核局部色散。'
    )
    for idx, (accent, head, body_txt) in enumerate([
        ('#5CE1E6', '01 因果证据：核截断削峰与翼部展宽补偿', m1),
        ('#FF9F43', '02 竞争解释与适用边界', m2),
    ]):
        y = c_top + idx * (c_h + 10)
        h.add_rect(slide, [rx, y, rw, c_h], fill_hex='#0E2B49', line_hex='#2C5074', line_pt=0.8, name=f'暗场卡片/{idx+1}')
        h.add_rect(slide, [rx, y, 4, c_h], fill_hex=accent, name=f'暗场饰条/{idx+1}')
        h.add_textbox(slide, [rx + 12, y + 6, rw - 20, 22], head, font='微软雅黑', pt=12,
                      color=accent, bold=True, pad=(0, 0, 0, 0), name=f'暗场小标题/{idx+1}')
        h.add_textbox(slide, [rx + 12, y + 29, rw - 20, c_h - 34], body_txt, font='微软雅黑', pt=10.8,
                      color='#E6F1FC', valign='top', pad=(0, 1, 0, 1), line_spacing=1.18, name=f'暗场正文/{idx+1}')
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示正式学术左齐式页眉的 dark 变体（浅底校标牌保真校标）搭配整页深海军蓝暗场机理构图。'],
                ['暗场压差场与离散收敛序列均来自 calibration_assets.py 解析构造，排版示例，非科研结果。'])
    return slide


def build_validation_slide(prs, page_num, ds):
    """Slide 8: heu-reference (light) + local-dark left metric panel + right validation chart & matrix table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '基准算例离散收敛验证、误差分解与计算代价权衡'
    hdr = h.resolve_header('heu-reference', chapter_label='验证与误差', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '验证与误差', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    # Left local-dark sidebar inside light canvas (28% width)
    sw = round(bw * 0.285, 1)
    rw = bw - sw - 20
    rx = bx + sw + 20
    h.add_rect(slide, [bx, by, sw, bh], fill_hex='#0C2D52', rounded=True, name='局部深底栏')
    h.add_textbox(slide, [bx + 16, by + 16, sw - 32, 24], '核心验证指标（dx = 1.0 mm）',
                  font='微软雅黑', pt=12.5, color='#8FDDF6', bold=True, pad=(0, 0, 0, 0), name='侧栏标题')
    h.add_textbox(slide, [bx + 16, by + 44, sw - 32, 48], '0.42% ± 0.07%',
                  font='Bahnschrift', pt=28, color='#FFFFFF', bold=True, pad=(0, 0, 0, 0), name='大数指标/误差')
    h.add_textbox(slide, [bx + 16, by + 94, sw - 32, 42], h.keep_units('改进核峰值相对误差，较标准核 1.18% 下降 64.4%（同耗时 24 h）'),
                  font='微软雅黑', pt=10.8, color='#D9ECFA', valign='top', pad=(0, 0, 0, 0), line_spacing=1.18, name='指标限定/1')
    h.add_rule(slide, bx + 16, by + 148, bx + sw - 16, by + 148, 0.8, '#2C5680', name='侧栏分隔1')

    h.add_textbox(slide, [bx + 16, by + 160, sw - 32, 24], '误差定义与收敛阶',
                  font='微软雅黑', pt=12, color='#8FDDF6', bold=True, pad=(0, 0, 0, 0), name='侧栏小节2')
    err_def = h.keep_units(
        '相对误差：ε = |p_num − p_ref| / p_ref × 100%\n基准分母为解析峰顶 p_ref = 100 kPa。\n\n'
        '表观收敛阶：\n• 标准核格式：O(dx^1.10)\n• 改进高阶核：O(dx^1.33)\n\n'
        '工程推荐平衡点：dx = 2.0 mm（误差 1.05%，耗时 5.8 h，较 0.5 mm 节省 94% 算力）。'
    )
    h.add_textbox(slide, [bx + 16, by + 188, sw - 32, 225], err_def, font='微软雅黑', pt=10.8,
                  color='#EAF4FD', valign='top', pad=(0, 0, 0, 0), line_spacing=1.22, name='误差口径说明')
    h.add_rule(slide, bx + 16, by + 426, bx + sw - 16, by + 426, 0.8, '#2C5680', name='侧栏分隔2')

    h.add_textbox(slide, [bx + 16, by + 438, sw - 32, 24], '失效边界与未覆盖工况',
                  font='微软雅黑', pt=12, color='#FFB86C', bold=True, pad=(0, 0, 0, 0), name='侧栏小节3')
    fail_txt = h.keep_units('dx = 8 mm 时局部峰值低估达 11.8%，不可用于极值载荷校核；当前基准不含三维端效应与气垫可压缩性。')
    h.add_textbox(slide, [bx + 16, by + 464, sw - 32, bh - 476], fail_txt, font='微软雅黑', pt=10.8,
                  color='#FFE5C8', valign='top', pad=(0, 0, 0, 0), line_spacing=1.2, name='失效边界说明')

    # Right top: native editable XY validation & error curve with error bars
    ch_h = round(bh * 0.54, 1)
    s_val = [
        {'name': '标准核格式 ε_std (%)', 'x': ds['dx'], 'y': ds['err_std'], 'color': '#B84C08', 'err': ds['err_std_u']},
        {'name': '改进高阶核 ε_imp (%)', 'x': ds['dx'], 'y': ds['err_imp'], 'color': '#004EA2', 'dash': 'dash', 'err': ds['err_imp_u']},
    ]
    h.add_xy_chart(slide, [rx, by, rw, ch_h], s_val,
                   {'min': 0, 'max': 8.5, 'step': 1.0, 'fmt': '0.0', 'label': '离散粒子间距 dx (mm)'},
                   {'min': 0, 'max': 14, 'step': 2, 'grid': True, 'label': '峰值相对误差 ε (%)'},
                   title='基准算例离散收敛曲线与重复性误差棒（基准 p_ref = 100 kPa）', name='图表/收敛验证')

    # Right bottom: native sensitivity & cost tradeoff matrix table
    tb_top = by + ch_h + 12
    tb_h = (by + bh) - tb_top
    h.add_textbox(slide, [rx, tb_top, rw, 24], '多尺度工况敏感性与计算代价矩阵（均以 p_ref = 100 kPa 为基准）',
                  font='微软雅黑', pt=12, color='#004EA2', bold=True, fill_hex='#EBF3FA', pad=(8, 0, 8, 0), name='局部标题/误差表')
    v_rows = [['离散间距 dx (mm)', '标准核误差 (%)', '改进核误差 (%)', '相对降幅', '单工况耗时 (h)', '工程适用判据']]
    verdicts = ['仅作定性趋势，极值不可用', '粗筛参数，峰值仍偏低', '推荐平衡点（误差≈1%）', '高精度校核基准', '收敛渐近参照（代价过高）']
    for dx, es, ei, eu_s, eu_i, ch_cost, vd in zip(ds['dx'], ds['err_std'], ds['err_imp'], ds['err_std_u'], ds['err_imp_u'], ds['cost_h'], verdicts):
        drop = (es - ei) / es * 100.0
        v_rows.append([f'{dx:.1f}', f'{es:.2f} ± {eu_s:.2f}', f'{ei:.2f} ± {eu_i:.2f}',
                       f'−{drop:.1f}%', f'{ch_cost:.2f}', vd])
    h.add_table(slide, [rx, tb_top + 26, rw, tb_h - 26], [1.1, 1.25, 1.25, 0.9, 1.0, 2.0], v_rows,
                style='tinted', font='微软雅黑', pt=10.5, head_pt=10.8,
                align_cols=['center', 'center', 'center', 'center', 'center', 'left'],
                highlight_cells={(3, 0), (3, 2), (3, 5)}, name='表/敏感性误差矩阵')
    h.add_notes(slide,
                ['建议用时：45 秒。本页演示学校模板参考式页眉搭配“左局部深底关键指标栏 + 右浅底收敛曲线与敏感性表”的非对称分区构图。'],
                ['收敛误差与耗时数据均为 calibration_assets.py 合成校准序列，排版示例，非科研结果。'])
    return slide


def build_roadmap_slide(prs, page_num):
    """Slide 9: formal-academic (light) + upper 4-column contribution matrix + lower 4-stage roadmap & milestone table."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '核心创新贡献对应关系与后续试验验证技术路线'
    hdr = h.resolve_header('formal-academic', chapter_label='总结与计划', page_title=title, tone='light', variant='auto')
    bx, by, bw, bh = h.draw_header(slide, hdr, '总结与计划', title, title_kind='rubric', notice=NOTICE, page_num=page_num)

    # Upper section (48%): Problem -> Method Change -> Evidence -> Limitation matrix
    up_h = round(bh * 0.47, 1)
    h.add_textbox(slide, [bx, by, bw, 24], '01 核心创新点与证据边界对应表（具体问题 → 方法改动 → 对应证据 → 剩余局限）',
                  font='微软雅黑', pt=12, color='#004EA2', bold=True, fill_hex='#EBF3FA', pad=(8, 0, 8, 0), name='局部标题/贡献矩阵')
    c_rows = [
        ['具体科学/工程问题', '本研究方法改动', '对应证据位置与指标', '明确局限与外推边界'],
        ['单点测压峰值无法独立反映整板法向冲击合力', '建立“压力场分布—测点时程—面积分合力”联合评价框架', '第 2–3 页：t = 10 ms 峰值减半而合力仅差 0.07%', '当前解析演示场忽略板面弹性回弹与二次空化'],
        ['粗粒子间距下核截断导致压力峰值系统性低估', '引入近壁高阶核修正并同步监控翼部展宽守恒性', '第 7–8 页：dx = 1 mm 误差由 1.18% 降至 0.42%', '仅在单峰光滑冲击前沿验证，破碎飞溅区待补测'],
        ['跨方案对比常因不确定度口径缺失导致误判', '将误差棒语义（类型、方向、正负值）与结论型标题纳入核对', '第 2、7、8 页曲线误差棒与跨页证据校验脚本', '自动核对不替代独立试验基准与原始数据复算'],
    ]
    h.add_table(slide, [bx, by + 26, bw, up_h - 26], [1.55, 1.75, 1.75, 1.75], c_rows,
                style='three', font='微软雅黑', pt=10.6, head_pt=11,
                align_cols=['left', 'left', 'left', 'left'],
                highlight_cells={(1, 2), (2, 2), (3, 2)}, name='表/创新贡献矩阵')

    # Lower section (49%): 4-stage dependency roadmap cards + compact milestone verification table
    lo_top = by + up_h + 14
    lo_h = (by + bh) - lo_top
    h.add_textbox(slide, [bx, lo_top, bw, 24], '02 任务依赖技术路线与阶段可检验里程碑（按阶段编排，未虚构具体日历日期）',
                  font='微软雅黑', pt=12, color='#FFFFFF', bold=True, fill_hex='#123659', pad=(8, 0, 8, 0), name='局部标题/技术路线')

    stages = [
        ('#004EA2', '阶段一 · 解析基准定标', '完成控制方程、积分口径与误差定义冻结；输出闭式解校验集。'),
        ('#0070C0', '阶段二 · 数值敏感性扫描', '开展粒子间距与核修正多尺度扫描；锁定工程精度—代价拐点。'),
        ('#008B9C', '阶段三 · 水池试验独立对照', '接入落体/拖曳水池高速摄像与压力阵列，校核喷溅高度与合力。'),
        ('#98401D', '阶段四 · 不确定度与结题', '量化试验—计算综合偏差，界定外推边界并形成论文与答辩稿。'),
    ]
    st_top = lo_top + 30
    st_h = 96
    gap = 22
    sw = (bw - 3 * gap) / 4.0
    for i, (col, st_head, st_desc) in enumerate(stages):
        sx = bx + i * (sw + gap)
        h.add_rect(slide, [sx, st_top, sw, st_h], fill_hex='#F7FAFD', line_hex=col, line_pt=1.1, rounded=True, name=f'阶段卡/{i+1}')
        h.add_rect(slide, [sx, st_top, sw, 26], fill_hex=col, name=f'阶段头/{i+1}')
        h.add_textbox(slide, [sx + 8, st_top + 2, sw - 16, 22], st_head, font='微软雅黑', pt=11,
                      color='#FFFFFF', bold=True, pad=(0, 0, 0, 0), name=f'阶段名/{i+1}')
        h.add_textbox(slide, [sx + 8, st_top + 30, sw - 16, st_h - 34], st_desc, font='微软雅黑', pt=10.2,
                      color='#223344', valign='top', pad=(0, 1, 0, 1), line_spacing=1.16, name=f'阶段内容/{i+1}')
        if i < 3:
            h.add_textbox(slide, [sx + sw + 2, st_top + 32, gap - 4, 28], '→', font='微软雅黑', pt=16,
                          color='#5A7188', bold=True, align='center', pad=(0, 0, 0, 0), name=f'依赖箭头/{i+1}')

    mt_top = st_top + st_h + 10
    mt_h = (by + bh) - mt_top
    m_rows = [
        ['阶段', '前置依赖', '阶段交付成果', '可检验判据 / 通过条件', '当前状态'],
        ['阶段一', '问题定义与几何口径冻结', '闭式压力场与合力积分脚本', '积分误差 < 0.05%，单位量纲闭环', '演示已完成'],
        ['阶段二', '阶段一基准通过', '五级离散收敛表与误差棒曲线', '推荐分辨率相对误差 ≤ 1.5%', '演示已完成'],
        ['阶段三', '阶段二参数窗与传感器标定', '多工况试验—仿真同步对照集', '自由面形态与合力峰值偏差可解释', '拟开展'],
        ['阶段四', '阶段三独立试验校核完成', '完整不确定度预算与局限清单', '失败工况与适用域完整入档', '计划中'],
    ]
    h.add_table(slide, [bx, mt_top, bw, mt_h], [0.75, 1.6, 1.75, 1.9, 0.85], m_rows,
                style='tinted', font='微软雅黑', pt=10.2, head_pt=10.5,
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


def build_deck(output_pptx: Path, fields_json: Path, fig_dir: Path):
    output_pptx = output_pptx.resolve()
    fields_json = fields_json.resolve()
    fig_dir = fig_dir.resolve()
    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    fields_json.parent.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    ds = ca.compute_dataset()
    fig_matrix = ca.render_field_matrix(fig_dir)
    fig_geom = ca.render_geometry_figure(fig_dir)
    fig_dark = ca.render_dark_mechanism_figure(fig_dir)

    prs = Presentation(str(BOOKENDS))
    update_cover_fields(prs.slides[0], COVER_FIELDS)

    # Slides 2 & 3: Hard Page 1 (same content, heu-reference vs formal-academic, long two-line claim title)
    build_results_slide(prs, 'heu-reference', 2, ds, fig_matrix)
    build_results_slide(prs, 'formal-academic', 3, ds, fig_matrix)
    # Slides 4 & 5: Hard Page 2 (same content, heu-reference vs formal-academic, 3 OMML equations + geometry + params)
    build_method_slide(prs, 'heu-reference', 4, fig_geom)
    build_method_slide(prs, 'formal-academic', 5, fig_geom)
    # Slides 6..9: 4 more distinct body compositions across light, warm, dark, and local-dark
    build_literature_slide(prs, 6)
    build_dark_mechanism_slide(prs, 7, ds, fig_dark)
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
    args = parser.parse_args()
    build_deck(args.output, args.fields, args.fig_dir)


if __name__ == '__main__':
    main()
