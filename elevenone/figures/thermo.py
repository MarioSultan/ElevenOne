"""
Thermodynamics and statistical mechanics: ``pv_diagram``, ``heat_engine``,
``maxwell_boltzmann``, ``quantum_statistics``, ``fermi_dirac``, ``boltzmann_levels``,
``ising``, ``random_walk`` and ``phase_diagram``.
"""
from __future__ import annotations

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

from ._core import figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow, mix, read_values

__all__ = ["pv_diagram", "heat_engine", "maxwell_boltzmann", "quantum_statistics", "fermi_dirac",
           "boltzmann_levels", "ising", "random_walk", "phase_diagram"]


# ============================================================================
def _isotherm(V0, P0, V1, n=80):
    V = np.linspace(V0, V1, n)
    return V, P0 * V0 / V


def _adiabat(V0, P0, V1, g, n=80):
    V = np.linspace(V0, V1, n)
    return V, P0 * (V0 / V) ** g


@figure
def pv_diagram(cycle="carnot", gamma=1.4, r=6.0, shade=True, labels=True, states=None, processes=None,
               title=None, ax=None, figsize=(5.2, 4.4), save=None, style=None):
    """
    P–V diagram of an ideal cycle: "carnot" | "otto" | "diesel" | "stirling" | "brayton".
    Shows states 1..4, the direction (arrows) and the work (area).

    **Custom cycle**: ``states=[(V1, P1), (V2, P2), ...]`` and ``processes`` (one per leg, including the
    one that closes the cycle): "isotherm", "adiabat", "isobar", "isochore" or "line"::

        pv_diagram(states=[(1, 4), (2, 4), (3, 2), (1.5, 1)],
                   processes=["isobar", "adiabat", "isotherm", "isochore"])
    """
    pal = get_palette(style)
    g = gamma
    P1, V1 = 1.0, 1.0
    segs, pts = [], []
    if states is not None:
        pts = [tuple(map(float, st_)) for st_ in states]
        n_ = len(pts)
        procs = list(processes or ["line"] * n_)
        if len(procs) != n_:
            raise ValueError("One process per leg is required (including the one that closes the cycle).")
        segs = []
        for k_ in range(n_):
            (Va, Pa), (Vb, Pb) = pts[k_], pts[(k_ + 1) % n_]
            pr = procs[k_]
            if pr == "isotherm":
                segs.append(_isotherm(Va, Pa, Vb))
            elif pr == "adiabat":
                segs.append(_adiabat(Va, Pa, Vb, g))
            elif pr == "isobar":
                segs.append((np.array([Va, Vb]), np.array([Pa, Pa])))
            elif pr == "isochore":
                segs.append((np.array([Va, Va]), np.array([Pa, Pb])))
            else:
                segs.append((np.array([Va, Vb]), np.array([Pa, Pb])))
    elif cycle == "carnot":
        V2 = 2.0; P2 = P1 * V1 / V2
        V3 = V2 * 2.2; P3 = P2 * (V2 / V3) ** g
        V4 = V1 * 2.2; P4 = P1 * (V1 / V4) ** g
        # states: 1(V1,P1) -iso-> 2 -ad-> 3 -iso(cold)-> 4 -ad-> 1 ; cold: P3*V3 = P4*V4
        Tc = 0.6
        V3 = V2 * (1 / Tc) ** (1 / (g - 1)); P3 = P2 * (V2 / V3) ** g
        V4 = V1 * (1 / Tc) ** (1 / (g - 1)); P4 = P1 * (V1 / V4) ** g
        segs = [_isotherm(V1, P1, V2), _adiabat(V2, P2, V3, g), _isotherm(V3, P3, V4), _adiabat(V4, P4, V1, g)]
        pts = [(V1, P1), (V2, P2), (V3, P3), (V4, P4)]
    elif cycle == "otto":
        V2 = V1 / r; P2 = P1 * r ** g
        P3 = P2 * 2.4; V3 = V2
        V4 = V1; P4 = P3 / r ** g
        segs = [_adiabat(V1, P1, V2, g), (np.array([V2, V3]), np.array([P2, P3])), _adiabat(V3, P3, V4, g),
                (np.array([V4, V1]), np.array([P4, P1]))]
        pts = [(V1, P1), (V2, P2), (V3, P3), (V4, P4)]
    elif cycle == "diesel":
        V2 = V1 / r; P2 = P1 * r ** g
        V3 = V2 * 2.0; P3 = P2
        V4 = V1; P4 = P3 * (V3 / V4) ** g
        segs = [_adiabat(V1, P1, V2, g), (np.array([V2, V3]), np.array([P2, P3])), _adiabat(V3, P3, V4, g),
                (np.array([V4, V1]), np.array([P4, P1]))]
        pts = [(V1, P1), (V2, P2), (V3, P3), (V4, P4)]
    elif cycle == "stirling":
        V2 = V1 * 3; Th, Tc = 1.0, 0.5
        P1 = Tc / V1; P2 = Tc / V2
        P3 = Th / V2; P4 = Th / V1
        segs = [_isotherm(V1, P1, V2), (np.array([V2, V2]), np.array([P2, P3])), _isotherm(V2, P3, V1),
                (np.array([V1, V1]), np.array([P4, P1]))]
        pts = [(V1, P1), (V2, P2), (V2, P3), (V1, P4)]
        pts = [(V1, P4), (V2, P3), (V2, P2), (V1, P1)]
        segs = [_isotherm(V1, P4, V2), (np.array([V2, V2]), np.array([P3, P2])), _isotherm(V2, P2, V1),
                (np.array([V1, V1]), np.array([P1, P4]))]
    elif cycle == "brayton":
        rp = 5.0
        P2 = P1 * rp; V2 = V1 * rp ** (-1 / g)
        P3 = P2; V3 = V2 * 2.0
        P4 = P1; V4 = V3 * (P3 / P4) ** (1 / g)
        segs = [_adiabat(V1, P1, V2, g), (np.array([V2, V3]), np.array([P2, P3])), _adiabat(V3, P3, V4, g),
                (np.array([V4, V1]), np.array([P4, P1]))]
        pts = [(V1, P1), (V2, P2), (V3, P3), (V4, P4)]
    else:
        raise ValueError("cycle: carnot, otto, diesel, stirling, brayton (o states=[...])")
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="V", ylabel="P", xticks=False, yticks=False)
    X = np.concatenate([s[0] for s in segs]); Y = np.concatenate([s[1] for s in segs])
    if shade and not pal.outline:
        ax.fill(X, Y, color=pal.soft(pal.primary, 0.22), zorder=1)
    if shade and pal.outline:
        ax.fill(X, Y, fc="none", hatch="///", ec="none", zorder=1)
    cols = pal.series(4)
    for i, (v, p) in enumerate(segs):
        ax.plot(v, p, color=pal.primary if i % 2 == 0 else pal.secondary, lw=2.4, zorder=3)
        j = len(v) // 2
        d = np.array([v[min(j + 2, len(v) - 1)] - v[max(j - 2, 0)], p[min(j + 2, len(p) - 1)] - p[max(j - 2, 0)]])
        sx = (ax.get_xlim()[1] - ax.get_xlim()[0]) or 1
        arrow(ax, (v[j], p[j]), (v[j] + d[0] * 0.05, p[j] + d[1] * 0.05), pal.primary if i % 2 == 0 else pal.secondary, lw=2.4, ms=14, z=5)
    if labels:
        px = np.ptp([q[0] for q in pts]) or 1
        py = np.ptp([q[1] for q in pts]) or 1
        cx, cy = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
        for k, (v, p) in enumerate(pts, 1):
            ux, uy = (v - cx) / px, (p - cy) / py
            n = np.hypot(ux, uy) or 1
            ax.scatter([v], [p], s=34, color=pal.ink, zorder=6)
            ax.text(v + 0.075 * px * ux / n, p + 0.075 * py * uy / n, str(k), fontsize=12.5, fontweight="bold",
                    ha="center", va="center", color=pal.ink)
        ax.text(cx, cy, "W", fontsize=14, ha="center", va="center", color=pal.deep(pal.primary, .4) if not pal.outline else pal.ink, zorder=7)
    ax.set_xlim(0, X.max() * 1.15)
    ax.set_ylim(0, Y.max() * 1.15)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def heat_engine(kind="engine", Qh=100.0, Qc=60.0, labels=True, title=None, ax=None, figsize=(3.6, 5), save=None, style=None):
    """
    Heat-engine schematic ("engine"), refrigerator ("refrigerator") or heat pump ("heat_pump").
    The arrows are proportional to the heat and the work.
    """
    pal = get_palette(style)
    (Qh, Qc), _ = read_values(Qh, Qc)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    W = abs(Qh - Qc)
    sc = 1.6 / max(Qh, Qc)
    for y, nm, col in ((3.4, r"$T_h$", pal.secondary), (-3.4, r"$T_c$", pal.primary)):
        ax.add_patch(FancyBboxPatch((-1.5, y - 0.35), 3.0, 0.7, boxstyle="round,pad=0,rounding_size=0.12",
                                    fc=pal.soft(col, 0.3), ec=col, lw=2.2, zorder=2))
        ax.text(0, y, nm, fontsize=15, ha="center", va="center", color=pal.ink)
    ax.add_patch(Circle((0, 0), 0.95, fc=pal.soft(pal.primary, 0.1), ec=pal.ink, lw=2.4, zorder=3))
    ax.text(0, 0, {"engine": "E", "refrigerator": "R", "heat_pump": "HP"}[kind], fontsize=20, ha="center", va="center", color=pal.ink)
    hot_in = kind == "engine"
    def thick(ax, p0, p1, w, col, label):
        ax.annotate("", xy=p1, xytext=p0, zorder=4,
                    arrowprops=dict(arrowstyle=f"simple,head_width={w * 2.4 + 0.1},head_length={w * 2.0 + 0.5},tail_width={w * 1.4}",
                                    fc=col if not pal.outline else pal.bg, ec=col if not pal.outline else pal.ink, lw=1.4, shrinkA=0, shrinkB=0))
        ax.text(p0[0] + 0.55 * np.sign(p0[0] + 1e-9) * 1 + 0.0, (p0[1] + p1[1]) / 2, label, fontsize=13, ha="center", va="center", color=pal.ink)
    d = 1 if hot_in else -1
    thick(ax, (0, 3.0) if hot_in else (0, 1.1), (0, 1.1) if hot_in else (0, 3.0), Qh * sc * 0.3, pal.secondary, "")
    ax.text(-0.9, 2.05, r"$Q_h$", fontsize=14, ha="center", va="center", color=pal.ink)
    thick(ax, (0, -1.1) if hot_in else (0, -3.0), (0, -3.0) if hot_in else (0, -1.1), Qc * sc * 0.3, pal.primary, "")
    ax.text(-0.9, -2.05, r"$Q_c$", fontsize=14, ha="center", va="center", color=pal.ink)
    if hot_in:
        arrow(ax, (0.95, 0), (2.4, 0), pal.ink, lw=2.6 * (0.5 + W * sc / 1.6), ms=16, z=5)
        ax.text(1.75, 0.35, "W", fontsize=14, ha="center", color=pal.ink)
    else:
        arrow(ax, (2.4, 0), (0.95, 0), pal.ink, lw=2.6 * (0.5 + W * sc / 1.6), ms=16, z=5)
        ax.text(1.75, 0.35, "W", fontsize=14, ha="center", color=pal.ink)
    ax.set_xlim(-2.0, 2.8)
    ax.set_ylim(-4.1, 4.1)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def maxwell_boltzmann(T=(300, 600, 1200), mass=28.0, markers=True, title=None, ax=None, figsize=(6, 3.8),
                      save=None, style=None):
    """Maxwell–Boltzmann speed distribution (``mass`` in u). Marks v_p, ⟨v⟩ and v_rms."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="v (m/s)", ylabel="f(v)", yticks=False)
    k, u = 1.380649e-23, 1.66053907e-27
    m = mass * u
    Ts = list(np.atleast_1d(T))
    vmax = 4.2 * np.sqrt(2 * k * max(Ts) / m)
    v = np.linspace(0, vmax, 700)
    cols = pal.series(len(Ts))
    for i, (t, col) in enumerate(zip(Ts, cols)):
        f = 4 * np.pi * (m / (2 * np.pi * k * t)) ** 1.5 * v ** 2 * np.exp(-m * v ** 2 / (2 * k * t))
        ax.plot(v, f, color=col, lw=2.3, zorder=3)
        vp = np.sqrt(2 * k * t / m)
        ax.text(vp * 1.04, f.max(), f"{t:g} K", fontsize=10, color=pal.deep(col, .3), ha="left", va="bottom")
        if markers and i == 0:
            vm = np.sqrt(8 * k * t / (np.pi * m)); vr = np.sqrt(3 * k * t / m)
            for val, lab, yy in ((vp, r"$v_p$", 0), (vm, r"$\langle v\rangle$", 1), (vr, r"$v_{rms}$", 2)):
                fv = 4 * np.pi * (m / (2 * np.pi * k * t)) ** 1.5 * val ** 2 * np.exp(-m * val ** 2 / (2 * k * t))
                ax.plot([val, val], [0, fv], color=pal.tone(0.5), lw=1.1, ls=(0, (3, 3)), zorder=2)
                ax.text(val, -0.05 * f.max() - 0.075 * yy * f.max(), lab, fontsize=10, ha="center", va="top", color=pal.muted, clip_on=False)
    ax.set_xlim(0, vmax)
    ax.set_ylim(0, None)
    finish(fig, created, save)
    return fig, ax


@figure
def quantum_statistics(show=("FD", "BE", "MB"), title=None, ax=None, figsize=(5.6, 3.8), save=None, style=None):
    """Mean occupation versus (E−μ)/k_BT: Fermi–Dirac, Bose–Einstein and Maxwell–Boltzmann."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel=r"$(E-\mu)/k_BT$", ylabel=r"$\langle n\rangle$")
    x = np.linspace(-4, 5, 800)
    xb = np.linspace(0.12, 5, 600)
    cols = {"FD": pal.primary, "BE": pal.secondary, "MB": pal.tone(0.55) if not pal.outline else pal.ink}
    ls = {"FD": "-", "BE": "-", "MB": (0, (4, 3))}
    if "FD" in show:
        ax.plot(x, 1 / (np.exp(x) + 1), color=cols["FD"], lw=2.4, ls=ls["FD"], zorder=3)
        ax.text(-3.9, 0.93, "Fermi–Dirac", fontsize=10.5, color=pal.deep(cols["FD"], .3), ha="left")
    if "BE" in show:
        ax.plot(xb, 1 / np.expm1(xb), color=cols["BE"], lw=2.4, ls=ls["BE"], zorder=3)
        ax.text(0.2, 2.35, "Bose–Einstein", fontsize=10.5, color=pal.deep(cols["BE"], .3), ha="left")
    if "MB" in show:
        ax.plot(x, np.exp(-x), color=cols["MB"], lw=2.0, ls=ls["MB"], zorder=2)
        ax.text(1.6, 0.42, "Maxwell–Boltzmann", fontsize=10.5, color=pal.muted, ha="left")
    ax.axvline(0, color=pal.tone(0.4), lw=1, ls=":", zorder=1)
    ax.set_xlim(-4, 5)
    ax.set_ylim(0, 2.6)
    finish(fig, created, save)
    return fig, ax


@figure
def fermi_dirac(T=(0.0, 0.05, 0.15, 0.3), title=None, ax=None, figsize=(5.4, 3.8), save=None, style=None):
    """Fermi–Dirac function f(E) for several temperatures (``T`` in units of T_F = E_F/k_B)."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel=r"$E/E_F$", ylabel=r"$f(E)$")
    E = np.linspace(0, 2, 1200)
    Ts = list(np.atleast_1d(T))
    cols = pal.series(len(Ts))
    for t, col in zip(Ts, cols):
        f = (E < 1).astype(float) if t == 0 else 1 / (np.exp(np.clip((E - 1) / t, -50, 50)) + 1)
        ax.plot(E, f, color=col, lw=2.3, zorder=3)
        i_ = Ts.index(t)
        ax.text(1.5, 0.95 - 0.1 * i_, f"$T/T_F={t:g}$", fontsize=10, color=pal.deep(col, .3), ha="left", va="center")
        ax.plot([1.38, 1.47], [0.95 - 0.1 * i_] * 2, color=col, lw=2.3)
    ax.axvline(1, color=pal.tone(0.45), lw=1, ls=(0, (4, 3)), zorder=1)
    ax.axhline(0.5, color=pal.tone(0.45), lw=1, ls=":", zorder=1)
    ax.set_xlim(0, 2)
    ax.set_ylim(0, 1.15)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0", r"$E_F$", r"$2E_F$"])
    finish(fig, created, save)
    return fig, ax


@figure
def boltzmann_levels(levels=(0, 1, 2, 3, 4), T=1.0, degeneracy=None, title=None, ax=None, figsize=(5.2, 4),
                     save=None, style=None):
    """Energy levels with population bars p_i ∝ g_i e^{−E_i/k_BT} (energies and T in the same units)."""
    pal = get_palette(style)
    E = np.array([float(np.asarray(getattr(x, "value", x))) for x in levels])
    g = np.ones_like(E) if degeneracy is None else np.asarray(degeneracy, float)
    p = g * np.exp(-(E - E.min()) / T)
    Z = p.sum()
    p /= Z
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    span = np.ptp(E) or 1
    for e, pi, gi in zip(E, p, g):
        ax.plot([0, 1], [e, e], color=pal.ink, lw=2.6, solid_capstyle="round", zorder=3)
        ax.add_patch(Rectangle((1.2, e - 0.03 * span), 2.6 * pi / p.max(), 0.06 * span, fc=pal.strong(pal.primary) if not pal.outline else pal.bg,
                               ec=pal.primary, lw=1.6, zorder=3, hatch="///" if pal.outline else None))
        ax.text(1.2 + 2.6 * pi / p.max() + 0.06, e, f"{pi:.2f}", fontsize=10, va="center", color=pal.muted)
        if gi > 1:
            ax.text(-0.06, e, f"g={gi:g}", fontsize=10, ha="right", va="center", color=pal.muted)
    arrow(ax, (-0.9, E.min() - 0.1 * span), (-0.9, E.max() + 0.2 * span), pal.hairline, lw=1.3, ms=10, z=1)
    ax.text(-0.9, E.max() + 0.25 * span, "E", ha="center", color=pal.muted, fontsize=11)
    ax.text(2.5, E.max() + 0.25 * span, r"$p_i$", ha="center", color=pal.muted, fontsize=12)
    ax.set_xlim(-1.5, 4.4)
    ax.set_ylim(E.min() - 0.15 * span, E.max() + 0.4 * span)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def ising(N=48, T=2.27, J=1.0, field=0.0, sweeps=250, seed=1, title=None, ax=None, figsize=(4.6, 4.6),
          save=None, style=None):
    """Snapshot of the 2D Ising model (Metropolis) at temperature ``T`` (T_c ≈ 2.269 J/k_B)."""
    pal = get_palette(style)
    rng = np.random.default_rng(seed)
    S = rng.choice([-1, 1], size=(N, N))
    ii, jj = np.indices((N, N))
    masks = [((ii + jj) % 2 == 0), ((ii + jj) % 2 == 1)]
    for _ in range(sweeps):
        for msk in masks:
            nb = np.roll(S, 1, 0) + np.roll(S, -1, 0) + np.roll(S, 1, 1) + np.roll(S, -1, 1)
            dE = 2 * S * (J * nb + field)
            flip = (dE <= 0) | (rng.random((N, N)) < np.exp(-np.clip(dE, 0, 50) / max(T, 1e-9)))
            S = np.where(msk & flip, -S, S)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    cm = ListedColormap([pal.bg if pal.outline else pal.soft(pal.secondary, 0.55), pal.ink if pal.outline else pal.primary])
    ax.imshow(S, cmap=cm, interpolation="nearest", vmin=-1, vmax=1)
    ax.add_patch(Rectangle((-0.5, -0.5), N, N, fc="none", ec=pal.ink, lw=1.4))
    finish(fig, created, save)
    return fig, ax


@figure
def random_walk(steps=400, walkers=4, dim=2, seed=3, title=None, ax=None, figsize=(5, 4.6), save=None, style=None):
    """Random walks (2D on a lattice or 1D versus time)."""
    pal = get_palette(style)
    rng = np.random.default_rng(seed)
    cols = pal.series(walkers)
    if dim == 2:
        fig, ax, created = new_canvas(ax, figsize, pal, title)
        for col in cols:
            d = rng.integers(0, 4, steps)
            dx = np.where(d == 0, 1, np.where(d == 1, -1, 0)); dy = np.where(d == 2, 1, np.where(d == 3, -1, 0))
            x, y = np.r_[0, np.cumsum(dx)], np.r_[0, np.cumsum(dy)]
            ax.plot(x, y, color=col, lw=1.4, alpha=0.95, zorder=3, solid_joinstyle="round")
            ax.scatter(x[-1], y[-1], s=30, color=col if not pal.outline else pal.bg, edgecolors=pal.ink, zorder=5)
        ax.scatter([0], [0], s=50, color=pal.ink, zorder=6)
        ax.set_aspect("equal")
        ax.autoscale()
    else:
        fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="n", ylabel="x")
        for col in cols:
            ax.plot(np.r_[0, np.cumsum(rng.choice([-1, 1], steps))], color=col, lw=1.6)
        n = np.arange(steps + 1)
        ax.plot(n, np.sqrt(n), color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)))
        ax.plot(n, -np.sqrt(n), color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)))
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def phase_diagram(substance="generic", labels=True, title=None, ax=None, figsize=(5.2, 4), save=None, style=None):
    """Schematic P–T phase diagram: "generic", "water" (melting with negative slope) or "co2"."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="T", ylabel="P", xticks=False, yticks=False)
    Tt, Pt = {"generic": (3.0, 1.0), "water": (2.4, 0.6), "co2": (3.0, 2.0)}[substance]
    Tc, Pc = {"generic": (8.0, 5.5), "water": (8.0, 5.5), "co2": (7.4, 5.2)}[substance]
    slope = -1.0 if substance == "water" else 1.0
    T = np.linspace(Tt, Tc, 100)
    ax.plot(T, Pt + (Pc - Pt) * ((T - Tt) / (Tc - Tt)) ** 1.8, color=pal.primary, lw=2.4, zorder=3)          # liquid-gas
    Ts = np.linspace(0.0, Tt, 60)
    ax.plot(Ts, Pt * (Ts / Tt) ** 3.2, color=pal.secondary, lw=2.4, zorder=3)                                    # solid-gas
    Tm = np.linspace(Tt, Tt + slope * 0.9, 50)
    Pm = Pt + (np.linspace(0, 1, 50)) * 5.2
    ax.plot(Tt + slope * 0.14 * (Pm - Pt), Pm, color=pal.ink, lw=2.4, zorder=3)                                  # solid-liquid
    ax.scatter([Tt, Tc], [Pt, Pc], s=44, color=pal.ink, zorder=6)
    ax.plot([Tc, Tc + 1.3], [Pc, Pc], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)))
    ax.plot([Tc, Tc], [Pc, Pc + 1.5], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)))
    if labels:
        ax.text(Tt - 0.15, Pt - 0.05, "TP", fontsize=11, ha="right", va="top", color=pal.ink)
        ax.text(Tc + 0.12, Pc - 0.2, "CP", fontsize=11, ha="left", va="top", color=pal.ink)
        ax.text(1.2, 3.8, "solid", fontsize=13, ha="center", color=pal.muted)
        ax.text(5.6, 4.4, "liquid", fontsize=13, ha="center", color=pal.muted)
        ax.text(6.4, 0.7, "gas", fontsize=13, ha="center", color=pal.muted)
        ax.text(Tc + 0.7, Pc + 0.9, "supercritical\nfluid", fontsize=10.5, ha="center", color=pal.muted)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.5)
    finish(fig, created, save)
    return fig, ax
