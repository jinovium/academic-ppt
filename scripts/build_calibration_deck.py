"""Single reproducible generator for the 11-slide pure-white (#FFFFFF) multi-composition PPTX.
Preserves authentic HEU bookends (Slides 1 & 11) via template.py endpoints/restore.
Fixes header='heu-reference' and pure white '#FFFFFF' across all 9 body slides (Slides 2–10)
to showcase 9 genuinely distinct spatial skeletons, including a same-source pair (Slides 2 & 3).
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration_slides_a import (
    build_condition_matrix_slide, build_hero_figure_slide,
    build_paired_comparison_slide, build_temporal_linked_slide,
)
from calibration_slides_b import (
    build_center_callout_slide, build_derivation_ladder_slide,
    build_literature_matrix_slide, build_roadmap_swimlane_slide,
    build_validation_stack_slide,
)
import template as tpl

ROOT = Path(__file__).resolve().parents[1]
BOOKENDS = ROOT / 'assets' / 'heu-bookends.pptx'
COVER_FIELDS = {
    '15': ['学术白底构图校准'],
    '16': ['哈尔滨工程大学'],
    '13': ['类型', '：', '构图库'],
    '14': ['说明：', '排版示例（非科研）'],
}


def move_slide_to_end(prs, slide_index):
    sld_list = prs.slides._sldIdLst
    el = sld_list[slide_index]
    sld_list.remove(el)
    sld_list.append(el)


def update_cover_fields(cover_slide, fields):
    a_t = '{http://schemas.openxmlformats.org/drawingml/2006/main}t'
    for sh in cover_slide.shapes:
        cnv = sh._element.xpath('.//*[local-name()="cNvPr"]')
        if not cnv or cnv[0].get('id') not in fields:
            continue
        sid = cnv[0].get('id')
        t_nodes, runs = list(sh._element.iter(a_t)), fields[sid]
        if len(t_nodes) != len(runs):
            raise ValueError(f'Cover field {sid} run count mismatch: {len(t_nodes)} vs {len(runs)}')
        for node, text in zip(t_nodes, runs):
            node.text = text


def build_deck(output_pptx: Path, fields_json: Path, fig_dir: Path, font: str = None):
    output_pptx, fields_json, fig_dir = output_pptx.resolve(), fields_json.resolve(), fig_dir.resolve()
    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    fields_json.parent.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    import calibration_assets as ca  # Only the synthetic calibration library requires plotting.
    font_info = ca.configure_cjk_font(preferred=font)
    print(f'FONT_CHECK: selected={font_info["selectedFont"]} ({font_info["fontPath"]}), '
          f'checked={font_info["checkedChars"]} chars, missing={len(font_info["missingChars"])}')
    ds = ca.compute_dataset()
    panels = ca.render_moment_panels(fig_dir)
    pair_figs = ca.render_paired_fields(fig_dir)
    fig_center = ca.render_system_center(fig_dir)
    fig_geom = ca.render_geometry_figure(fig_dir)
    fig_mech = ca.render_mechanism_figure(fig_dir)

    prs = Presentation(str(BOOKENDS))
    update_cover_fields(prs.slides[0], COVER_FIELDS)
    prs.slides[0].notes_slide.notes_text_frame.text = '讲者备注：\n建议用时：15 秒。原生学校封面页，说明本稿为统一白底九类正文空间构图校准库。\n\n来源：\nassets/heu-bookends.pptx'
    prs.slides[1].notes_slide.notes_text_frame.text = '讲者备注：\n建议用时：15 秒。原生学校结束页。\n\n来源：\nassets/heu-bookends.pptx'

    # 9 distinct pure-white (#FFFFFF) body compositions under fixed 'heu-reference' header
    build_condition_matrix_slide(prs, 2, ds, panels)   # 01 多工况矩阵 [Same-Source Pair A]
    build_temporal_linked_slide(prs, 3, ds, panels)    # 02 时序联动   [Same-Source Pair B]
    build_hero_figure_slide(prs, 4, ds, fig_mech)      # 03 主图统领
    build_paired_comparison_slide(prs, 5, ds, pair_figs)  # 04 双方案逐项对照
    build_derivation_ladder_slide(prs, 6, fig_geom)    # 05 公式推导阶梯
    build_center_callout_slide(prs, 7, fig_center)     # 06 中心示意展开
    build_literature_matrix_slide(prs, 8)              # 07 文献证据矩阵
    build_validation_stack_slide(prs, 9, ds)           # 08 验证纵向对齐
    build_roadmap_swimlane_slide(prs, 10)              # 09 技术路线泳道
    move_slide_to_end(prs, 1)                          # Slide 11: Native HEU closing slide

    fields_json.write_text(json.dumps(COVER_FIELDS, ensure_ascii=False, indent=2), encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmpd:
        draft = Path(tmpd) / 'draft.pptx'
        prs.save(str(draft))
        if output_pptx.exists():
            output_pptx.unlink()
        report = tpl.endpoints(draft, COVER_FIELDS, out=output_pptx)
    print(f'GENERATED: {output_pptx} ({report["pages"]} slides, matchedBookends={report["matchedBookends"]})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'out' / 'white-compositions-demo.pptx')
    parser.add_argument('--fields', type=Path, default=ROOT / 'out' / 'calibration-fields.json')
    parser.add_argument('--fig-dir', type=Path, default=ROOT / 'out' / 'figs')
    parser.add_argument('--font', default=None, help='显式指定中文绘图字体名称或 .ttf/.otf/.ttc 文件路径')
    args = parser.parse_args()
    build_deck(args.output, args.fields, args.fig_dir, font=args.font)


if __name__ == '__main__':
    main()
