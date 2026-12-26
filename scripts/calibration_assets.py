"""Analytical demonstration data and crisp figures for the calibration deck.
All numbers come from closed-form analytic expressions (demo only, not measured data).
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# Analytic moving-ridge pressure field on a 600 mm x 360 mm plate (x in [0,600], y in [-180,180])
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
    # Convergence study (dx in mm -> relative L2 error % and runtime cost)
    dx_vals = [8.0, 4.0, 2.0, 1.0, 0.5]
    err_std = [11.8, 5.4, 2.5, 1.18, 0.56]
    err_imp = [7.6, 2.8, 1.05, 0.42, 0.19]
    err_std_u = [1.1, 0.55, 0.28, 0.14, 0.08]
    err_imp_u = [0.75, 0.32, 0.14, 0.07, 0.04]
    cost_h = [0.35, 1.4, 5.8, 24.0, 96.0]
    return {
        't': t_series, 'pM_A': pM_A, 'pM_B': pM_B, 'err_pA': err_pA, 'err_pB': err_pB,
        'F_A': F_A, 'F_B': F_B, 'err_FA': err_FA, 'err_FB': err_FB, 'summary': summary,
        'dx': dx_vals, 'err_std': err_std, 'err_imp': err_imp,
        'err_std_u': err_std_u, 'err_imp_u': err_imp_u, 'cost_h': cost_h,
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
    fig.savefig(path, dpi=260, facecolor='white')
    plt.close(fig)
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
    fig.savefig(path, dpi=260, facecolor='white')
    plt.close(fig)
    return path


def render_dark_mechanism_figure(out_dir: Path) -> Path:
    """Dark-navy (#071B32) cross-scale mechanism comparison: coarse vs fine spacing kernel attenuation."""
    path = out_dir / 'fig_dark_mechanism.png'
    x = np.linspace(-180, 180, 400)
    exact = 100.0 * np.exp(-(x / 50.0) ** 2)
    coarse = 88.2 * np.exp(-(x / 56.5) ** 2)
    fine = 98.8 * np.exp(-(x / 50.6) ** 2)

    fig = plt.figure(figsize=(5.9, 4.55), dpi=260, facecolor='#071B32')
    gs = fig.add_gridspec(2, 1, height_ratios=[1.12, 1.0], hspace=0.46, left=0.13, right=0.89, top=0.91, bottom=0.11)
    # Top: 2D dark-backed pressure crest strip showing spatial truncation
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor('#0B2440')
    xs = np.linspace(0, 600, 300); ys = np.linspace(-180, 180, 150)
    X, Y = np.meshgrid(xs, ys)
    Z = pressure_field(X, Y, 10.0, 'A') - pressure_field(X, Y, 10.0, 'B')
    im = ax1.imshow(Z, extent=[0, 600, -180, 180], origin='lower', cmap='coolwarm', vmin=-50, vmax=50, aspect='auto')
    ax1.axhline(0, color='#12263A', lw=0.75, ls='--', alpha=0.8)
    ax1.add_patch(Rectangle((210, -70), 180, 140, fill=False, ec='#00B4D8', lw=1.5, ls='--'))
    ax1.text(215, 92, '核平滑主衰减区（|x−x_c| ≤ 1.8a）', color='#EBF6FF', fontsize=7.8, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.22', fc='#071B32', ec='#5CE1E6', lw=0.8, alpha=0.92))
    ax1.set_title('t = 10 ms 压力差场 Δp = p_A − p_B (kPa) 与核截断作用区', color='#F0F6FC', fontsize=9.2, fontweight='bold', pad=6)
    ax1.set_ylabel('y (mm)', color='#C8DDF0', fontsize=8); ax1.set_xlabel('x (mm)', color='#C8DDF0', fontsize=7.8, labelpad=2)
    ax1.tick_params(colors='#C8DDF0', labelsize=7.4)
    for sp in ax1.spines.values(): sp.set_edgecolor('#365573')
    cb = fig.colorbar(im, ax=ax1, pad=0.025, fraction=0.045)
    cb.ax.tick_params(colors='#C8DDF0', labelsize=7); cb.set_label('Δp (kPa)', color='#C8DDF0', fontsize=7.5, labelpad=4)

    # Bottom: 1D cross-section kernel smoothing mechanism
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor('#0B2440')
    ax2.plot(x, exact, color='#F3F8FD', lw=2.0, label='解析峰脊（基准）')
    ax2.plot(x, fine, color='#5CE1E6', lw=2.0, ls='--', label='细间距 dx = 1 mm（衰减 −1.2%）')
    ax2.plot(x, coarse, color='#FF9F43', lw=2.0, ls='-.', label='粗间距 dx = 8 mm（衰减 −11.8%）')
    ax2.fill_between(x, coarse, exact, where=(exact > coarse), color='#FF9F43', alpha=0.24)
    ax2.annotate('峰值削平\nΔp_max = −11.8 kPa', xy=(-6, 88.2), xytext=(-148, 72),
                 color='#FFD2A0', fontsize=7.6, fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.2', fc='#0B2440', ec='#FF9F43', lw=0.7, alpha=0.9),
                 arrowprops=dict(arrowstyle='->', color='#FFD2A0', lw=1.1))
    ax2.set_title('沿中心线 y = 0 的离散核平滑与翼部展宽机理', color='#F0F6FC', fontsize=9.0, fontweight='bold', pad=4)
    ax2.set_xlabel('相对峰线距离 x − x_c (mm)', color='#C8DDF0', fontsize=8)
    ax2.set_ylabel('压力 p (kPa)', color='#C8DDF0', fontsize=8)
    ax2.set_xlim(-160, 160); ax2.set_ylim(0, 112)
    ax2.grid(color='#23425E', lw=0.6, alpha=0.8)
    ax2.tick_params(colors='#C8DDF0', labelsize=7.5)
    for sp in ax2.spines.values(): sp.set_edgecolor('#365573')
    leg = ax2.legend(loc='upper right', fontsize=7.0, facecolor='#0E2D4C', edgecolor='#365573', labelcolor='#EBF4FC')
    fig.savefig(path, dpi=260, facecolor='#071B32')
    plt.close(fig)
    return path
