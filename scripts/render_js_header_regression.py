"""Verify JS/Python header parity and materialize verbatim JS createDesign() layouts to PPTX."""
import argparse
import json
import sys
from pathlib import Path
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration_ppt_helpers as h
from header_profiles_py import HeaderFitError, resolve_header

ROOT = Path(__file__).resolve().parents[1]


def verify_python_parity(cases):
    """Assert Python resolve_header() matches JS resolveHeader() 1:1 on all cases and overflow errors."""
    for c in cases:
        py = resolve_header(c['reqHeader'], chapter_label=c['chapter'], page_title=c['title'], tone=c['tone'])
        js = c['resolved']
        for key in ('id', 'variant', 'tone', 'chapterBox', 'chapterPt', 'titleBox', 'titlePt', 'dividerY', 'fallbackFrom'):
            assert py[key] == js[key], f"{c['tag']} parity mismatch on {key}: py={py[key]} vs js={js[key]}"
        assert py['body'] == js['bodyArea'], f"{c['tag']} body mismatch: {py['body']} vs {js['bodyArea']}"
        assert py['fit']['chapterLines'] == js['fit']['chapterLines']
        assert py['fit']['titleLines'] == js['fit']['titleLines']
    # Verify Python also refuses silent 3-line overflow
    stress = next(c['title'] for c in cases if c['tag'] == 'S4_ref_66_fallback')
    for prof, ti in (('heu-reference', stress), ('formal-academic', stress + '并补充三维端效应与气垫可压缩性多尺度误差分解及全工况外推敏感性定量评估')):
        try:
            resolve_header(prof, chapter_label='关键技术与创新点', page_title=ti, overflow_policy='error')
        except HeaderFitError:
            continue
        raise AssertionError(f'Python resolve_header({prof}) failed to reject 3-line overflow')
    print(f'JS/PYTHON PARITY PASSED across all {len(cases)} boundary cases + overflow refusals')


def materialize_js_spec(spec_path: Path, out_pptx: Path):
    spec = json.loads(spec_path.read_text('utf-8'))
    cases = spec['cases']
    verify_python_parity(cases)
    prs = Presentation()
    prs.slide_width, prs.slide_height = h.px(1280), h.px(720)
    blank = prs.slide_layouts[6]
    for idx, c in enumerate(cases, 1):
        slide = prs.slides.add_slide(blank)
        h.set_slide_bg(slide, c['paper'])
        dark = c['tone'] == 'dark'
        # Draw verbatim shapes emitted by JS createDesign()
        for sh in c['layoutShapes']:
            pos = sh['position']
            box = [pos['left'], pos['top'], pos['width'], pos['height']]
            if sh['geometry'] == 'line':
                ln = sh['line']
                h.add_rule(slide, box[0], box[1], box[0] + box[2], box[1] + box[3], ln['width'], ln['fill'], name=sh['name'])
            else:
                ln = sh.get('line', {})
                lhex = ln.get('fill') if ln.get('fill') not in (None, 'none') else None
                h.add_rect(slide, box, fill_hex=sh['fill'], line_hex=lhex, line_pt=ln.get('width', 0.8),
                           rounded=(sh['geometry'] == 'roundRect'), name=sh['name'])
        for img in c['layoutImages']:
            pos = img['position']
            pic = slide.shapes.add_picture(str(h.LOGO_FILE), h.px(pos['left']), h.px(pos['top']),
                                           width=h.px(pos['width']), height=h.px(pos['height']))
            pic.name = img['name']
        for fl in c['filledSlots']:
            pos, st = fl['position'], fl['style']
            pt = float(str(st['fontSize']).replace('pt', ''))
            h.add_textbox(slide, [pos['left'], pos['top'], pos['width'], pos['height']], fl['text'],
                          font=st['typeface'], pt=pt, color=st['color'], bold=st.get('bold', False),
                          align=st.get('alignment', 'left'), valign=st.get('verticalAlignment', 'middle'),
                          pad=(2, 0, 2, 0), line_spacing=st.get('lineSpacing'), name=fl['name'])
        if c.get('pageSlot'):
            ps, st = c['pageSlot']['position'], c['pageSlot']['style']
            pt = float(str(st['fontSize']).replace('pt', ''))
            h.add_textbox(slide, [ps['left'], ps['top'], ps['width'], ps['height']], f'{idx:02d}',
                          font=st['typeface'], pt=pt, color=st['color'], bold=st.get('bold', False),
                          align='right', valign='middle', pad=(0, 0, 0, 0), name='页码')
        # Visualize returned areas.body & exact JS fit telemetry inside body area
        b = c['body']
        res = c['resolved']
        h.add_rect(slide, [b['left'], b['top'], b['width'], b['height']],
                   fill_hex='#0E2744' if dark else '#F6F9FC', line_hex='#355A7E' if dark else '#9BB4CC',
                   line_pt=1.0, name='正文可用区边界')
        info = (
            f"测试用例：{c['tag']}   |   请求方案：{c['reqHeader']}  →  实际生效：{res['id']} ({res['variant']})\n"
            f"兼容回退：{res['fallbackReason'] or '无（原方案直接适配通过）'}\n"
            f"章节适配：{res['fit']['chapterLines']} 行 @ {res['chapterPt']} pt，框 {res['chapterBox']}\n"
            f"题名适配：{res['fit']['titleLines']} 行 @ {res['titlePt']} pt，框 {res['titleBox']}，校标安全距 {res['fit']['logoGapPx']:.1f} px\n"
            f"正文可用区 areas.body：[{b['left']}, {b['top']}, {b['width']}, {b['height']}]（分隔线 y = {res['dividerY']}，间距 {b['top'] - res['dividerY']} px）\n"
            f"预期分行预览：\n  章名：{' / '.join(res['fit']['chapterWrapped'])}\n  题名：{' / '.join(res['fit']['titleWrapped'])}"
        )
        h.add_textbox(slide, [b['left'] + 24, b['top'] + 24, b['width'] - 48, b['height'] - 48], info,
                      font='微软雅黑', pt=14, color='#EBF4FC' if dark else '#1A2D40', valign='top',
                      pad=(8, 8, 8, 8), line_spacing=1.35, name='适配信息')
    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print('MATERIALIZED_JS_PPTX:', out_pptx)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--spec', type=Path, required=True)
    ap.add_argument('--output', type=Path, default=ROOT / 'out' / 'js-header-regression.pptx')
    args = ap.parse_args()
    materialize_js_spec(args.spec, args.output)


if __name__ == '__main__':
    main()
