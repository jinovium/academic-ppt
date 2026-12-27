"""Compose pure-white gallery overview & same-source composition comparison sheets from PowerPoint renders."""
import argparse
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BODY_LABELS = [
    ('p002.png', '01 多工况矩阵 · condition-matrix（P02，同源对照 A）'),
    ('p003.png', '02 时序联动 · temporal-linked（P03，同源对照 B）'),
    ('p004.png', '03 主图统领 · hero-figure（P04）'),
    ('p005.png', '04 双方案逐项对照 · paired-comparison（P05）'),
    ('p006.png', '05 公式推导阶梯 · derivation-ladder（P06）'),
    ('p007.png', '06 中心示意展开 · center-callout（P07）'),
    ('p008.png', '07 文献证据矩阵 · literature-matrix（P08）'),
    ('p009.png', '08 验证纵向对齐 · validation-stack（P09）'),
    ('p010.png', '09 技术路线泳道 · roadmap-swimlane（P10）'),
]


def _load_font(size: int, bold: bool = False):
    candidates = ['C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc',
                  'C:/Windows/Fonts/simhei.ttf']
    for fp in candidates:
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def build_pairs(before: Path, after: Path, dest: Path, pages):
    """Stack original full slides at 1:1, labelling only the margins outside them."""
    dest.mkdir(parents=True,exist_ok=True)
    for n in pages:
        filename = f'p{n:03}.png'
        with Image.open(before/filename) as old, Image.open(after/filename) as new:
            if old.size != new.size:
                raise ValueError(f'P{n:02} 两次导出尺寸不一致，不能作等尺寸对照')
            w,h = old.size
            band = max(36, w//32)
            pair = Image.new('RGB',(w,2*(h+band)),'white')
            draw = ImageDraw.Draw(pair)
            for i, (label, image) in enumerate([('回修前',old),('回修后',new)]):
                y = i*(h+band)
                draw.rectangle((0,y,w,y+band-1),fill='#EBF0F6')
                draw.text((w//48,y+band//2),f'P{n:02}    {label}     /     {w} × {h}',
                          font=_load_font(band//2,True),fill='#123E6E',anchor='lm')
                pair.paste(image.convert('RGB'),(0,y+band))
            pair.save(dest/f'P{n:02}.png')


def build_sheets(render_dir: Path, gallery_dir: Path):
    gallery_dir.mkdir(parents=True, exist_ok=True)
    pages = gallery_dir/'pages'
    pages.mkdir(exist_ok=True)
    for filename,_ in BODY_LABELS:
        if (render_dir/filename).resolve() != (pages/filename).resolve():
            shutil.copyfile(render_dir/filename,pages/filename)
    f_head = _load_font(28, True)
    f_sub = _load_font(18, False)
    f_lbl = _load_font(18, True)

    # 1. Same-source spatial composition comparison (Slide 2 vs Slide 3)
    tw, th = 1040, 585
    pad, gap = 36, 36
    cw, ch = pad * 2 + tw * 2 + gap, 126 + th + 64
    cmp_im = Image.new('RGB', (cw, ch), (255, 255, 255))
    dr = ImageDraw.Draw(cmp_im)
    dr.text((pad, 24), '同源证据的两种纯白空间构图对照（固定同一学校页眉与 #FFFFFF 白底）', fill=(18, 36, 54), font=f_head)
    dr.text((pad, 64), '共享完全相同的解析压力场图组、测点/合力双曲线（含合成误差棒）、三线定量表、条件与分析，仅改变空间骨架与阅读路径',
            fill=(72, 92, 112), font=f_sub)
    for idx, (fname, label) in enumerate(BODY_LABELS[:2]):
        x = pad + idx * (tw + gap)
        y = 106
        dr.text((x, y), label, fill=(0, 78, 162), font=f_lbl)
        sl = Image.open(render_dir / fname).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)
        cmp_im.paste(sl, (x, y + 30))
        dr.rectangle([x, y + 30, x + tw - 1, y + 30 + th - 1], outline=(200, 212, 224), width=2)
    cmp_path = gallery_dir / 'same-content-compositions.png'
    cmp_im.save(cmp_path, optimize=True)

    # 2. Full 9-composition pure-white overview + preserved native school bookends
    cell_w, cell_h = 720, 405
    gx, gy = 32, 56
    ov_w = pad * 2 + cell_w * 3 + gx * 2
    ov_h = 118 + (cell_h + gy) * 4 + 16
    ov = Image.new('RGB', (ov_w, ov_h), (255, 255, 255))
    do = ImageDraw.Draw(ov)
    do.text((pad, 22), '统一纯白底（#FFFFFF）与固定学校页眉下的 9 类正文空间构图库（附原生首尾页）', fill=(18, 36, 54), font=f_head)
    do.text((pad, 62), 'P02–P03 共用一组数据。P04 对照场图与剖面，P06 关联公式和几何，P08 逐行检查证据缺口，P10 标明跨任务输入。',
            fill=(72, 92, 112), font=f_sub)
    for idx, (fname, label) in enumerate(BODY_LABELS):
        r, c = divmod(idx, 3)
        x = pad + c * (cell_w + gx)
        y = 106 + r * (cell_h + gy)
        do.text((x, y), label, fill=(0, 78, 162), font=f_lbl)
        sl = Image.open(render_dir / fname).convert('RGB').resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        ov.paste(sl, (x, y + 28))
        do.rectangle([x, y + 28, x + cell_w - 1, y + 28 + cell_h - 1], outline=(204, 215, 226), width=2)
    # Row 4: Native Cover (P01), Native Closing (P11), and deck summary card
    y4 = 106 + 3 * (cell_h + gy)
    for c, (fname, label) in enumerate([('p001.png', '原生学校封面页（P01 · 字段替换零框外误差）'),
                                         ('p011.png', '原生学校结束页（P11 · 原对象保真保留）')]):
        x = pad + c * (cell_w + gx)
        do.text((x, y4), label, fill=(36, 56, 76), font=f_lbl)
        sl = Image.open(render_dir / fname).convert('RGB').resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        ov.paste(sl, (x, y4 + 28))
        do.rectangle([x, y4 + 28, x + cell_w - 1, y4 + 28 + cell_h - 1], outline=(204, 215, 226), width=2)
    x_note = pad + 2 * (cell_w + gx)
    do.text((x_note, y4), '统一规范与可编辑性说明', fill=(0, 78, 162), font=f_lbl)
    do.line([(x_note, y4 + 30), (x_note + cell_w, y4 + 30)], fill=(0, 78, 162), width=3)
    notes = [
        '• 统一项：原生首尾页 + 全部正文纯白 #FFFFFF',
        '• 无整页深色、米色暖底、彩色侧栏或有色卡片底',
        '• 固定同一正式页眉（heu-reference）与单行短页题',
        '• 校蓝 #004EA2 克制用于标题、细线、序号与图线',
        '• 科学云图、压差场与色标完整保留真实数据颜色',
        '• 原生 XY 曲线（含工作簿与误差棒）、OMML 公式与细线表均可编辑',
    ]
    for k, line in enumerate(notes):
        do.text((x_note + 6, y4 + 54 + k * 54), line, fill=(28, 46, 64), font=f_sub)
    ov_path = gallery_dir / 'white-compositions.png'
    ov.save(ov_path, optimize=True)
    shutil.copyfile(ov_path, gallery_dir / 'calibration-overview.png')
    print(f'GALLERY_OK: {ov_path.name}, {cmp_path.name}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--renders', type=Path, required=True)
    ap.add_argument('--gallery', type=Path, required=True)
    ap.add_argument('--before',type=Path,help='同一软件、同一尺寸导出的回修前 PNG 目录')
    ap.add_argument('--pairs',type=Path,help='可选，完整单页对照的独立输出目录')
    a = ap.parse_args()
    if bool(a.before) != bool(a.pairs):
        ap.error('--before 和 --pairs 需同时提供')
    if a.before:
        build_pairs(a.before,a.renders,a.pairs,[4,6,10,8,7])
    build_sheets(a.renders, a.gallery)
