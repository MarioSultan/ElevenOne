"""
Particles, relativity and nuclear physics: ``feynman``, ``spacetime``,
``radioactive_decay`` and ``binding_energy``.
"""
from __future__ import annotations

import numpy as np

from matplotlib.patches import Circle

from ._core import figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow
from ._draw import wavy, coil

__all__ = ["feynman", "spacetime", "radioactive_decay", "binding_energy"]


# ============================================================================
_PRESETS = {
    "ee_scattering": {
        "lines": [dict(a=(0, 1.6), b=(1.6, 0.8), t="fermion", label=r"$e^-$"), dict(a=(1.6, 0.8), b=(3.2, 1.6), t="fermion", label=r"$e^-$"),
                  dict(a=(0, -1.6), b=(1.6, -0.8), t="fermion", label=r"$e^-$"), dict(a=(1.6, -0.8), b=(3.2, -1.6), t="fermion", label=r"$e^-$"),
                  dict(a=(1.6, 0.8), b=(1.6, -0.8), t="photon", label=r"$\gamma$")],
        "vertices": [(1.6, 0.8), (1.6, -0.8)]},
    "annihilation": {
        "lines": [dict(a=(0, 1.4), b=(1.4, 0), t="fermion", label=r"$e^-$"), dict(a=(0, -1.4), b=(1.4, 0), t="antifermion", label=r"$e^+$"),
                  dict(a=(1.4, 0), b=(3.0, 0), t="photon", label=r"$\gamma^*$"),
                  dict(a=(3.0, 0), b=(4.4, 1.4), t="fermion", label=r"$\mu^-$"), dict(a=(3.0, 0), b=(4.4, -1.4), t="antifermion", label=r"$\mu^+$")],
        "vertices": [(1.4, 0), (3.0, 0)]},
    "compton": {
        "lines": [dict(a=(0, -1.2), b=(1.4, 0), t="fermion", label=r"$e^-$"), dict(a=(0, 1.2), b=(1.4, 0), t="photon", label=r"$\gamma$"),
                  dict(a=(1.4, 0), b=(3.0, 0), t="fermion", label=r"$e^-$"),
                  dict(a=(3.0, 0), b=(4.4, -1.2), t="fermion", label=r"$e^-$"), dict(a=(3.0, 0), b=(4.4, 1.2), t="photon", label=r"$\gamma$")],
        "vertices": [(1.4, 0), (3.0, 0)]},
    "beta_decay": {
        "lines": [dict(a=(0, 0.6), b=(1.5, 0.6), t="fermion", label="d"), dict(a=(1.5, 0.6), b=(3.2, 1.4), t="fermion", label="u"),
                  dict(a=(1.5, 0.6), b=(2.6, -0.5), t="boson", label=r"$W^-$"),
                  dict(a=(2.6, -0.5), b=(4.0, 0.3), t="fermion", label=r"$e^-$"), dict(a=(4.0, -1.3), b=(2.6, -0.5), t="antifermion", label=r"$\bar\nu_e$")],
        "vertices": [(1.5, 0.6), (2.6, -0.5)]},
    "qed_vertex": {
        "lines": [dict(a=(0, -1.2), b=(1.5, 0), t="fermion", label=r"$e^-$"), dict(a=(1.5, 0), b=(3.0, -1.2), t="fermion", label=r"$e^-$"),
                  dict(a=(1.5, 0), b=(1.5, 1.6), t="photon", label=r"$\gamma$")],
        "vertices": [(1.5, 0)]},
    "gluon_exchange": {
        "lines": [dict(a=(0, 1.6), b=(1.6, 0.8), t="fermion", label="q"), dict(a=(1.6, 0.8), b=(3.2, 1.6), t="fermion", label="q"),
                  dict(a=(0, -1.6), b=(1.6, -0.8), t="fermion", label="q"), dict(a=(1.6, -0.8), b=(3.2, -1.6), t="fermion", label="q"),
                  dict(a=(1.6, 0.8), b=(1.6, -0.8), t="gluon", label="g")],
        "vertices": [(1.6, 0.8), (1.6, -0.8)]},
    "higgs": {
        "lines": [dict(a=(0, 1.4), b=(1.4, 0), t="fermion", label="t"), dict(a=(0, -1.4), b=(1.4, 0), t="antifermion", label=r"$\bar t$"),
                  dict(a=(1.4, 0), b=(3.0, 0), t="scalar", label="H"),
                  dict(a=(3.0, 0), b=(4.4, 1.4), t="fermion", label="b"), dict(a=(3.0, 0), b=(4.4, -1.4), t="antifermion", label=r"$\bar b$")],
        "vertices": [(1.4, 0), (3.0, 0)]},
}


def _bez(a, b, bend, n=160):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.hypot(*d) or 1.0
    c = (a + b) / 2 + np.array([-d[1], d[0]]) / L * bend * L
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * a + 2 * (1 - t) * t * c + t ** 2 * b


def _arclen(P):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]


def _tn(P):
    T = np.gradient(P, axis=0)
    T /= (np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-12)
    return T, np.c_[-T[:, 1], T[:, 0]]


def _wavy_path(P, amp, wl, closed=False, lead=0.25):
    s = _arclen(P); L = s[-1]
    k = max(round(L / wl), 1)
    T, N = _tn(P)
    env = np.ones_like(s) if closed else np.clip(np.minimum(s, L - s) / lead, 0, 1)
    return P + N * (amp * np.sin(2 * np.pi * k * s / L) * env)[:, None]


def _coil_path(P, r, wl):
    s = _arclen(P); L = s[-1]
    k = max(round(L / wl), 2)
    th = 2 * np.pi * k * s / L
    T, N = _tn(P)
    return P + T * (-1.6 * r * np.sin(th))[:, None] + N * (r * (1 - np.cos(th)) - r)[:, None]


def _draw_line(ax, pal, P, t, color, lw=2.0, z=3):
    ink = pal.ink
    if t in ("fermion", "antifermion", "plain"):
        ax.plot(P[:, 0], P[:, 1], color=color or ink, lw=lw, zorder=z, solid_capstyle="round")
        if t != "plain":
            j = len(P) // 2
            q, r = P[j], P[min(j + 3, len(P) - 1)]
            d = (r - q) / (np.hypot(*(r - q)) + 1e-12) * (-1 if t == "antifermion" else 1)
            arrow(ax, q - d * 0.07, q + d * 0.07, color or ink, lw=lw, ms=15, z=z + 2)
    elif t in ("photon", "boson"):
        W = _wavy_path(P, 0.1, 0.3)
        ax.plot(W[:, 0], W[:, 1], color=color or pal.secondary, lw=lw, zorder=z, solid_capstyle="round")
    elif t == "gluon":
        C = _coil_path(P, 0.1, 0.2)
        ax.plot(C[:, 0], C[:, 1], color=color or pal.secondary, lw=lw * 0.9, zorder=z)
    elif t == "scalar":
        ax.plot(P[:, 0], P[:, 1], color=color or pal.secondary, lw=lw, ls=(0, (4, 3)), zorder=z)
    else:
        raise ValueError(f"Unknown line type: {t!r} (fermion, antifermion, photon, boson, gluon, scalar, plain)")


@figure
def feynman(diagram="ee_scattering", vertices=None, lines=None, loops=None, blobs=None, texts=None,
            vertex_dots=True, time_axis=True, title=None, ax=None, figsize=(5.6, 3.8), save=None, style=None):
    r"""
    Feynman diagram (time runs to the right).

    Presets: "ee_scattering", "annihilation", "compton", "beta_decay", "qed_vertex", "gluon_exchange", "higgs".

    Custom diagram (with named vertices)::

        feynman(vertices={"a": (0, 1), "b": (1.5, 0), "c": (3, 1), "d": (1.5, -1.5)},
                lines=[("a", "b", "fermion", r"$e^-$"),
                       ("b", "c", "photon", r"$\gamma$"),
                       ("b", "d", "fermion", r"$e^-$"),
                       dict(a="c", b=(4.2, 1.8), t="fermion", label=r"$\mu^-$", bend=0.2, momentum="p")],
                loops=[dict(t="photon", center=(1.5, 0.9), r=0.4)],
                blobs=[dict(pos=(0, 0), r=0.4, label="p", fill="primary")])

    Lines: tuple ``(a, b, type, label)`` or dict with ``a, b, t, label, color, bend (curvature),
    momentum (text with arrow), label_side (±1), label_offset``. Types: fermion, antifermion, photon,
    boson, gluon, scalar, plain. ``a``/``b`` are vertex names or coordinates.
    """
    pal = get_palette(style)
    vdict = dict(vertices or {})
    if lines is None:
        if diagram not in _PRESETS:
            raise ValueError(f"diagram: {sorted(_PRESETS)} o 'lines=[...]'")
        spec = _PRESETS[diagram]
        lines = spec["lines"]
        vdict = {f"v{i}": v for i, v in enumerate(spec["vertices"])}
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    ink = pal.ink
    R = lambda p: np.asarray(vdict[p] if isinstance(p, str) else p, float)
    pts, ends = [], {}
    norm = []
    for L in lines:
        if isinstance(L, dict):
            d = dict(L)
            d.setdefault("t", d.pop("type", "fermion"))
        else:
            d = dict(a=L[0], b=L[1], t=L[2] if len(L) > 2 else "fermion", label=L[3] if len(L) > 3 else None)
        norm.append(d)
        for key in ("a", "b"):
            p = R(d[key])
            pts.append(p)
            ends[tuple(np.round(p, 6))] = ends.get(tuple(np.round(p, 6)), 0) + 1
    for d in norm:
        a, b = R(d["a"]), R(d["b"])
        P = _bez(a, b, d.get("bend", 0.0))
        t = d["t"]
        col = d.get("color")
        if col is not None and not pal.outline:
            col = {"primary": pal.primary, "secondary": pal.secondary, "ink": ink, "muted": pal.muted}.get(col, col)
        elif pal.outline:
            col = ink
        _draw_line(ax, pal, P, t, col)
        T, N = _tn(P)
        j = len(P) // 2
        side = d.get("label_side", 1)
        n = N[j] * side
        if d.get("label_side") is None and n[1] < -0.2 and abs(T[j][0]) > 0.3:
            n = -n
        off = d.get("label_offset", 0.27 + (0.12 if t in ("photon", "boson", "gluon") else 0))
        if d.get("label"):
            lc = ink if t in ("fermion", "antifermion", "plain") else (pal.deep(pal.secondary, .25) if not pal.outline else ink)
            ax.text(*(P[j] + n * off), d["label"], fontsize=14, ha="center", va="center", color=lc, zorder=8)
        if d.get("momentum"):
            q = P[j] - n * 0.38
            arrow(ax, q - T[j] * 0.3, q + T[j] * 0.3, pal.tone(0.55), lw=1.4, ms=11, z=6)
            ax.text(*(q - n * 0.2), d["momentum"], fontsize=11.5, ha="center", va="center", color=pal.muted, zorder=8)
    for lp in (loops or []):
        c = np.asarray(lp["center"], float)
        r = lp.get("r", 0.45)
        th = np.linspace(0, 2 * np.pi, 220)
        P = c + r * np.c_[np.cos(th), np.sin(th)]
        t = lp.get("t", "photon")
        col = lp.get("color")
        if t in ("photon", "boson"):
            W = _wavy_path(P, 0.07, 2 * np.pi * r / max(round(2 * np.pi * r / 0.3), 3), closed=True)
            ax.plot(W[:, 0], W[:, 1], color=col or (pal.secondary if not pal.outline else ink), lw=2.0, zorder=3)
        elif t == "gluon":
            C = _coil_path(P, 0.08, 0.2)
            ax.plot(C[:, 0], C[:, 1], color=col or (pal.secondary if not pal.outline else ink), lw=1.8, zorder=3)
        else:
            ax.plot(P[:, 0], P[:, 1], color=col or ink, lw=2.0, zorder=3)
            if t in ("fermion", "antifermion"):
                q = P[0]; d_ = np.array([0.0, 1.0]) * (1 if t == "fermion" else -1)
                arrow(ax, q - d_ * 0.07, q + d_ * 0.07, ink, lw=2.0, ms=15, z=5)
        pts += [c + r, c - r]
        if lp.get("label"):
            ax.text(c[0], c[1] + r + 0.3, lp["label"], fontsize=13, ha="center", color=ink)
    for bl in (blobs or []):
        c = np.asarray(bl["pos"], float); r = bl.get("r", 0.4)
        fc = bl.get("fill", "primary")
        fcol = "none" if fc in (None, "none") else (pal.bg if pal.outline else pal.soft({"primary": pal.primary, "secondary": pal.secondary}.get(fc, fc), 0.35))
        ax.add_patch(Circle(c, r, fc=fcol, ec=ink, lw=2.2, zorder=6, hatch="////" if (bl.get("hatch") or pal.outline) else None))
        if bl.get("label"):
            ax.text(*c, bl["label"], fontsize=13, ha="center", va="center", color=ink, zorder=8)
        pts += [c + r, c - r]
    for tx in (texts or []):
        ax.text(*R(tx["pos"]), tx["s"], fontsize=tx.get("fs", 13), ha="center", va="center", color=ink, zorder=8)
        pts.append(R(tx["pos"]))
    show_dots = vertex_dots if isinstance(vertex_dots, (list, tuple)) else (list(vdict) if vertex_dots else [])
    for nm in show_dots:
        v = np.asarray(vdict[nm], float)
        if ends.get(tuple(np.round(v, 6)), 0) >= 2:
            ax.scatter(*v, s=34, color=ink, zorder=7)
    Pa = np.array(pts)
    x0, x1 = Pa[:, 0].min(), Pa[:, 0].max()
    y0 = Pa[:, 1].min()
    if time_axis:
        arrow(ax, (x0, y0 - 0.55), (x0 + 0.9, y0 - 0.55), pal.tone(0.55), lw=1.4, ms=11, z=1)
        ax.text(x0 + 1.0, y0 - 0.55, "t", fontsize=12, va="center", color=pal.muted, style="italic")
    set_extent(ax, [x0 - 0.6, x1 + 0.7], [y0 - 0.95, Pa[:, 1].max() + 0.6], 0.0)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def spacetime(beta=0.5, events=None, light_cone=True, hyperbolas=True, boosted=True, extent=4.0, title=None, ax=None,
              figsize=(5, 5), save=None, style=None):
    """
    Minkowski diagram (x horizontal, ct vertical): light cone, invariant hyperbolas and the
    (x', ct') axes of an observer with velocity ``beta`` = v/c. ``events``: dict {"A": (x, ct)}.
    """
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    L = extent
    if light_cone:
        ax.fill([0, L, L, -L, -L, 0], [0, L, L * 0 + L, L, L, 0], color=pal.soft(pal.primary, 0.1), zorder=0) if False else None
        for sgn in (-1, 1):
            ax.plot([0, sgn * L], [0, L], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, zorder=3, ls=(0, (6, 2)))
            ax.plot([0, sgn * L], [0, -L], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, zorder=3, ls=(0, (6, 2)))
        ax.text(L * 0.75, L * 0.9, "light", fontsize=10.5, color=pal.muted, ha="center", rotation=0)
        ax.text(0, L * 0.55, "future", fontsize=11, ha="center", color=pal.muted)
        ax.text(0, -L * 0.55, "past", fontsize=11, ha="center", color=pal.muted)
        ax.text(L * 0.62, 0.15, "elsewhere", fontsize=11, ha="center", color=pal.muted)
        ax.text(-L * 0.62, 0.15, "elsewhere", fontsize=11, ha="center", color=pal.muted)
    arrow(ax, (-L, 0), (L, 0), pal.ink, lw=1.8, ms=12, z=2)
    arrow(ax, (0, -L), (0, L), pal.ink, lw=1.8, ms=12, z=2)
    ax.text(L, -0.25, "x", fontsize=13, ha="right", va="top", color=pal.ink)
    ax.text(0.15, L, "ct", fontsize=13, ha="left", va="top", color=pal.ink)
    if hyperbolas:
        u = np.linspace(-1.7, 1.7, 200)
        for s in (1, 2, 3):
            ax.plot(s * np.sinh(u), s * np.cosh(u), color=pal.tone(0.4), lw=1.0, ls=":", zorder=1)
            ax.plot(s * np.sinh(u), -s * np.cosh(u), color=pal.tone(0.4), lw=1.0, ls=":", zorder=1)
            ax.plot(s * np.cosh(u), s * np.sinh(u), color=pal.tone(0.4), lw=1.0, ls=":", zorder=1)
            ax.plot(-s * np.cosh(u), s * np.sinh(u), color=pal.tone(0.4), lw=1.0, ls=":", zorder=1)
    if boosted and beta:
        col = pal.primary if not pal.outline else pal.ink
        ax.plot([-L * beta, L * beta], [-L, L], color=col, lw=2.2, zorder=4)       # ct'
        ax.plot([-L, L], [-L * beta, L * beta], color=col, lw=2.2, zorder=4)       # x'
        e = L * 0.97
        arrow(ax, (e * beta * 0.9, e * 0.9), (e * beta, e), col, lw=2.2, ms=12, z=5)
        arrow(ax, (e * 0.9, e * beta * 0.9), (e, e * beta), col, lw=2.2, ms=12, z=5)
        ax.text(e * beta + 0.1, e + 0.0, "ct'", fontsize=13, color=pal.deep(col, .3), ha="left", va="center")
        ax.text(e + 0.0, e * beta - 0.25, "x'", fontsize=13, color=pal.deep(col, .3), ha="right", va="top")
        ax.text(-L * 0.95, L * 0.1, rf"$\beta={beta:g}$", fontsize=11, color=pal.muted, ha="left")
    for nm, (x, t) in (events or {}).items():
        ax.scatter([x], [t], s=44, color=pal.ink, zorder=7)
        ax.text(x + 0.15, t + 0.15, nm, fontsize=13, fontweight="bold", color=pal.ink)
    ax.set_xlim(-L * 1.05, L * 1.05)
    ax.set_ylim(-L * 1.05, L * 1.05)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def radioactive_decay(half_life=1.0, N0=1.0, n_half=5, show_mean_life=True, title=None, ax=None, figsize=(5.6, 3.8),
                      save=None, style=None):
    """Decay law N(t)=N₀e^{−λt}: marks the half-lives and the mean lifetime τ."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="t", ylabel="N")
    T = half_life
    t = np.linspace(0, (n_half + 0.4) * T, 500)
    lam = np.log(2) / T
    ax.plot(t, N0 * np.exp(-lam * t), color=pal.primary, lw=2.6, zorder=3)
    for k in range(1, n_half + 1):
        ax.plot([0, k * T], [N0 / 2 ** k] * 2, color=pal.tone(0.45), lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.plot([k * T] * 2, [0, N0 / 2 ** k], color=pal.tone(0.45), lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.scatter([k * T], [N0 / 2 ** k], s=26, color=pal.ink, zorder=5)
    ax.set_xticks([k * T for k in range(0, n_half + 1)])
    ax.set_xticklabels(["0"] + [rf"{k}$T_{{1/2}}$" for k in range(1, n_half + 1)])
    ax.set_yticks([N0 / 2 ** k for k in range(0, n_half + 1)])
    ax.set_yticklabels([r"$N_0$"] + [rf"$N_0/{2 ** k}$" for k in range(1, n_half + 1)])
    if show_mean_life:
        tau = 1 / lam
        ax.plot([tau, tau], [0, N0 / np.e], color=pal.secondary if not pal.outline else pal.ink, lw=1.4, ls=(0, (4, 3)), zorder=2)
        ax.scatter([tau], [N0 / np.e], s=30, color=pal.secondary if not pal.outline else pal.ink, zorder=6)
        ax.text(tau + 0.05 * T, N0 / np.e + 0.03 * N0, r"$\tau$ ($N_0/e$)", fontsize=10.5, color=pal.deep(pal.secondary, .3))
    ax.set_xlim(0, t[-1]); ax.set_ylim(0, N0 * 1.06)
    finish(fig, created, save)
    return fig, ax


@figure
def binding_energy(mark=True, fusion_fission=True, title=None, ax=None, figsize=(6.2, 3.9), save=None, style=None):
    """Binding energy per nucleon B/A versus A (semi-empirical mass formula) with key nuclei."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="mass number A", ylabel="B/A (MeV)")
    A = np.arange(4, 260, dtype=float)
    Z = A / (1.98 + 0.0155 * A ** (2 / 3))
    av, as_, ac, aa = 15.75, 17.8, 0.711, 23.7
    B = av * A - as_ * A ** (2 / 3) - ac * Z * (Z - 1) / A ** (1 / 3) - aa * (A - 2 * Z) ** 2 / A
    ax.plot(A, B / A, color=pal.primary, lw=2.5, zorder=3)
    pts = {"⁴He": (4, 7.074), "¹²C": (12, 7.680), "¹⁶O": (16, 7.976), "⁵⁶Fe": (56, 8.790), "²³⁵U": (235, 7.591), "²H": (2, 1.112)}
    if mark:
        for nm, (a, b) in pts.items():
            ax.scatter([a], [b], s=34, color=pal.ink, zorder=6)
            dy, ha = (0.45, "center") if nm not in ("²³⁵U", "²H") else (-0.7, "center")
            ax.text(a, b + dy, nm, fontsize=10.5, ha=ha, color=pal.ink)
    if fusion_fission:
        ax.annotate("fusion", xy=(22, 8.0), xytext=(6, 5.0), fontsize=11, color=pal.deep(pal.secondary, .3), ha="center",
                    arrowprops=dict(arrowstyle="-|>", color=pal.secondary if not pal.outline else pal.ink, lw=1.8))
        ax.annotate("fission", xy=(150, 8.4), xytext=(228, 6.2), fontsize=11, color=pal.deep(pal.secondary, .3), ha="center",
                    arrowprops=dict(arrowstyle="-|>", color=pal.secondary if not pal.outline else pal.ink, lw=1.8))
    ax.set_xlim(0, 260); ax.set_ylim(0, 9.8)
    finish(fig, created, save)
    return fig, ax
