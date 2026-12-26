"""Native python-pptx helpers implementing header-profiles.json, tables, OMML and charts."""
import json
import re
from pathlib import Path
from lxml import etree
from pptx.chart.data import XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
HEADER_SPEC = json.loads((ASSETS / 'header-profiles.json').read_text('utf-8'))
LOGO_FILE = ASSETS / HEADER_SPEC['logoAsset']['file']
EMU_PER_PX = 9525  # 1280 * 9525 = 12192000 EMU; 720 * 9525 = 6858000 EMU


def px(v):
    return Emu(int(round(v * EMU_PER_PX)))


def rgb(hex_str):
    s = hex_str.lstrip('#')
    return RGBColor(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def keep_units(text, units=('mm²', 'mm', 'kN', 'kPa', 'm/s', 'ms', 'km', 'cm', 'Hz', 'Pa', 's', 'h')):
    names = '|'.join(re.escape(u) for u in sorted(units, key=len, reverse=True))
    return re.sub(rf'(\d) (?=(?:{names})(?![A-Za-z0-9²³/]))', '\\1\u00a0', text)


def estimate_width(text, pt):
    total = 0.0
    for ch in str(text or ''):
        if ch in ' .,:;\'!':
            total += 0.34
        elif ch in 'iIl1|()[]':
            total += 0.42
        elif ch in 'MW%—–':
            total += 0.94
        elif ' ' <= ch <= '~':
            total += 0.62
        else:
            total += 1.02
    return total * pt * 4.0 / 3.0


def resolve_header(profile_id, chapter_label='', page_title='', tone='light', variant='auto', has_footer=True):
    spec = HEADER_SPEC['profiles'][profile_id]
    pal = spec['tones'][tone]
    pt_cfg, ch_cfg = spec['pageTitle'], spec['chapterLabel']
    logo_s = spec['logo']['single']
    logo_gap = spec['margins'].get('logoGap', 22)
    title_right = logo_s[0] - logo_gap
    dash_rule = None
    if 'connectorDash' in spec:
        cd = spec['connectorDash']
        dg = spec['margins'].get('dashGap', 12)
        ch_w = min(ch_cfg['maxWidth'], max(ch_cfg['minWidth'], int(estimate_width(chapter_label, ch_cfg['pt']) + 12))) if chapter_label else 0
        base_start = (ch_cfg['left'] + ch_w + dg) if chapter_label else ch_cfg['left']
        need = estimate_width(page_title, pt_cfg['singlePt']) + 8
        avail_norm = title_right - (base_start + (cd['normalWidth'] + dg if chapter_label else 0))
        avail_comp = title_right - (base_start + (cd['compactWidth'] + dg if chapter_label else 0))
        dash_w = (cd['normalWidth'] if need <= avail_norm else cd['compactWidth']) if chapter_label else 0
        title_left = (base_start + dash_w + dg) if chapter_label else ch_cfg['left']
        title_avail = title_right - title_left
        if variant == 'auto' and need > avail_comp:
            variant = 'twoLine'
        two = variant == 'twoLine'
        ch_box = [ch_cfg['left'], ch_cfg['top'], ch_w, ch_cfg['twoLineHeight'] if two else ch_cfg['height']] if chapter_label else None
        if ch_box:
            dx = ch_box[0] + ch_box[2] + dg
            dy = cd['yTwoLine'] if two else cd['ySingle']
            dash_rule = [dx, dy, dx + dash_w, dy, cd['weight'], pal['dash']]
    else:
        title_left = pt_cfg['left']
        title_avail = pt_cfg.get('width', title_right - title_left)
        need = estimate_width(page_title, pt_cfg['singlePt']) + 8
        if variant == 'auto' and need > title_avail:
            variant = 'twoLine'
        two = variant == 'twoLine'
        ch_top = ch_cfg.get('twoLineTop', ch_cfg['top']) if two else ch_cfg['top']
        ch_box = [ch_cfg['left'], ch_top, ch_cfg['width'], ch_cfg['height']] if chapter_label else None

    div_y = spec['divider']['yTwoLine'] if two else spec['divider']['ySingle']
    logo_box = spec['logo']['twoLine'] if two else spec['logo']['single']
    accents = spec['accentBlocks']['twoLine'] if two else spec['accentBlocks']['single']
    title_box = [title_left, pt_cfg['topTwoLine'] if two else pt_cfg['topSingle'],
                 title_avail, pt_cfg['heightTwoLine'] if two else pt_cfg['heightSingle']]
    div_rules = []
    if 'leftWeight' in spec['divider']:
        sx = (ch_box[0] + ch_box[2] + spec['divider']['leftOverhang']) if ch_box else 206
        div_rules.append([spec['margins']['left'], div_y, sx, div_y, spec['divider']['leftWeight'], pal['ruleLeft']])
        div_rules.append([sx + spec['divider']['gap'], div_y, 1280 - spec['margins']['right'], div_y, spec['divider']['rightWeight'], pal['ruleRight']])
    else:
        div_rules.append([spec['margins']['left'], div_y, 1280 - spec['margins']['right'], div_y, spec['divider']['weight'], pal['rule']])
        div_rules.append([spec['margins']['left'], div_y, spec['margins']['left'] + spec['divider']['keylineWidth'], div_y, spec['divider']['keylineWeight'], pal['keyline']])
    bkey = ('twoLine' if two else 'single') + ('' if has_footer else 'NoFooter')
    body = spec['bodyArea'][bkey]
    lp = pal.get('logoPlate')
    logo_plate = [logo_box[0]-lp['padX'], logo_box[1]-lp['padY'], logo_box[2]+2*lp['padX'], logo_box[3]+2*lp['padY'], lp['fill'], lp['border']] if lp else None
    return {
        'id': spec['id'], 'name': spec['name'], 'tone': tone, 'variant': 'twoLine' if two else 'single',
        'pal': pal, 'headerBand': [0, 0, 1280, div_y + 2, pal['headerFill']] if pal.get('headerFill') else None,
        'accentBlocks': accents, 'chapterBox': ch_box, 'dashRule': dash_rule, 'titleBox': title_box,
        'titlePt': max(pt_cfg['minPt'], pt_cfg['twoLinePt']) if two else pt_cfg['singlePt'],
        'titleLineSpacing': pt_cfg['lineSpacing'] if two else None, 'chStyle': ch_cfg, 'tStyle': pt_cfg,
        'logoBox': logo_box, 'logoPlate': logo_plate, 'dividerY': div_y, 'dividerRules': div_rules,
        'footerRule': [spec['margins']['bodySide'], spec['footer']['ruleY'], 1280 - spec['margins']['right'], spec['footer']['ruleY'], spec['footer']['ruleWeight'], pal['footerRule']] if has_footer else None,
        'noticeBox': spec['footer']['notice'] if has_footer else None,
        'pageBox': spec['footer']['page'] if has_footer else None, 'body': body,
    }


ALIGN_MAP = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}
VALIGN_MAP = {'top': MSO_ANCHOR.TOP, 'middle': MSO_ANCHOR.MIDDLE, 'bottom': MSO_ANCHOR.BOTTOM}


def _set_ea_font(run, ea_font, latin_font=None):
    run.font.name = latin_font or ea_font
    rpr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set('typeface', ea_font)


def set_slide_bg(slide, hex_color):
    # Hide master full-page gray shape on body slides so solid fill renders accurately
    slide._element.set('showMasterSp', '0')
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = rgb(hex_color)


def add_rect(slide, box, fill_hex=None, line_hex=None, line_pt=0.8, rounded=False, name='背景分区'):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, px(box[0]), px(box[1]), px(box[2]), px(box[3]))
    sh.name = name
    if rounded and len(sh.adjustments):
        sh.adjustments[0] = 0.08
    if fill_hex:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill_hex)
    else:
        sh.fill.background()
    if line_hex:
        sh.line.color.rgb = rgb(line_hex)
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    return sh


def add_rule(slide, x1, y1, x2, y2, weight_pt, hex_color, name='版面分隔'):
    h = max(1.0, weight_pt * 4.0 / 3.0) if abs(y2 - y1) < 0.5 else abs(y2 - y1)
    w = max(1.0, weight_pt * 4.0 / 3.0) if abs(x2 - x1) < 0.5 else abs(x2 - x1)
    left = min(x1, x2)
    top = (y1 - h / 2.0) if abs(y2 - y1) < 0.5 else min(y1, y2)
    return add_rect(slide, [left, top, w, h], fill_hex=hex_color, line_hex=None, name=name)


def add_textbox(slide, box, text, font='微软雅黑', pt=14, color='#1A2B3C', bold=False,
                align='left', valign='middle', fill_hex=None, line_hex=None, line_pt=0.75,
                pad=(4, 2, 4, 2), line_spacing=None, latin_font=None, name='文本框', highlights=()):
    tb = slide.shapes.add_textbox(px(box[0]), px(box[1]), px(box[2]), px(box[3]))
    tb.name = name
    if fill_hex:
        tb.fill.solid(); tb.fill.fore_color.rgb = rgb(fill_hex)
    if line_hex:
        tb.line.color.rgb = rgb(line_hex); tb.line.width = Pt(line_pt)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = VALIGN_MAP[valign]
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [px(v) for v in pad]
    lines = str(text).split('\n')
    for idx, line_str in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = ALIGN_MAP[align]
        if line_spacing is not None:
            p.line_spacing = line_spacing
        # Split inline highlight spans if requested: list of (word, hex_color, is_bold)
        segs = [(line_str, color, bold)]
        for word, hcol, hbold in highlights:
            next_segs = []
            for s, sc, sb in segs:
                if word and word in s and sc == color:
                    parts = s.split(word)
                    for k, part in enumerate(parts):
                        if part: next_segs.append((part, sc, sb))
                        if k < len(parts) - 1: next_segs.append((word, hcol, hbold))
                else:
                    next_segs.append((s, sc, sb))
            segs = next_segs
        for seg_text, seg_col, seg_bold in segs:
            r = p.add_run()
            r.text = seg_text
            r.font.size = Pt(pt)
            r.font.bold = seg_bold
            r.font.color.rgb = rgb(seg_col)
            _set_ea_font(r, font, latin_font)
    return tb


def add_notes(slide, cues, sources):
    ns = slide.notes_slide
    tf = ns.notes_text_frame
    tf.text = '\n'.join(['讲者备注：', *cues, '', '来源：', *sources])


def draw_header(slide, hdr, chapter_label, page_title, title_kind='rubric', notice='', page_num=None):
    pal = hdr['pal']
    if hdr['headerBand']:
        x, y, w, h, fill = hdr['headerBand']
        add_rect(slide, [x, y, w, h], fill_hex=fill, name='页眉/底带')
    for blk in hdr['accentBlocks']:
        add_rect(slide, blk, fill_hex=pal['accent'], name='页眉/几何标识')
    if hdr['chapterBox'] and chapter_label:
        cs = hdr['chStyle']
        add_textbox(slide, hdr['chapterBox'], chapter_label, font=cs['font'], pt=cs['pt'],
                    color=pal['chapter'], bold=cs['bold'], align=cs['align'], valign='middle',
                    pad=(2, 0, 2, 0), name='页眉/章节')
    if hdr['dashRule']:
        add_rule(slide, *hdr['dashRule'], name='页眉/连接线')
    if hdr['titleBox'] and page_title:
        ts = hdr['tStyle']
        tname = '结论标题/页题' if title_kind == 'claim' else 'Title'
        add_textbox(slide, hdr['titleBox'], keep_units(page_title), font=ts['font'],
                    latin_font=ts.get('latinFont'), pt=hdr['titlePt'], color=pal['title'],
                    bold=ts['bold'], align=ts['align'], valign='middle', pad=(2, 0, 2, 0),
                    line_spacing=hdr['titleLineSpacing'], name=tname)
    if hdr['logoPlate']:
        lx, ly, lw, lh, lf, lb = hdr['logoPlate']
        add_rect(slide, [lx, ly, lw, lh], fill_hex=lf, line_hex=lb, line_pt=0.8, rounded=True, name='页眉/校标底板')
    lb = hdr['logoBox']
    pic = slide.shapes.add_picture(str(LOGO_FILE), px(lb[0]), px(lb[1]), width=px(lb[2]), height=px(lb[3]))
    pic.name = '页眉/校标'
    for r in hdr['dividerRules']:
        add_rule(slide, *r, name='页眉/分隔线')
    if hdr['footerRule']:
        add_rule(slide, *hdr['footerRule'], name='页脚/分隔线')
    if hdr['noticeBox'] and notice:
        add_textbox(slide, hdr['noticeBox'], notice, font='微软雅黑', pt=10.5, color=pal['footerText'],
                    align='left', valign='middle', pad=(0, 0, 0, 0), name='页脚/声明')
    if hdr['pageBox'] and page_num is not None:
        add_textbox(slide, hdr['pageBox'], f'{page_num:02d}', font='Times New Roman', pt=11.5,
                    color=pal['folio'], bold=True, align='right', valign='middle', pad=(0, 0, 0, 0), name='页脚/页码')
    return hdr['body']


def _set_cell_border(cell, side, color_hex=None, width_pt=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    tag = qn(f'a:ln{side}')
    old = tcPr.find(tag)
    if old is not None:
        tcPr.remove(old)
    ln = etree.SubElement(tcPr, tag)
    if not color_hex:
        etree.SubElement(ln, qn('a:noFill'))
    else:
        ln.set('w', str(int(round(width_pt * 12700))))
        sf = etree.SubElement(ln, qn('a:solidFill'))
        clr = etree.SubElement(sf, qn('a:srgbClr'))
        clr.set('val', color_hex.lstrip('#'))


def add_table(slide, box, col_weights, rows_data, style='three', font='宋体', latin='Times New Roman',
              pt=12.5, head_pt=12.5, align_cols=None, highlight_cells=(), row_heights=None, name='数据表'):
    n, m = len(rows_data), len(col_weights)
    sh = slide.shapes.add_table(n, m, px(box[0]), px(box[1]), px(box[2]), px(box[3]))
    sh.name = name
    tbl = sh.table
    tbl.first_row = False; tbl.horz_banding = False; tbl.vert_banding = False
    tot_w = sum(col_weights)
    for j, w in enumerate(col_weights):
        tbl.columns[j].width = px(box[2] * w / tot_w)
    h_weights = row_heights or [1.12] + [1.0] * (n - 1)
    tot_h = sum(h_weights)
    for i, hw in enumerate(h_weights):
        tbl.rows[i].height = px(box[3] * hw / tot_h)
    presets = {
        'three':  ('#FFFFFF', '#FFFFFF', '#F6F9FC', '#142536', '#162839', '#004EA2', '#142536', '#D5DFE8'),
        'tinted': ('#004EA2', '#FFFFFF', '#F2F7FC', '#FFFFFF', '#1A2C3E', '#B84C08', '#7CABC9', '#CBDCEB'),
        'warm':   ('#EFE5D3', '#FCF9F2', '#F5EFE2', '#183450', '#24303B', '#98401D', '#B6A280', '#DFD4C0'),
        'dark':   ('#123659', '#0A223B', '#0E2D4C', '#D4EAFF', '#EBF4FC', '#8FDDF6', '#33597D', '#214262'),
    }
    hbg, rbg, sbg, hfg, rfg, acc, rule_c, inner_c = presets[style]
    for i, row in enumerate(rows_data):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left, cell.margin_right = px(5), px(5)
            cell.margin_top, cell.margin_bottom = px(2), px(2)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(hbg if i == 0 else (sbg if i % 2 == 0 else rbg))
            if style == 'three':
                _set_cell_border(cell, 'L', None); _set_cell_border(cell, 'R', None)
                _set_cell_border(cell, 'T', rule_c if i == 0 else None, 1.4)
                _set_cell_border(cell, 'B', rule_c if i in (0, n - 1) else inner_c, 1.4 if i == n - 1 else (0.95 if i == 0 else 0.45))
            else:
                for side in ('L', 'R', 'T', 'B'):
                    _set_cell_border(cell, side, inner_c if side in ('L', 'R') else rule_c, 0.5 if side in ('L', 'R') else 0.75)
            p = cell.text_frame.paragraphs[0]
            p.alignment = ALIGN_MAP[(align_cols[j] if align_cols else ('center' if i == 0 else 'center'))]
            r = p.add_run()
            r.text = str(val)
            is_hi = (i, j) in highlight_cells
            r.font.size = Pt(head_pt if i == 0 else pt)
            r.font.bold = (i == 0) or is_hi
            r.font.color.rgb = rgb(hfg if i == 0 else (acc if is_hi else rfg))
            _set_ea_font(r, '微软雅黑' if i == 0 else font, latin)
    if style == 'three':
        x, y, w, h_box = box
        hdr_h = h_box * h_weights[0] / tot_h
        add_rule(slide, x, y, x + w, y, 1.5, rule_c, name='三线表/顶线')
        add_rule(slide, x, y + hdr_h, x + w, y + hdr_h, 0.9, rule_c, name='三线表/栏目线')
        add_rule(slide, x, y + h_box, x + w, y + h_box, 1.5, rule_c, name='三线表/底线')
    return sh


def add_omml_box(slide, box, omath_inner_xml, fallback_text='', pt=16.5, color='#12202E', fill_hex=None, line_hex=None, name='原生公式'):
    """Inject a real native PowerPoint OMML equation (<mc:AlternateContent><a14:m><m:oMath>...)."""
    tb = slide.shapes.add_textbox(px(box[0]), px(box[1]), px(box[2]), px(box[3]))
    tb.name = name
    if fill_hex:
        tb.fill.solid(); tb.fill.fore_color.rgb = rgb(fill_hex)
    if line_hex:
        tb.line.color.rgb = rgb(line_hex); tb.line.width = Pt(0.75)
    tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = px(6), px(6), px(2), px(2)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    sz = str(int(round(pt * 100)))
    cval = color.lstrip('#')
    esc_fb = fallback_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    omml_str = (
        '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
        '<mc:Choice Requires="a14"><a14:m><m:oMathPara><m:oMath>'
        f'{omath_inner_xml}'
        '</m:oMath></m:oMathPara></a14:m></mc:Choice>'
        f'<mc:Fallback><a:r><a:rPr lang="en-US" sz="{sz}"><a:solidFill><a:srgbClr val="{cval}"/></a:solidFill>'
        f'<a:latin typeface="Cambria Math"/></a:rPr><a:t>{esc_fb}</a:t></a:r></mc:Fallback>'
        '</mc:AlternateContent>'
    )
    m_el = etree.fromstring(omml_str)
    M_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
    A_NS = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    for mr in m_el.iter(M_NS + 'r'):
        rpr = etree.Element(A_NS + 'rPr', lang='en-US', sz=sz)
        sf = etree.SubElement(rpr, A_NS + 'solidFill')
        etree.SubElement(sf, A_NS + 'srgbClr', val=cval)
        etree.SubElement(rpr, A_NS + 'latin', typeface='Cambria Math')
        etree.SubElement(rpr, A_NS + 'ea', typeface='Cambria Math')
        mr.insert(0, rpr)
    p._p.append(m_el)
    return tb


def _inject_err_bars(ser_el, plus_vals=None, minus_vals=None, fixed_val=None, color_hex='#60768C', width_pt=0.95):
    C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    eb = etree.Element(C + 'errBars')
    insert_before = next((c for c in ser_el if c.tag in (C + 'xVal', C + 'cat', C + 'val', C + 'smooth')), None)
    if insert_before is not None:
        ser_el.insert(list(ser_el).index(insert_before), eb)
    else:
        ser_el.append(eb)
    etree.SubElement(eb, C + 'errDir', val='y')
    etree.SubElement(eb, C + 'errBarType', val='both')
    if plus_vals is not None:
        etree.SubElement(eb, C + 'errValType', val='cust')
        etree.SubElement(eb, C + 'noEndCap', val='0')
        for tag, arr in (('plus', plus_vals), ('minus', minus_vals if minus_vals is not None else plus_vals)):
            side = etree.SubElement(eb, C + tag)
            lit = etree.SubElement(side, C + 'numLit')
            etree.SubElement(lit, C + 'ptCount', val=str(len(arr)))
            for idx, v in enumerate(arr):
                pt_el = etree.SubElement(lit, C + 'pt', idx=str(idx))
                vel = etree.SubElement(pt_el, C + 'v')
                vel.text = str(v)
    else:
        etree.SubElement(eb, C + 'errValType', val='fixedVal')
        etree.SubElement(eb, C + 'noEndCap', val='0')
        etree.SubElement(eb, C + 'val', val=str(fixed_val))
    sp = etree.SubElement(eb, C + 'spPr')
    ln = etree.SubElement(sp, A + 'ln', w=str(int(round(width_pt * 12700))))
    sf = etree.SubElement(ln, A + 'solidFill')
    etree.SubElement(sf, A + 'srgbClr', val=color_hex.lstrip('#'))


def add_xy_chart(slide, box, series_list, x_cfg, y_cfg, title='', dark=False, legend=True, compact=False, name='原生曲线图'):
    """Native editable XY scatter chart with embedded xlsx workbook & optional c:errBars."""
    data = XyChartData()
    for s in series_list:
        ser = data.add_series(s['name'])
        for xv, yv in zip(s['x'], s['y']):
            ser.add_data_point(xv, yv)
    sh = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, px(box[0]), px(box[1]), px(box[2]), px(box[3]), data)
    sh.name = name
    ch = sh.chart
    ch.has_title = bool(title)
    if title:
        ch.chart_title.text_frame.text = title
        for r in ch.chart_title.text_frame.paragraphs[0].runs:
            r.font.size = Pt(10.5 if compact else 11.5); r.font.bold = True
            r.font.color.rgb = rgb('#EBF4FC' if dark else '#152739')
            _set_ea_font(r, '微软雅黑', 'Segoe UI')
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(8.5 if compact else 9.5)
        ch.legend.font.name = '微软雅黑'
        ch.legend.font.color.rgb = rgb('#D2E6F8' if dark else '#223548')

    bg_hex = '#0B2440' if dark else '#FFFFFF'
    ax_hex = '#7EA0BC' if dark else '#5C6F82'
    grid_hex = '#23425E' if dark else '#E3EAF1'
    tick_hex = '#D4E6F8' if dark else '#2B3E50'
    C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'

    if compact:
        pa = ch.plots[0]._element.getparent()
        lay = pa.find(C + 'layout')
        if lay is None:
            lay = etree.Element(C + 'layout')
            pa.insert(0, lay)
        for c in list(lay): lay.remove(c)
        ml = etree.SubElement(lay, C + 'manualLayout')
        etree.SubElement(ml, C + 'layoutTarget', val='inner')
        for k, v in (('xMode', 'edge'), ('yMode', 'edge'), ('x', '0.16'), ('y', '0.32'), ('w', '0.80'), ('h', '0.46')):
            etree.SubElement(ml, C + k, val=v)
        ch.legend.font.size = Pt(8.5)
    for elem in (ch._chartSpace, ch.plots[0]._element.getparent()):
        sp = elem.find(C + 'spPr')
        if sp is None: sp = etree.SubElement(elem, C + 'spPr')
        for c in list(sp): sp.remove(c)
        sf = etree.SubElement(sp, A + 'solidFill')
        etree.SubElement(sf, A + 'srgbClr', val=bg_hex.lstrip('#'))
        ln = etree.SubElement(sp, A + 'ln')
        etree.SubElement(ln, A + 'noFill')

    for ax, cfg in ((ch.category_axis, x_cfg), (ch.value_axis, y_cfg)):
        ax.minimum_scale, ax.maximum_scale, ax.major_unit = cfg['min'], cfg['max'], cfg['step']
        ax.tick_labels.number_format = cfg.get('fmt', '0')
        ax.tick_labels.font.size = Pt(9.5); ax.tick_labels.font.name = 'Times New Roman'
        ax.tick_labels.font.color.rgb = rgb(tick_hex)
        ax.format.line.color.rgb = rgb(ax_hex); ax.format.line.width = Pt(0.9)
        ax.has_major_gridlines = cfg.get('grid', False)
        if ax.has_major_gridlines:
            ax.major_gridlines.format.line.color.rgb = rgb(grid_hex)
            ax.major_gridlines.format.line.width = Pt(0.6)
        if cfg.get('label'):
            ax.has_title = True
            ax.axis_title.text_frame.text = cfg['label']
            for r in ax.axis_title.text_frame.paragraphs[0].runs:
                r.font.size = Pt(9.5); r.font.color.rgb = rgb(tick_hex); _set_ea_font(r, '微软雅黑', 'Times New Roman')

    for idx, s in enumerate(series_list):
        ser = ch.series[idx]
        ser.smooth = s.get('smooth', False)
        ser.format.line.color.rgb = rgb(s['color'])
        ser.format.line.width = Pt(s.get('width', 2.2))
        if s.get('dash'):
            ln_el = ser._element.find(f'.//{A}ln')
            if ln_el is not None: etree.SubElement(ln_el, A + 'prstDash', val=s['dash'])
        ser.marker.style = XL_MARKER_STYLE.CIRCLE if s.get('marker', True) else XL_MARKER_STYLE.NONE
        if s.get('marker', True):
            ser.marker.size = s.get('msize', 5)
            ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(s['color'])
            ser.marker.format.line.color.rgb = rgb(bg_hex)
        if s.get('err') is not None:
            _inject_err_bars(ser._element, plus_vals=s['err'], color_hex=s.get('errColor', s['color']), width_pt=0.85)
        elif s.get('fixedErr') is not None:
            _inject_err_bars(ser._element, fixed_val=s['fixedErr'], color_hex=s.get('errColor', s['color']), width_pt=0.85)
    return sh
