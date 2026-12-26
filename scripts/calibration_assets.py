"""Calibration demonstration datasets and publication-grade figures.
Data provenance is strictly separated into three categories (none are experimental/solver runs):
  1. analytic_field: closed-form moving Gaussian-ridge pressure field & probe M readings;
  2. numeric_quadrature: 2D composite trapezoidal force integral (dx = dy = 1 mm) of the analytic field;
  3. synthetic_demo: hand-crafted uncertainty bounds, decay trends and runtime arrays solely for layout calibration.
"""
import os
import warnings
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager as fm
from matplotlib.ft2font import FT2Font
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

CJK_FONT_CANDIDATES = [
    'Microsoft YaHei', 'SimHei', 'PingFang SC', 'Hiragino Sans GB',
    'Noto Sans CJK SC', 'Noto Sans CJK JP', 'Noto Serif CJK SC',
    'Source Han Sans SC', 'Source Han Serif SC',
    'WenQuanYi Micro Hei', 'WenQuanYi Zen Hei', 'Droid Sans Fallback', 'SimSun', 'STHeiti',
]

FIGURE_REQUIRED_CHARS = (
    '方案局部放大表面压力黑点虚框为区中心测点移动方向纵向坐标平板长横向宽时的峰线与积分域示意'
    '差场核心削减翼部展宽补偿沿线剖析相对距离压力幅值减半两侧正负等值弯曲边界Δ−≤×·'
)

_FONT_REPORT = None


def _font_charmap(font_path: str) -> set:
    try:
        return set(FT2Font(font_path).get_charmap().keys())
    except Exception:
        return set()


def configure_cjk_font(preferred: str = None, required_text: str = FIGURE_REQUIRED_CHARS) -> dict:
    """Resolve a real installed CJK font (or explicit path/name) and verify full glyph coverage."""
    global _FONT_REPORT
    req = {ch for ch in required_text if not ch.isspace()}
    pref = preferred or os.environ.get('ACADEMIC_PPT_CJK_FONT')
    candidates = []
    if pref:
        p = Path(pref)
        if p.is_file():
            fm.fontManager.addfont(str(p))
            prop = fm.FontProperties(fname=str(p))
            candidates.append((prop.get_name(), str(p)))
        else:
            matches = [f for f in fm.fontManager.ttflist if f.name.lower() == pref.lower()]
            if not matches:
                raise RuntimeError(f'指定的中文字体不可用：{pref}。请传入有效字体名或 .ttf/.otf/.ttc 路径。')
            candidates.append((matches[0].name, matches[0].fname))
    by_name = {}
    for entry in fm.fontManager.ttflist:
        by_name.setdefault(entry.name, entry.fname)
    for name in CJK_FONT_CANDIDATES:
        if name in by_name:
            candidates.append((name, by_name[name]))
    # Cross-platform fallback scan: any installed font covering common Chinese characters
    if not candidates:
        for entry in fm.fontManager.ttflist:
            cmap = _font_charmap(entry.fname)
            if {ord('中'), ord('文'), ord('压'), ord('力')}.issubset(cmap):
                candidates.append((entry.name, entry.fname))
                break
    if not candidates:
        raise RuntimeError(
            '未检测到可用的中文绘图字体（已检查 Windows/macOS/Linux 常见 CJK 字体及系统全量字库）。'
            '请安装中文字体（如 Linux 下 fonts-noto-cjk）或通过 --font 指定 .ttf/.otf 路径后重试。'
        )
    fallback_path = by_name.get('DejaVu Sans')
    fallback_cmap = _font_charmap(fallback_path) if fallback_path else set()
    chosen = None
    best_missing = None
    for name, fpath in candidates:
        cmap = _font_charmap(fpath) | fallback_cmap
        missing = sorted(ch for ch in req if ord(ch) not in cmap)
        if not missing:
            chosen = (name, fpath, [])
            break
        if best_missing is None or len(missing) < len(best_missing[2]):
            best_missing = (name, fpath, missing)
    if chosen is None:
        name, fpath, missing = best_missing
        raise RuntimeError(
            f'候选字体 {name} ({fpath}) + DejaVu Sans 仍缺失 {len(missing)} 个所需字符：{"".join(missing[:20])}。'
            '请通过 --font 指定完整覆盖中文与数学符号的字体。'
        )
    name, fpath, missing = chosen
    chain = [name, 'DejaVu Sans']
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = chain
    plt.rcParams['axes.unicode_minus'] = False
    _FONT_REPORT = {
        'selectedFont': name, 'fontPath': fpath, 'fallbackChain': chain,
        'checkedChars': len(req), 'missingChars': missing,
    }
    return _FONT_REPORT


def _save_checked(fig, path: Path, **kwargs):
    if _FONT_REPORT is None:
        configure_cjk_font()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        fig.savefig(path, **kwargs)
    plt.close(fig)
    glyph_warns = [str(w.message) for w in caught if 'missing from font' in str(w.message).lower() or 'glyph' in str(w.message).lower()]
    if glyph_warns:
        raise RuntimeError(f'绘图 {path.name} 检测到缺字警告（拒绝静默输出）：' + '; '.join(glyph_warns[:3]))


# 1. Analytic moving-ridge pressure field on a 600 mm x 360 mm flat plate (x in [0,600], y in [-180,180])
# p(x,y,t) = P * exp(-((x - x_c)/a)^2 - (y/b)^2), x_c(y,t) = c*t - y^2 / ell
CASES = {
    'A': {'P': 100.0, 'a': 50.0, 'b': 120.0, 'ell': 200.0, 'c': 30.0, 'color': '#004EA2'},
    'B': {'P': 50.0,  'a': 100.0, 'b': 120.0, 'ell': 200.0, 'c': 30.0, 'color': '#008B9C'},
}


def pressure_field(X, Y, t_ms, case='A'):
    p = CASES[case]
    xc = p['c'] * t_ms - (Y ** 2) / p['ell']
    return p['P'] * np.exp(-((X - xc) / p['a']) ** 2 - (Y / p['b']) ** 2)


def normal_force_kN(t_ms, case='A'):
    """Composite trapezoidal integral over x in [0,600], y in [-180,180] (mm); p in kPa -> F in kN."""
    xs = np.linspace(0.0, 600.0, 601)
    ys = np.linspace(-180.0, 180.0, 361)
    X, Y = np.meshgrid(xs, ys)
    P = pressure_field(X, Y, t_ms, case)
    # 1 kPa * 1 mm^2 = 1e-6 kN
    return float(np.trapezoid(np.trapezoid(P, xs, axis=1), ys, axis=0) * 1e-6)


def compute_dataset():
    t_series = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24]
    pM_A = [round(float(pressure_field(300.0, 0.0, t, 'A')), 2) for t in t_series]
    pM_B = [round(float(pressure_field(300.0, 0.0, t, 'B')), 2) for t in t_series]
    # Synthetic repeatability uncertainty bounds (± kPa) for native error-bar demonstration
    err_pA = [round(1.5 + 0.035 * v, 2) for v in pM_A]
    err_pB = [round(1.2 + 0.030 * v, 2) for v in pM_B]
    F_A = [round(normal_force_kN(t, 'A'), 4) for t in t_series]
    F_B = [round(normal_force_kN(t, 'B'), 4) for t in t_series]
    err_FA = [round(0.025 + 0.028 * v, 3) for v in F_A]
    err_FB = [round(0.020 + 0.024 * v, 3) for v in F_B]
    key_t = [2, 10, 18]
    summary = []
    for t in key_t:
        fa, fb = normal_force_kN(t, 'A'), normal_force_kN(t, 'B')
        pa, pb = float(pressure_field(300.0, 0.0, t, 'A')), float(pressure_field(300.0, 0.0, t, 'B'))
        rel = 100.0 * (fb - fa) / fa
        summary.append({'t': t, 'pA': pa, 'pB': pb, 'FA': fa, 'FB': fb, 'relF': rel})
    # 3. Synthetic demo arrays (NOT from any numerical solver or physical experiment)
    # Used strictly to demonstrate native c:errBars charts & validation-layout tables.
    scale_s = [8.0, 4.0, 2.0, 1.0, 0.5]
    trend_base = [11.8, 5.4, 2.5, 1.18, 0.56]
    trend_alt = [7.6, 2.8, 1.05, 0.42, 0.19]
    trend_base_u = [1.1, 0.55, 0.28, 0.14, 0.08]
    trend_alt_u = [0.75, 0.32, 0.14, 0.07, 0.04]
    cost_h = [0.35, 1.4, 5.8, 24.0, 96.0]
    return {
        't': t_series, 'pM_A': pM_A, 'pM_B': pM_B, 'err_pA': err_pA, 'err_pB': err_pB,
        'F_A': F_A, 'F_B': F_B, 'err_FA': err_FA, 'err_FB': err_FB, 'summary': summary,
        'scale_s': scale_s, 'trend_base': trend_base, 'trend_alt': trend_alt,
        'trend_base_u': trend_base_u, 'trend_alt_u': trend_alt_u, 'cost_h': cost_h,
        'provenance': {
            'analytic_field': '闭式解析函数 p(x,y,t) 及中心测点 M(300, 0) mm 精确值（固定移速 c = 30 mm/ms）',
            'numeric_quadrature': '基于上述解析场在 [0,600]×[−180,180] mm 上以 1 mm 步长复合梯形数值积分所得合力 F(t)',
            'synthetic_demo': '手工构造的合成不确定度误差棒、衰减趋势数列与耗时示例，仅作版式与校验器演示，非求解器计算或试验验证',
        },
    }


def render_field_matrix(out_dir: Path) -> Path:
    """2x3 pressure field evolution (t=2,10,18 ms; Case A/B) + t=2 ms local zoom + shared colorbar."""
    path = out_dir / 'fig_field_matrix.png'
    xs = np.linspace(0, 600, 300)
    ys = np.linspace(-180, 180, 180)
    X, Y = np.meshgrid(xs, ys)
    xz = np.linspace(0, 180, 160)
    yz = np.linspace(-55, 55, 110)
    XZ, YZ = np.meshgrid(xz, yz)

    fig = plt.figure(figsize=(7.6, 3.9), dpi=260, facecolor='white')
    gs = fig.add_gridspec(2, 4, width_ratios=[1, 1, 1, 0.92], wspace=0.14, hspace=0.22,
                          left=0.10, right=0.985, top=0.90, bottom=0.23)
    times = [2, 10, 18]
    im_ref = None
    for r, case in enumerate(['A', 'B']):
        for c_idx, t in enumerate(times):
            ax = fig.add_subplot(gs[r, c_idx])
            Z = pressure_field(X, Y, t, case)
            im_ref = ax.imshow(Z, extent=[0, 600, -180, 180], origin='lower',
                               cmap='turbo', vmin=0, vmax=100, aspect='auto')
            ax.axhline(0, color='white', lw=0.65, ls='--', alpha=0.85)
            ax.plot(300, 0, 'ko', ms=3.5, mec='white', mew=0.6)
            if t == 2:
                ax.add_patch(Rectangle((0, -55), 180, 110, fill=False, ec='#FFFFFF', lw=1.1, ls='--'))
            if r == 0:
                ax.set_title(f't = {t} ms', fontsize=9.5, fontweight='bold', color='#162B3E', pad=4)
            if c_idx == 0:
                ax.set_ylabel(f'方案 {case}\ny (mm)', fontsize=8.5, fontweight='bold', color='#162B3E')
                ax.set_yticks([-180, 0, 180])
                ax.tick_params(axis='y', labelsize=7)
            else:
                ax.set_yticks([])
            ax.set_xticks([0, 300, 600])
            ax.tick_params(axis='x', labelsize=7)
            if r == 1:
                ax.set_xlabel('x (mm)', fontsize=7.5, color='#3A4A5A')
            for sp in ax.spines.values():
                sp.set_edgecolor('#8A9BAA'); sp.set_linewidth(0.7)
        # Local zoom inset for t = 2 ms (0 <= x <= 180, |y| <= 55)
        axz = fig.add_subplot(gs[r, 3])
        ZZ = pressure_field(XZ, YZ, 2, case)
        axz.imshow(ZZ, extent=[0, 180, -55, 55], origin='lower',
                   cmap='turbo', vmin=0, vmax=100, aspect='auto')
        axz.axhline(0, color='white', lw=0.7, ls='--', alpha=0.85)
        if r == 0:
            axz.set_title('t = 2 ms 局部放大', fontsize=8.8, fontweight='bold', color='#004EA2', pad=4)
        axz.set_xticks([0, 90, 180]); axz.set_yticks([-50, 0, 50])
        axz.tick_params(labelsize=6.8)
        if r == 1:
            axz.set_xlabel('x (mm)', fontsize=7.5, color='#3A4A5A')
        for sp in axz.spines.values():
            sp.set_edgecolor('#004EA2'); sp.set_linewidth(1.0)

    cax = fig.add_axes([0.16, 0.095, 0.68, 0.036])
    cb = fig.colorbar(im_ref, cax=cax, orientation='horizontal')
    cb.set_ticks([0, 25, 50, 75, 100])
    cb.ax.tick_params(labelsize=7.5)
    cb.set_label('表面压力 p (kPa)  [黑点 M(300, 0) mm；虚框为 t = 2 ms 放大区]', fontsize=7.8, color='#233445', labelpad=2)
    _save_checked(fig, path, dpi=260, facecolor='white')
    return path


def render_geometry_figure(out_dir: Path) -> Path:
    """Analytical plate geometry, probe M, moving crest xc(y,t), and integration domain."""
    path = out_dir / 'fig_geometry.png'
    xs = np.linspace(0, 600, 320)
    ys = np.linspace(-180, 180, 200)
    X, Y = np.meshgrid(xs, ys)
    Z = pressure_field(X, Y, 7.0, 'A')

    fig, ax = plt.subplots(figsize=(5.6, 3.1), dpi=260, facecolor='white')
    im = ax.imshow(Z, extent=[0, 600, -180, 180], origin='lower', cmap='turbo', vmin=0, vmax=100, aspect='auto', alpha=0.92)
    yc = np.linspace(-175, 175, 200)
    xc = 30.0 * 7.0 - (yc ** 2) / 200.0
    mask = (xc >= 0) & (xc <= 600)
    ax.plot(xc[mask], yc[mask], color='white', lw=2.0, ls='--', label='峰线 x_c(y, t)')
    ax.axhline(0, color='#E8F1FA', lw=0.9, ls=':')
    ax.plot(300, 0, 'o', color='#111111', mec='white', mew=1.3, ms=7.5, zorder=5)
    ax.annotate('中心测点 M (300, 0) mm', xy=(300, 0), xytext=(345, 78),
                color='white', fontsize=8.5, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.25', fc='#0D2B4A', ec='white', lw=0.8, alpha=0.88),
                arrowprops=dict(arrowstyle='->', color='white', lw=1.2))
    ax.annotate('移动方向 c = 30 mm/ms', xy=(290, -110), xytext=(110, -145),
                color='white', fontsize=8.2, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.22', fc='#0D2B4A', ec='#8FDDF6', lw=0.8, alpha=0.88),
                arrowprops=dict(arrowstyle='->', color='#8FDDF6', lw=1.5))
    ax.set_xlabel('纵向坐标 x (mm)，平板长 L = 600 mm', fontsize=8.5, color='#1A2B3C')
    ax.set_ylabel('横向坐标 y (mm)，宽 W = 360 mm', fontsize=8.5, color='#1A2B3C')
    ax.set_title('方案 A 在 t = 7 ms 时的压力峰线与积分域示意', fontsize=9.5, fontweight='bold', color='#12202E', pad=6)
    ax.set_xticks([0, 150, 300, 450, 600]); ax.set_yticks([-180, -90, 0, 90, 180])
    ax.tick_params(labelsize=7.8)
    cb = fig.colorbar(im, ax=ax, pad=0.025, fraction=0.045)
    cb.set_label('p (kPa)', fontsize=8, color='#1A2B3C')
    cb.ax.tick_params(labelsize=7.5)
    fig.tight_layout(pad=0.6)
    _save_checked(fig, path, dpi=260, facecolor='white')
    return path


def render_mechanism_figure(out_dir: Path) -> Path:
    """Pure-white (#FFFFFF) analytic comparison of Case A vs Case B at t = 10 ms with curved Delta p = 0 contour."""
    path = out_dir / 'fig_mechanism_white.png'
    u = np.linspace(-180, 180, 400)
    pA_1d = 100.0 * np.exp(-(u / 50.0) ** 2)
    pB_1d = 50.0 * np.exp(-(u / 100.0) ** 2)

    fig = plt.figure(figsize=(5.9, 4.55), dpi=260, facecolor='#FFFFFF')
    gs = fig.add_gridspec(2, 1, height_ratios=[1.12, 1.0], hspace=0.46, left=0.13, right=0.89, top=0.91, bottom=0.11)
    # Top: exact analytic 2D difference field Delta p = p_A - p_B at t = 10 ms with exact curved Delta p = 0 contour
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor('#FFFFFF')
    xs = np.linspace(0, 600, 300); ys = np.linspace(-180, 180, 150)
    X, Y = np.meshgrid(xs, ys)
    Z = pressure_field(X, Y, 10.0, 'A') - pressure_field(X, Y, 10.0, 'B')
    im = ax1.imshow(Z, extent=[0, 600, -180, 180], origin='lower', cmap='coolwarm', vmin=-50, vmax=50, aspect='auto')
    ax1.axhline(0, color='#334155', lw=0.7, ls=':', alpha=0.75)
    # Exact curved zero-contour: |x - x_c(y)| = 48.06756 mm where x_c(y) = 300 - y^2 / 200
    ax1.contour(X, Y, Z, levels=[0.0], colors=['#0F2942'], linewidths=1.5, linestyles='--')
    ax1.annotate('Δp = 0 等值线\n正差区 |x−x_c(y)| < 48.1 mm',
                 xy=(260, 118), xytext=(366, 90), color='#122436', fontsize=7.3, fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.22', fc='#FFFFFF', ec='#004EA2', lw=0.9, alpha=0.95),
                 arrowprops=dict(arrowstyle='->', color='#0F2942', lw=1.2))
    ax1.set_title('t = 10 ms 解析压差场 Δp = p_A − p_B (kPa) 与真实 Δp = 0 弯曲边界', color='#12202E', fontsize=8.8, fontweight='bold', pad=6)
    ax1.set_ylabel('y (mm)', color='#25384B', fontsize=8); ax1.set_xlabel('x (mm)', color='#25384B', fontsize=7.8, labelpad=2)
    ax1.tick_params(colors='#25384B', labelsize=7.4)
    for sp in ax1.spines.values(): sp.set_edgecolor('#8A9BAA'); sp.set_linewidth(0.8)
    cb = fig.colorbar(im, ax=ax1, pad=0.025, fraction=0.045)
    cb.ax.tick_params(colors='#25384B', labelsize=7); cb.set_label('Δp (kPa)', color='#25384B', fontsize=7.5, labelpad=4)

    # Bottom: exact analytic 1D centerline profiles along y = 0 at t = 10 ms (matching Case A/B colors)
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor('#FFFFFF')
    ax2.plot(u, pA_1d, color='#004EA2', lw=2.1, label='方案 A：P = 100 kPa, a = 50 mm')
    ax2.plot(u, pB_1d, color='#008B9C', lw=2.1, ls='--', label='方案 B：P = 50 kPa, a = 100 mm')
    ax2.fill_between(u, pB_1d, pA_1d, where=(pA_1d >= pB_1d), color='#D97706', alpha=0.18, label='中心峰值差（p_A > p_B）')
    ax2.fill_between(u, pA_1d, pB_1d, where=(pB_1d > pA_1d), color='#008B9C', alpha=0.18, label='两侧展宽补偿（p_B > p_A）')
    ax2.annotate('峰顶降幅 −50 kPa\n(|x−x_c| < 48.1 mm)', xy=(0, 75), xytext=(-166, 73),
                 color='#9A3E0A', fontsize=7.3, fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.2', fc='#FFFFFF', ec='#D97706', lw=0.8, alpha=0.95),
                 arrowprops=dict(arrowstyle='->', color='#B84C08', lw=1.0))
    ax2.set_title('沿中心线 y = 0 解析剖面：P·a 恒定下的峰值降幅与翼部展宽补偿', color='#12202E', fontsize=8.8, fontweight='bold', pad=4)
    ax2.set_xlabel('相对峰线距离 x − x_c (mm)', color='#25384B', fontsize=8)
    ax2.set_ylabel('压力 p (kPa)', color='#25384B', fontsize=8)
    ax2.set_xlim(-175, 175); ax2.set_ylim(0, 114)
    ax2.grid(color='#E3EBF2', lw=0.7)
    ax2.tick_params(colors='#25384B', labelsize=7.5)
    for sp in ax2.spines.values(): sp.set_edgecolor('#8A9BAA'); sp.set_linewidth(0.8)
    ax2.legend(loc='upper right', fontsize=6.6, facecolor='#FFFFFF', edgecolor='#C8D5E2', labelcolor='#1A2B3C')
    _save_checked(fig, path, dpi=260, facecolor='#FFFFFF')
    return path


# Keep legacy alias for backwards compatibility
render_dark_mechanism_figure = render_mechanism_figure
