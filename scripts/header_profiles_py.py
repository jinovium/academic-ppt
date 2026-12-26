"""Python 1:1 mirror of scripts/header-profiles.mjs for two-stage joint header fitting."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
HEADER_SPEC = json.loads((ASSETS / 'header-profiles.json').read_text('utf-8'))
LOGO_FILE = ASSETS / HEADER_SPEC['logoAsset']['file']

_GLUE_CLOSE = set('，。、；：）】》」』？！,.!?;:)')
_ASCII_TOKEN = re.compile(r'[A-Za-z0-9._/%+\-\u00a0]')


class HeaderFitError(ValueError):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.code = 'HEADER_FIT_OVERFLOW'
        self.details = details or {}


def char_width_px(ch, pt):
    if ch in " .,:;'!":
        k = 0.36
    elif ch in 'iIl1|()[]':
        k = 0.46
    elif ch in 'MW%—–':
        k = 0.96
    elif ' ' <= ch <= '~':
        k = 0.65
    else:
        k = 1.06
    return k * pt * 4.0 / 3.0


def estimate_width(text, pt):
    return sum(char_width_px(ch, pt) for ch in str(text or ''))


def _tokenize(text):
    tokens, buf = [], ''
    for ch in str(text or ''):
        if ch == '\n':
            if buf:
                tokens.append(buf); buf = ''
            tokens.append('\n')
            continue
        if _ASCII_TOKEN.match(ch):
            buf += ch
            continue
        if buf:
            tokens.append(buf); buf = ''
        if ch in _GLUE_CLOSE and tokens and tokens[-1] != '\n':
            tokens[-1] += ch
        else:
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    return tokens


def measure_wrapped(text, box_width_px, pt, line_spacing=1.12, pad_x=6, pad_y=4):
    s = str(text or '').strip()
    if not s:
        return {'lines': [], 'lineCount': 0, 'maxLineWidth': 0.0, 'totalHeight': 0.0}
    avail = max(10.0, box_width_px - pad_x)
    lines, cur, cur_w = [], '', 0.0
    for tok in _tokenize(s):
        if tok == '\n':
            lines.append((cur, cur_w)); cur, cur_w = '', 0.0
            continue
        tw = estimate_width(tok, pt)
        if cur and cur_w + tw > avail:
            lines.append((cur.rstrip(), cur_w))
            nxt = tok.lstrip()
            cur, cur_w = nxt, estimate_width(nxt, pt)
        else:
            cur += tok; cur_w += tw
    if cur:
        lines.append((cur.rstrip(), cur_w))
    lc = len(lines)
    max_w = max((w for _, w in lines), default=0.0)
    tot_h = lc * (pt * 4.0 / 3.0) * (line_spacing if lc > 1 else 1.08) + pad_y
    return {'lines': [t for t, _ in lines], 'lineCount': lc, 'maxLineWidth': max_w, 'totalHeight': tot_h}


def _pt_steps(high, low, step=0.5):
    out, p = [], float(high)
    while p >= low - 1e-6:
        out.append(round(p, 2))
        p = round(p - step, 2)
    return out


def _fit_chapter(spec, chapter_label, two_line, compact_two_line=False):
    ch = spec['chapterLabel']
    hbox = ch.get('twoLineHeight', ch['height']) if two_line else ch['height']
    if not chapter_label:
        return {'fits': True, 'width': 0, 'height': hbox, 'pt': ch['pt'], 'lines': 0, 'wrapped': []}
    min_pt = ch.get('minPt', ch['pt'])
    if 'connectorDash' not in spec:
        for pt in _pt_steps(ch['pt'], min_pt):
            m = measure_wrapped(chapter_label, ch['width'], pt, 1.08, 4, 2)
            if m['lineCount'] <= ch.get('maxLines', 1) and m['totalHeight'] <= hbox + 1:
                return {'fits': True, 'width': ch['width'], 'height': hbox, 'pt': pt, 'lines': m['lineCount'], 'wrapped': m['lines']}
        last = measure_wrapped(chapter_label, ch['width'], min_pt, 1.08, 4, 2)
        return {'fits': False, 'width': ch['width'], 'height': hbox, 'pt': min_pt, 'lines': last['lineCount'], 'wrapped': last['lines']}
    if not compact_two_line:
        for pt in _pt_steps(ch['pt'], min_pt):
            m = measure_wrapped(chapter_label, ch['maxWidth'], pt, 1.08, 8, 2)
            if m['lineCount'] == 1 and m['totalHeight'] <= hbox + 1:
                w = min(ch['maxWidth'], max(ch['minWidth'], math.ceil(m['maxLineWidth'] + 10)))
                return {'fits': True, 'width': w, 'height': hbox, 'pt': pt, 'lines': 1, 'wrapped': m['lines']}
        last = measure_wrapped(chapter_label, ch['maxWidth'], min_pt, 1.08, 8, 2)
        return {'fits': False, 'width': ch['maxWidth'], 'height': hbox, 'pt': min_pt, 'lines': last['lineCount'], 'wrapped': last['lines']}
    cw, max_l, ls = ch.get('twoLineWidth', 176), ch.get('twoLineMaxLines', 2), ch.get('lineSpacing', 1.08)
    for pt in _pt_steps(min(ch['pt'], 19.5), min_pt):
        m = measure_wrapped(chapter_label, cw, pt, ls, 6, 2)
        if m['lineCount'] <= max_l and m['totalHeight'] <= hbox + 1:
            return {'fits': True, 'width': max(ch['minWidth'], math.ceil(m['maxLineWidth'] + 10)), 'height': hbox, 'pt': pt, 'lines': m['lineCount'], 'wrapped': m['lines']}
    last = measure_wrapped(chapter_label, cw, min_pt, ls, 6, 2)
    return {'fits': False, 'width': cw, 'height': hbox, 'pt': min_pt, 'lines': last['lineCount'], 'wrapped': last['lines']}


def _fit_title(pt_cfg, page_title, avail_w, two_line):
    max_l = pt_cfg.get('maxLines', 2) if two_line else 1
    hbox = pt_cfg['heightTwoLine'] if two_line else pt_cfg['heightSingle']
    high = pt_cfg['twoLinePt'] if two_line else pt_cfg['singlePt']
    low = pt_cfg['minPt'] if two_line else pt_cfg.get('singleMinPt', pt_cfg['singlePt'])
    ls = pt_cfg.get('lineSpacing', 1.12)
    for pt in _pt_steps(high, low):
        m = measure_wrapped(page_title, avail_w, pt, ls, 6, 4)
        if m['lineCount'] <= max_l and m['totalHeight'] <= hbox + 1:
            return {'fits': True, 'pt': pt, 'lines': m['lineCount'], 'height': m['totalHeight'], 'wrapped': m['lines']}
    last = measure_wrapped(page_title, avail_w, low, ls, 6, 4)
    return {'fits': False, 'pt': low, 'lines': last['lineCount'], 'height': last['totalHeight'], 'wrapped': last['lines']}


def _build_resolved(spec, tone, two, has_footer, ch_fit, t_fit, dash_w, title_left, title_avail):
    pal, ch_cfg, pt_cfg = spec['tones'][tone], spec['chapterLabel'], spec['pageTitle']
    div_y = spec['divider']['yTwoLine'] if two else spec['divider']['ySingle']
    logo_box = spec['logo']['twoLine'] if two else spec['logo']['single']
    accents = spec['accentBlocks']['twoLine'] if two else spec['accentBlocks']['single']
    dg = spec['margins'].get('dashGap', 12)
    ch_box, dash_rule = None, None
    if 'connectorDash' in spec:
        if ch_fit['lines'] > 0:
            ch_box = [ch_cfg['left'], ch_cfg['top'], ch_fit['width'], ch_fit['height']]
            dx = ch_box[0] + ch_box[2] + dg
            dy = spec['connectorDash']['yTwoLine'] if two else spec['connectorDash']['ySingle']
            dash_rule = [dx, dy, dx + dash_w, dy, spec['connectorDash']['weight'], pal['dash']]
    elif ch_fit['lines'] > 0:
        ch_top = ch_cfg.get('twoLineTop', ch_cfg['top']) if two else ch_cfg['top']
        ch_box = [ch_cfg['left'], ch_top, ch_cfg['width'], ch_cfg['height']]
    title_box = [title_left, pt_cfg['topTwoLine'] if two else pt_cfg['topSingle'],
                 title_avail, pt_cfg['heightTwoLine'] if two else pt_cfg['heightSingle']]
    logo_gap_px = logo_box[0] - (title_box[0] + title_box[2])
    if logo_gap_px < spec['margins'].get('logoGap', 20) - 0.5:
        raise HeaderFitError(f'页眉主题与校标安全距不足 ({logo_gap_px:.1f} px)', {'profileId': spec['id'], 'logoGapPx': logo_gap_px})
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
    if body[1] < div_y + 10:
        raise HeaderFitError('正文起点与页眉分隔线间距不足', {'profileId': spec['id'], 'divY': div_y, 'bodyTop': body[1]})
    lp = pal.get('logoPlate')
    logo_plate = [logo_box[0]-lp['padX'], logo_box[1]-lp['padY'], logo_box[2]+2*lp['padX'], logo_box[3]+2*lp['padY'], lp['fill'], lp['border']] if lp else None
    return {
        'id': spec['id'], 'name': spec['name'], 'tone': tone, 'variant': 'twoLine' if two else 'single',
        'pal': pal, 'headerBand': [0, 0, 1280, div_y + 2, pal['headerFill']] if pal.get('headerFill') else None,
        'accentBlocks': accents, 'chapterBox': ch_box, 'chapterPt': ch_fit['pt'],
        'chapterLineSpacing': ch_cfg.get('lineSpacing', 1.08) if ch_fit['lines'] > 1 else None,
        'dashRule': dash_rule, 'titleBox': title_box, 'titlePt': t_fit['pt'],
        'titleLineSpacing': pt_cfg['lineSpacing'] if two else None, 'chStyle': {**ch_cfg, 'pt': ch_fit['pt']}, 'tStyle': pt_cfg,
        'logoBox': logo_box, 'logoPlate': logo_plate, 'dividerY': div_y, 'dividerRules': div_rules,
        'footerRule': [spec['margins']['bodySide'], spec['footer']['ruleY'], 1280 - spec['margins']['right'], spec['footer']['ruleY'], spec['footer']['ruleWeight'], pal['footerRule']] if has_footer else None,
        'noticeBox': spec['footer']['notice'] if has_footer else None,
        'pageBox': spec['footer']['page'] if has_footer else None, 'body': body,
        'fallbackFrom': None, 'fallbackReason': None,
        'fit': {'chapterLines': ch_fit['lines'], 'titleLines': t_fit['lines'], 'chapterPt': ch_fit['pt'],
                'titlePt': t_fit['pt'], 'logoGapPx': logo_gap_px, 'chapterWrapped': ch_fit['wrapped'], 'titleWrapped': t_fit['wrapped']},
    }


def resolve_header(profile_id, chapter_label='', page_title='', tone='light', variant='auto', has_footer=True, overflow_policy='fallback'):
    spec = HEADER_SPEC['profiles'][profile_id]
    if tone not in spec['tones']:
        raise ValueError(f'页眉方案 {profile_id} 不支持配色模式 {tone}')
    ch_cfg, pt_cfg = spec['chapterLabel'], spec['pageTitle']
    logo_gap, dg = spec['margins'].get('logoGap', 22), spec['margins'].get('dashGap', 12)
    title_right = spec['logo']['single'][0] - logo_gap
    cands = []
    if 'connectorDash' in spec:
        cd = spec['connectorDash']
        if variant != 'twoLine':
            cands += [(False, cd['normalWidth'], False), (False, cd['compactWidth'], False)]
        if variant != 'single':
            cands += [(True, cd['compactWidth'], False), (True, cd['compactWidth'], True)]
    else:
        if variant != 'twoLine': cands.append((False, 0, False))
        if variant != 'single': cands.append((True, 0, False))
    last = {}
    for two, dash_w, comp_ch in cands:
        ch_fit = _fit_chapter(spec, chapter_label, two, comp_ch)
        if 'connectorDash' in spec:
            t_left = (ch_cfg['left'] + ch_fit['width'] + dg + dash_w + dg) if ch_fit['lines'] > 0 else ch_cfg['left']
            t_avail = title_right - t_left
        else:
            t_left, t_avail = pt_cfg['left'], pt_cfg.get('width', title_right - pt_cfg['left'])
        if t_avail < 160:
            last = {'chFit': ch_fit, 'titleAvail': t_avail}
            continue
        t_fit = _fit_title(pt_cfg, page_title, t_avail, two)
        last = {'two': two, 'chFit': ch_fit, 'tFit': t_fit, 'titleAvail': t_avail}
        if ch_fit['fits'] and t_fit['fits']:
            return _build_resolved(spec, tone, two, has_footer, ch_fit, t_fit, dash_w, t_left, t_avail)
    fb = spec.get('fallbackProfile')
    if overflow_policy == 'fallback' and fb and variant == 'auto':
        alt = resolve_header(fb, chapter_label=chapter_label, page_title=page_title, tone=tone,
                             variant='auto', has_footer=has_footer, overflow_policy='error')
        alt['fallbackFrom'] = spec['id']
        alt['fallbackReason'] = f"{spec['id']} 在上限 {pt_cfg.get('maxLines', 2)} 行与下限 {pt_cfg['minPt']} pt 下无法容纳，已切换兼容方案 {alt['id']}"
        return alt
    raise HeaderFitError(
        f"页眉方案 {spec['id']} 适配失败：章名预计 {last.get('chFit', {}).get('lines', '?')} 行、"
        f"题名预计 {last.get('tFit', {}).get('lines', '?')} 行（上限 {pt_cfg.get('maxLines', 2)} 行，"
        f"可用宽 {round(last.get('titleAvail', 0))} px，下限 {pt_cfg['minPt']} pt），拒绝静默溢出",
        {'profileId': spec['id'], 'chapterLabel': chapter_label, 'pageTitle': page_title, **last},
    )
