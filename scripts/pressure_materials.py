"""Make anonymous analytic source material for an academic page-planning exercise.

No layout IDs or slides are generated here. All PNGs are plotted from the
plate geometry or the analytic model in calibration_assets.py.
"""
import argparse
import csv
from math import erf, exp, isclose, pi, sqrt
from pathlib import Path

import calibration_assets as ca
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image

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
        writer.writerow(['t', 'FA', 'FB', 'pA', 'pB', 'xc'])
        for t in np.arange(0, 20.5, .5):
            values = [force(k, 30, t) for k in 'AB']
            values += [ca.pressure_field(300., 0., t, k) for k in 'AB']
            values.append(ca.CASES['A']['c'] * t)
            writer.writerow([f'{t:g}'] + [f'{v:.12g}' for v in values])
    for t in (3, 10):
        with (dest / f'compare-{t}.csv').open('w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['c', 'FA', 'FB', 'rel'])
            for c in (20, 30, 40):
                a, b = (force(k, c, t) for k in 'AB')
                writer.writerow([c] + [f'{v:.12g}' for v in (a, b, 100 * (b-a) / a)])


# Independent checks against the published example specification. Do not reuse
# the generator's pressure_field, force integrator, grid or colour normalisation.
REFERENCE = {'A': (100, 50), 'B': (50, 100)}
FRAME_TIMES = (0, 3, 6, 10, 14, 18)


def _reference_force(case, ct, quadrature):
    amplitude, a = REFERENCE[case]
    # Integrate in x using erf, then apply Gauss–Legendre quadrature in y.
    def cross_section(y):
        centre = ct - y*y/200
        span = erf((600 - centre)/a) + erf(centre/a)
        return amplitude * exp(-(y/120)**2) * a * sqrt(pi) * span / 2
    return 1e-6 * sum(w * cross_section(y) for y, w in quadrature)


def _read_numbers(dest, filename):
    with (dest / filename).open(encoding='utf-8', newline='') as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]


def _check_csv(dest):
    nodes, weights = np.polynomial.legendre.leggauss(96)
    quadrature = list(zip(180*nodes, 180*weights))
    times = _read_numbers(dest, 'times.csv')
    if [r['t'] for r in times] != [i/2 for i in range(41)]:
        raise ValueError('times.csv 时间顺序或步长不符')
    errors = []
    for t0 in (None, 3, 10):
        rows = times if t0 is None else _read_numbers(dest, f'compare-{t0}.csv')
        if t0 is not None and [r['c'] for r in rows] != [20, 30, 40]:
            raise ValueError(f'compare-{t0}.csv 速度与工况不符')
        for r in rows:
            c, t = (30, r['t']) if t0 is None else (r['c'], t0)
            if t0 is None:
                if r['xc'] != c*t:
                    raise ValueError(f'{t} ms 中心线峰位不符')
            elif not isclose(r['rel'], 100*(r['FB']/r['FA'] - 1), abs_tol=1e-8):
                raise ValueError(f'{t} ms, {c} m/s 合力相对差不符')
            for case, (amp, a) in REFERENCE.items():
                if t0 is None:
                    p = amp * exp(-((300-c*t)/a)**2)
                    if not isclose(r['p'+case], p, rel_tol=1e-10):
                        raise ValueError(f'{case}, {t} ms 的 M 点压力不符')
                error = abs(r['F'+case] - _reference_force(case, c*t, quadrature))
                if not error < 3e-5:  # Example regression guard in kN, not a physics criterion.
                    raise ValueError(f'{case}, {t} ms, {c} m/s 合力复算差 {error:.5g} kN')
                errors.append((error, case, c, t))
    return {r['t']: r for r in times}, errors


def _check_images(dest):
    def sample(im, pos, palette, fraction, tol):
        rgb = np.asarray(im.getpixel(pos)[:3], dtype=int)
        expected = plt.get_cmap(palette)(float(fraction), bytes=True)[:3]
        if max(abs(rgb - expected)) > tol:
            raise ValueError(f'{Path(im.filename).name} 像素 {pos} 与色标或坐标不符')

    files = {(k, c, t) for k in 'AB' for c in (20, 30, 40) for t in (3, 10)}
    files.update(('A', 30, t) for t in FRAME_TIMES)
    for k, c, t in sorted(files):
        amp, a = REFERENCE[k]
        with Image.open(dest / f'{k}-{c}-{t}.png') as im:
            if im.size != (1000, 600):
                raise ValueError(f'{im.filename} 场图尺寸变化')
            for i, j in [(0, 0), (100, 200), (152, 300), (405, 311), (820, 400), (999, 599)]:
                x, y = .6*(i+.5), 180-.6*(j+.5)
                p = amp * exp(-((x-c*t+y*y/200)/a)**2 - (y/120)**2)
                sample(im, (i, j), 'viridis', p/100, 1)

    with Image.open(dest / 'colorbar.png') as bar, Image.open(dest / 'wide.png') as wide:
        if bar.size != (1380, 120) or wide.size != (3450, 825):
            raise ValueError('色标或差场图尺寸变化')
        for f in (.005, .2, .4, .6, .8, .995):
            sample(bar, (int((75 + 364*f)*3), 24), 'viridis', f, 4)
            sample(wide, (3126, int((243 - 216*f)*3)), 'RdBu_r', f, 4)
        # The printed difference maps are resampled, allow small RGB differences.
        for t, left in [(3, 180), (10, 1659)]:
            for x, y in [(15, 0), (90, 0), (160, 60), (300, 0), (380, 0), (300, -165)]:
                u = x - 30*t + y*y/200
                delta = (50*exp(-(u/100)**2) - 100*exp(-(u/50)**2))*exp(-(y/120)**2)
                sample(wide, (int(left+x*1.8), int(729-(y+180)*1.8)), 'RdBu_r', .5+delta/100, 8)


def verification(dest):
    rows, errors = _check_csv(dest)
    _check_images(dest)
    err, case, speed, when = max(errors)
    report = [
        '# 移动压力脊核算记录',
        '',
        '自制解析排版样例。原始定义见 scripts/calibration_assets.py 的 CASES、pressure_field 和 normal_force_kN。'
        '本表由 scripts/pressure_materials.py 回读 times.csv 后计算，采用未按展示位数舍入的 CSV 数值。',
        '',
        '## 中心线与总载荷',
        '',
        'c = 30 m/s，中心线峰位 xc = ct。测点 M(300, 0) mm 处 pA = 100 exp[−((300−ct)/50)²] kPa。'
        'FA 为 x ∈ [0,600] mm、y ∈ [−180,180] mm 全域压力的二重积分，'
        '以 1 mm 二维复合梯形法计算，乘 10⁻⁶ 换算为 kN。相对差同一时刻以 A 为基准。',
        '',
        '| t (ms) | xc (mm) | pA(M) (kPa) | FA (kN) | FB (kN) | 100(FB−FA)/FA (%) |',
        '|---:|---:|---:|---:|---:|---:|',
    ]
    for t in FRAME_TIMES:
        r = rows[t]
        report.append(f"| {t} | {r['xc']:g} | {r['pA']:.7g} | {r['FA']:.9f} | {r['FB']:.9f} "
                      f"| {100*(r['FB']/r['FA']-1):+.6f} |")
    report += [
        '', '## A 方案的时段变化', '',
        '增量为末值减初值。合力变化率以各时段的初值为分母。测点压力可能趋近于零，仅列绝对增量。',
        '',
        '| 时段 (ms) | Δxc (mm) | ΔpA(M) (kPa) | ΔFA (kN) | 100ΔFA / FA初 (%) |',
        '|---|---:|---:|---:|---:|',
    ]
    for i, j in [*zip(FRAME_TIMES, FRAME_TIMES[1:]), (0, 10), (3, 10), (10, 18), (6, 18)]:
        u, v = rows[i], rows[j]
        df = v['FA'] - u['FA']
        report.append(f"| {i} → {j} | {v['xc']-u['xc']:+g} | {v['pA']-u['pA']:+.7g} "
                      f"| {df:+.9f} | {100*df/u['FA']:+.7f} |")
    report += [
        '', '## 独立回读与局限', '',
        f"- 回读 {len(rows)} 个时刻的峰位和双方案测压值、两张比较表的工况和相对差。"
        f"共 {len(errors)} 个合力另沿 x 用误差函数解析积分，沿 y 用 96 点高斯求积。"
        f"与 CSV 的最大绝对差为 {err:.6g} kN，出现在 {case}、{speed:g} m/s、{when:g} ms。"
        '该差值只描述本次积分对照，不是全域误差上界。10 至 14 ms 的微小合力变化不宜用于判断峰值先后。',
        '- 16 张压力场各抽查 6 个像素中心值，校核全域映射和 0 至 100 kPa 色标。'
        '两幅差场分别抽查 6 个位置，核对 B 减 A 的符号和 ±50 kPa 色标。'
        '场图 x 向右、y 向上。横向对称，单靠像素值无法判别 y 轴方向，须结合绘图坐标定义。'
        '低清示意图未参与数值核算。',
        '- 位置来自解析定义，不从彩色像素反演。合力为有限域积分，不是单点压力。'
        '本例无实测数据或求解器运行结果，不支持工程性能推断。',
    ]
    (dest / 'verification.md').write_text('\n'.join(report)+'\n', encoding='utf-8')


README = """# 解析移动脊的示例材料

仅供演示排版。所有数据由本仓库 scripts/pressure_materials.py 调用 calibration_assets.py 生成，
不代表实验观测、求解器结果或真实装置。无重复试验，不估计测量不确定度。
六个示例时刻的复算、时段增量、独立积分与图片抽查见 [核算记录](verification.md)。

## 定义与口径

- 压力 p(x,y,t) = P exp[−((x−xc)/a)² − (y/b)²]，峰线 xc = ct − y²/ℓ。
- x 从 0 到 600 mm，y 从 −180 到 180 mm。t 用 ms，c 用 m/s，因 1 m/s = 1 mm/ms，ct 用 mm。
- A 的 P 为 100 kPa、a 为 50 mm。B 的 P 为 50 kPa、a 为 100 mm。二者 b 均为 120 mm、ℓ 均为 200 mm。
- 测点 M 在 (x,y) = (300,0) mm。pA、pB 是 M 点解析压力，单位 kPa。
- FA、FB 是在固定矩形域内对压力积分得到的法向合力，单位 kN。x、y 均按 1 mm 间隔取含端点节点，以二维复合梯形法积分，kPa·mm² 乘 10⁻⁶ 换算为 kN。存在离散积分误差，不能把末位差值解释为统计显著性。
- 比较列 rel = 100 (FB − FA) / FA，单位 %。分母为同一时刻、同一速度的 A 方案合力。
- times.csv 取 c = 30 m/s，t 从 0 到 20 ms，步长 0.5 ms。末列 xc 为中心线 y = 0 上的峰位 ct，单位 mm，仅此处可省略横向偏移项。compare-3.csv、compare-10.csv 分别固定 t 为 3、10 ms，逐行比较 20、30、40 m/s。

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
    verification(dest)
    (dest / 'readme.md').write_text(README, encoding='utf-8')


if __name__ == '__main__':
    main()
