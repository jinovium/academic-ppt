"""Make anonymous analytic source material for an academic page-planning exercise.

No layout IDs or slides are generated here. All PNGs are plotted from the
plate geometry or the analytic model in calibration_assets.py.
"""
import argparse
import csv
from pathlib import Path

import calibration_assets as ca
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

INK, BLUE, TEAL = '#172B42', ca.CASES['A']['color'], ca.CASES['B']['color']
GREY, RULE = '#50657B', '#B2C2D0'
CMAP = 'viridis'
TICKS = [0, 20, 40, 60, 80, 100]


def canvas(w, h):
    return plt.figure(figsize=(w / 72, h / 72), dpi=72, facecolor='white')


def axes(fig, x, y, w, h):
    width, height = fig.get_size_inches() * 72
    return fig.add_axes([x / width, y / height, w / width, h / height])


def label(ax, x, y, text, size=16, color=INK, **kwargs):
    ax.text(x, y, text, fontsize=size, color=color, ha=kwargs.pop('ha', 'center'),
            va='center', **kwargs)


def line(ax, xs, ys, color=RULE, width=1, style='-'):
    ax.plot(xs, ys, linestyle=style, lw=width, color=color, solid_capstyle='butt')


def arrow(ax, start, end, color=GREY, style='<->', width=1.1, size=12):
    ax.annotate('', xy=end, xytext=start, arrowprops=dict(
        arrowstyle=style, color=color, lw=width, mutation_scale=size,
        shrinkA=0, shrinkB=0))


def geometry(dest):
    fig = canvas(276, 414)
    ax = axes(fig, 0, 0, 276, 414)
    ax.set(xlim=(0, 276), ylim=(0, 414))
    ax.set_axis_off()
    # A single physical scale for both axes. The plate spans 180 x 300 points.
    ax.add_patch(Rectangle((46, 54), 180, 300, ec=BLUE, fill=False, linewidth=2))
    line(ax, [136, 136], [54, 354], GREY, 1, '--')
    line(ax, [46, 226], [204, 204], GREY, 1, '--')
    for x, lab in [(46, '−180'), (136, '0'), (226, '180')]:
        line(ax, [x, x], [54, 49], INK)
        label(ax, x, 36, lab)
    for y, lab in [(54, '0'), (204, '300'), (354, '600')]:
        line(ax, [41, 46], [y, y], INK)
        label(ax, 36, y, lab, ha='right')
    label(ax, 136, 11, '$y$ (mm)')
    label(ax, 32, 394, '$x$ (mm)')
    for x in [46, 226]:
        line(ax, [x, x], [357, 378])
    arrow(ax, (46, 374), (226, 374))
    label(ax, 136, 393, '360 mm', 17)
    for y in [54, 354]:
        line(ax, [229, 247], [y, y])
    arrow(ax, (243, 54), (243, 354))
    label(ax, 259, 204, '600 mm', 17, rotation=90)
    ax.scatter([136], [204], s=82, color=BLUE, zorder=5, ec='white', lw=1.3)
    label(ax, 152, 220, '$M$', 19, BLUE)
    label(ax, 136, 176, '(300, 0)', 17, BLUE, bbox=dict(fc='white', ec='none', pad=1))
    arrow(ax, (91, 243), (91, 322), BLUE, '-|>', width=2.4, size=16)
    label(ax, 107, 284, '$c$', 20, BLUE)
    ca._save_checked(fig, dest / 'geometry.png', dpi=216)


def style_axes(ax):
    ax.tick_params(labelsize=15, colors=INK, length=3, pad=4, direction='out')
    for side, spine in ax.spines.items():
        spine.set_color(GREY if side in ('left', 'bottom') else RULE)
        spine.set_linewidth(0.85)
    ax.set_axisbelow(True)


def schematic(dest):
    fig = canvas(540, 230)
    left = axes(fig, 45, 51, 181, 148)
    right = axes(fig, 301, 51, 217, 148)
    for ax in (left, right):
        style_axes(ax)
        ax.grid(color='#D1DBE5', lw=.6)
    left.set(xlim=(120, 360), ylim=(-180, 180), xticks=[120, 240, 360],
             yticks=[-180, 0, 180])
    left.set_xlabel('$x$ (mm)', fontsize=16, color=INK, labelpad=2)
    left.set_title('脊线   $y$ (mm)', fontsize=16, color=INK, pad=7)
    y = np.linspace(-180, 180, 401)
    ell = ca.CASES['A']['ell']
    left.plot(300 - y*y/ell, y, color=BLUE, lw=2.5)
    line(left, [300, 300], [-180, 180], GREY, 1, '--')
    line(left, [228, 228], [0, 120], GREY, 1, ':')
    arrow(left, (228, 120), (300, 120), INK, width=1.3, size=10)
    label(left, 167, 109, r'$y^2/\ell$', 17)
    label(left, 329, -77, '$ct$', 17)
    label(left, 181, -93, '$x_c$', 17, BLUE)
    left.scatter([300, 228], [0, 120], s=23, zorder=5, color=BLUE)
    right.set(xlim=(-180, 180), ylim=(0, 110), xticks=[-150, 0, 150],
              yticks=[0, 50, 100])
    right.set_xlabel('$x-x_c$ (mm)', fontsize=16, color=INK, labelpad=2)
    right.set_title('中心线   $p$ (kPa)', fontsize=16, color=INK, pad=7)
    u = np.linspace(-180, 180, 501)
    for key, style in [('A', '-'), ('B', '--')]:
        right.plot(u, ca.pressure_field(u+300, 0., 10, key), ls=style,
                   lw=2.5, color=ca.CASES[key]['color'])
    label(right, -74, 86, 'A', 18, BLUE, weight='bold')
    label(right, 106, 35, 'B', 18, TEAL, weight='bold')
    ca._save_checked(fig, dest / 'schematic.png', dpi=216)


def effective_time(case, c, t):
    """The model depends only on c*t. Evaluate the requested speed without global mutation."""
    return c * t / ca.CASES[case]['c']


def grid(width=1000, height=600):
    # Evaluate at pixel centres. The full image extent is [0,600] x [-180,180].
    return np.meshgrid((np.arange(width) + .5) * 600 / width,
                       (np.arange(height) + .5) * 360 / height - 180)


def field_panels(dest):
    x, y = grid()
    panels = {(k, c, t) for k in 'AB' for c in (20, 30, 40) for t in (3, 10)}
    panels.update(('A', 30, t) for t in (0, 6, 14, 18))
    for k, c, t in sorted(panels):
        p = ca.pressure_field(x, y, effective_time(k, c, t), k)
        plt.imsave(dest / f'{k}-{c}-{t}.png', p, origin='lower',
                   cmap=CMAP, vmin=0, vmax=100)
    fig = canvas(460, 40)
    ax = axes(fig, 75, 24, 364, 14)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(0, 100), cmap=CMAP),
                      cax=ax, orientation='horizontal', ticks=TICKS)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=3, pad=1, labelsize=15, colors=INK)
    fig.text(.005, .58, '$p$ (kPa)', fontsize=16, va='center', color=INK)
    ca._save_checked(fig, dest / 'colorbar.png', dpi=216)

    # Deliberately unlabelled, low-resolution, dimensionless synthetic fragment.
    # Generated independently of the calibrated pressure panels.
    u, v = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(-1, 1, 120))
    z = np.exp(-((u + .3*v*v - .12)/.22)**2 - (v/.7)**2)
    plt.imsave(dest / 'fragment.png', z, origin='lower', cmap=CMAP)


def difference(dest):
    fig = canvas(1150, 275)
    x, y = grid(1200, 720)
    for offset, t in [(60, 3), (553, 10)]:
        ax = axes(fig, offset, 32, 360, 216)
        style_axes(ax)
        delta = ca.pressure_field(x, y, t, 'B') - ca.pressure_field(x, y, t, 'A')
        im = ax.imshow(delta, extent=(0, 600, -180, 180), vmin=-50, vmax=50,
                       aspect='equal', origin='lower', cmap='RdBu_r')
        ax.set(xticks=[0, 150, 300, 450, 600], yticks=[-180, -90, 0, 90, 180])
        ax.tick_params(labelsize=17)
        ax.set_title(f'$t={t}$ ms', fontsize=19, color=BLUE, pad=6)
        ax.set_title('$y$ (mm)', loc='left', fontsize=17, color=INK)
        fig.text((offset + 386) / 1150, 15 / 275, '$x$ (mm)', va='center', fontsize=17, color=INK)
    cax = axes(fig, 1030, 32, 24, 216)
    cb = fig.colorbar(im, cax=cax, ticks=[-50, -25, 0, 25, 50])
    cb.ax.tick_params(labelsize=17, colors=INK)
    cb.outline.set_edgecolor(RULE)
    fig.text(.925, .953, r'$\Delta p$ (kPa)', ha='center', va='center', color=INK, fontsize=18)
    ca._save_checked(fig, dest / 'wide.png', dpi=216)


def data(dest):
    def force(k, c, t):
        return ca.normal_force_kN(effective_time(k, c, t), k)

    with (dest / 'times.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['t', 'FA', 'FB', 'pA', 'pB'])
        for t in np.arange(0, 20.5, .5):
            values = [force(k, 30, t) for k in 'AB']
            values += [ca.pressure_field(300., 0., t, k) for k in 'AB']
            writer.writerow([f'{t:g}'] + [f'{v:.12g}' for v in values])
    for t in (3, 10):
        with (dest / f'compare-{t}.csv').open('w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['c', 'FA', 'FB', 'rel'])
            for c in (20, 30, 40):
                a, b = (force(k, c, t) for k in 'AB')
                writer.writerow([c] + [f'{v:.12g}' for v in (a, b, 100 * (b-a) / a)])


README = """# 解析移动脊的示例材料

仅供演示排版。所有数据由本仓库 scripts/pressure_materials.py 调用 calibration_assets.py 生成，
不代表实验观测、求解器结果或真实装置。无重复试验，不估计测量不确定度。

## 定义与口径

- 压力 p(x,y,t) = P exp[−((x−xc)/a)² − (y/b)²]，峰线 xc = ct − y²/ℓ。
- x 从 0 到 600 mm，y 从 −180 到 180 mm。t 用 ms，c 用 m/s，因 1 m/s = 1 mm/ms，ct 用 mm。
- A 的 P 为 100 kPa、a 为 50 mm。B 的 P 为 50 kPa、a 为 100 mm。二者 b 均为 120 mm、ℓ 均为 200 mm。
- 测点 M 在 (x,y) = (300,0) mm。pA、pB 是 M 点解析压力，单位 kPa。
- FA、FB 是在固定矩形域内对压力积分得到的法向合力，单位 kN。x、y 均按 1 mm 间隔取含端点节点，以二维复合梯形法积分，kPa·mm² 乘 10⁻⁶ 换算为 kN。存在离散积分误差，不能把末位差值解释为统计显著性。
- 比较列 rel = 100 (FB − FA) / FA，单位 %。分母为同一时刻、同一速度的 A 方案合力。
- times.csv 取 c = 30 m/s，t 从 0 到 20 ms，步长 0.5 ms。compare-3.csv、compare-10.csv 分别固定 t 为 3、10 ms，逐行比较 20、30、40 m/s。

## 图例

- geometry.png 显示矩形积分域。图中 x 向上、y 向右。M 旁的数对按 (x,y) 书写。
- schematic.png 左图为 c = 30 m/s、t = 10 ms 时纵向峰线位置与横向偏移的关系，右图为 y = 0 时 A、B 的中心线压力剖面。
- 文件名为「方案-速度-时刻.png」的 16 张等域场图均为 x 向右、y 向上，绘制全域像素中心值。统一使用 colorbar.png 的 0 至 100 kPa 色标，排版时色标、坐标范围、方案和工况不可省略。
- wide.png 为 c = 30 m/s 时的差场 Δp = pB − pA。统一对称色标，蓝为负、红为正。两个面板的坐标范围与显示比例一致，横纵轴采用相同尺度。
- fragment.png 是独立生成的无量纲低清示意，缺时间、物理单位和标定信息。只作资料不全的反例，不使用场图共用色标，不参与任何定量比较。
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--font', help='Name or path of a CJK font')
    args = parser.parse_args()
    dest = args.destination
    dest.mkdir(parents=True, exist_ok=True)
    ca.configure_cjk_font(args.font, required_text='中心线脊−Δ')
    geometry(dest)
    schematic(dest)
    field_panels(dest)
    difference(dest)
    data(dest)
    (dest / 'readme.md').write_text(README, encoding='utf-8')


if __name__ == '__main__':
    main()
