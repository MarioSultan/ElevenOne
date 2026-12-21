"""
Waves and optics: ``wave``, ``standing_wave``, ``snell``, ``lens``, ``mirror``,
``prism_dispersion``, ``diffraction``, ``spectrum`` and ``blackbody``.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle, Circle

from ._core import (figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow,
                    dimension_line, mix, read_values)
from ._draw import arc_text, box_label, wavelength_to_rgb

__all__ = ["wave", "standing_wave", "snell", "lens", "mirror", "prism_dispersion", "diffraction",
           "spectrum", "blackbody"]


# ============================================================================
@figure
def wave(amplitude=1.0, wavelength=2.0, cycles=2.5, kind="transverse", annotate=True, title=None,
         ax=None, figsize=(6.5, 2.7), save=None, style=None):
    """Wave with λ, amplitude and propagation direction. ``kind`` = "transverse" | "longitudinal"."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    A, lam = amplitude, wavelength
    L = cycles * lam
    x = np.linspace(0, L, 600)
    if kind == "transverse":
        y = A * np.sin(2 * np.pi * x / lam)
        arrow(ax, (-0.2, 0), (L + 0.4, 0), pal.tone(0.5), lw=1.2, ms=10, z=1)
        ax.plot(x, y, color=pal.primary, lw=2.5, zorder=3)
        if annotate:
            xc = lam / 4
            dimension_line(ax, (xc, A * 1.25), (xc + lam, A * 1.25), r"$\lambda$", pal, offset=0.0, side=1) if False else None
            arrow(ax, (xc, A * 1.35), (xc + lam, A * 1.35), pal.secondary, lw=1.5, ms=10, style="<|-|>", z=5)
            ax.plot([xc, xc], [A, A * 1.45], color=pal.tone(0.5), lw=1, ls=":")
            ax.plot([xc + lam] * 2, [A, A * 1.45], color=pal.tone(0.5), lw=1, ls=":")
            box_label(ax, (xc + lam / 2, A * 1.35), r"$\lambda$", pal, fs=13, color=pal.deep(pal.secondary, .3))
            xa = 3 * lam / 4 + lam
            arrow(ax, (xa, 0), (xa, -A), pal.secondary, lw=1.5, ms=10, style="<|-|>", z=5)
            ax.text(xa + 0.08, -A / 2, "A", fontsize=12.5, color=pal.deep(pal.secondary, .3), va="center")
            arrow(ax, (L * 0.6, -A * 1.75), (L * 0.6 + lam * 0.6, -A * 1.75), pal.ink, lw=2, ms=12, z=5)
            ax.text(L * 0.6 + lam * 0.3, -A * 1.95, r"$\vec{v}$", fontsize=12.5, ha="center", va="top", color=pal.ink)
        ax.set_ylim(-A * 2.2, A * 1.7)
    else:
        n = 60
        u = np.linspace(0, L, int(round(24 * cycles)))
        xs = u + 0.28 * lam / (2 * np.pi) * np.sin(2 * np.pi * u / lam) * (-1)
        for xx in xs:
            ax.plot([xx, xx], [-A, A], color=pal.primary, lw=1.4, zorder=3)
        if annotate:
            xc = [x_ for x_ in np.linspace(0, L, 400)]
            dens = np.gradient(xs)
            ic = int(np.argmin(dens)); ir = int(np.argmax(dens))
            ax.text(xs[ic], A * 1.25, "compression", fontsize=10, ha="center", color=pal.muted)
            ax.text(xs[ir], A * 1.25, "rarefaction", fontsize=10, ha="center", color=pal.muted)
            arrow(ax, (L * 0.55, -A * 1.5), (L * 0.55 + lam * 0.6, -A * 1.5), pal.ink, lw=2, ms=12, z=5)
        ax.set_ylim(-A * 2.0, A * 1.7)
    ax.set_xlim(-0.4, L + 0.7)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def standing_wave(harmonics=(1, 2, 3), length=1.0, nodes=True, envelope=True, title=None, ax=None,
                  figsize=(6, 4), save=None, style=None):
    """Standing waves on a fixed string: harmonics ``n``, nodes (●) and antinodes."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    hs = list(harmonics)
    x = np.linspace(0, length, 400)
    cols = pal.series(len(hs))
    for i, (n, col) in enumerate(zip(hs, cols)):
        y0 = -i * 1.1
        if envelope:
            ax.plot(x, y0 + 0.4 * np.sin(n * np.pi * x / length), color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
            ax.plot(x, y0 - 0.4 * np.sin(n * np.pi * x / length), color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
        ax.plot(x, y0 + 0.4 * np.sin(n * np.pi * x / length) * np.cos(0.6), color=col, lw=2.4, zorder=3)
        if nodes:
            xn = np.arange(n + 1) * length / n
            ax.scatter(xn, [y0] * len(xn), s=34, color=pal.ink, zorder=5)
        ax.text(-0.06 * length, y0, f"n={n}", fontsize=11.5, ha="right", va="center", color=pal.ink)
        ax.text(length * 1.05, y0, rf"$\lambda={2 if n == 1 else 2}L/{n}$" if n > 1 else r"$\lambda=2L$", fontsize=10.5,
                ha="left", va="center", color=pal.muted)
    ax.plot([0, 0], [-(len(hs) - 1) * 1.1 - 0.6, 0.6], color=pal.ink, lw=2.4, zorder=4)
    ax.plot([length] * 2, [-(len(hs) - 1) * 1.1 - 0.6, 0.6], color=pal.ink, lw=2.4, zorder=4)
    ax.set_xlim(-0.3 * length, 1.5 * length)
    ax.set_ylim(-(len(hs) - 1) * 1.1 - 0.8, 0.8)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def snell(n1=1.0, n2=1.5, theta1=40.0, title=None, ax=None, figsize=(5.2, 4.6), save=None, style=None):
    """Refraction and reflection (Snell's law). Detects total internal reflection."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    th1 = np.radians(theta1)
    s2 = n1 * np.sin(th1) / n2
    tir = abs(s2) > 1
    th2 = np.arcsin(s2) if not tir else None
    R = 2.2
    ax.add_patch(Rectangle((-R, -R), 2 * R, R, fc=pal.soft(pal.primary, 0.18), ec="none", zorder=0))
    ax.plot([-R, R], [0, 0], color=pal.ink, lw=2, zorder=2)
    ax.plot([0, 0], [-R, R], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=1)
    inc = np.array([-np.sin(th1), np.cos(th1)]) * R
    arrow(ax, inc, inc * 0.42, pal.primary, lw=2.4, ms=14, z=5)
    ax.plot([inc[0], 0], [inc[1], 0], color=pal.primary, lw=2.4, zorder=4)
    refl = np.array([np.sin(th1), np.cos(th1)]) * R
    ax.plot([0, refl[0]], [0, refl[1]], color=pal.secondary, lw=2 if tir else 1.5, ls="-" if tir else (0, (4, 3)), zorder=4)
    arrow(ax, refl * 0.4, refl * 0.55, pal.secondary, lw=2, ms=12, z=5)
    arc_text(ax, (0, 0), 0.8, 90 - theta1 + 0, 90, rf"$\theta_1$", pal.ink, rt=1.45) if False else None
    arc_text(ax, (0, 0), 0.9, 90, 90 + theta1, r"$\theta_1$", pal.deep(pal.primary, .3), rt=1.35)
    if not tir:
        t = np.array([np.sin(th2), -np.cos(th2)]) * R
        ax.plot([0, t[0]], [0, t[1]], color=pal.primary, lw=2.4, zorder=4)
        arrow(ax, t * 0.4, t * 0.6, pal.primary, lw=2.4, ms=14, z=5)
        arc_text(ax, (0, 0), 0.9, -90, -90 + np.degrees(th2), r"$\theta_2$", pal.deep(pal.primary, .3), rt=1.4)
    else:
        ax.text(0.3, -1.1, rf"total internal reflection" + "\n" + rf"$\theta_c={np.degrees(np.arcsin(n2 / n1)):.1f}^\circ$" if n1 > n2 else "total internal reflection",
                fontsize=11, color=pal.muted, ha="left")
    ax.text(-R + 0.1, R - 0.25, f"$n_1={n1:g}$", fontsize=13, color=pal.ink, ha="left")
    ax.text(-R + 0.1, -R + 0.25, f"$n_2={n2:g}$", fontsize=13, color=pal.ink, ha="left")
    ax.set_xlim(-R, R)
    ax.set_ylim(-R, R)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
def _ray(ax, pts, col, pal, lw=1.8, dashed_from=None):
    P = np.array(pts)
    ax.plot(P[:, 0], P[:, 1], color=col, lw=lw, zorder=4, solid_capstyle="round")


@figure
def lens(f=2.0, s=5.0, h=1.0, rays=True, title=None, ax=None, figsize=(7.2, 3.6), save=None, style=None):
    """
    Thin lens. ``f>0`` converging, ``f<0`` diverging; object at distance ``s``
    and height ``h``. Draws the 3 principal rays and computes the image (real/virtual).
    """
    pal = get_palette(style)
    (f, s, h), unit = read_values(f, s, h)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    den = 1 / f - 1 / s
    si = 1 / den if abs(den) > 1e-9 else np.inf
    m = -si / s if np.isfinite(si) else np.nan
    hi = m * h
    Hl = max(abs(h), abs(hi) if np.isfinite(hi) else 0, 1.0) * 1.25
    Hl = min(Hl, 3 * abs(h) + 1)
    xr = min(max(si if np.isfinite(si) else 0, 2 * abs(f), s) * 1.08 + 0.5, 4.5 * max(s, abs(f)))
    xl = -max(s, abs(si) if (np.isfinite(si) and si < 0) else 0) * 1.15 - 0.4
    ax.plot([xl, xr], [0, 0], color=pal.tone(0.55), lw=1.2, zorder=1)
    ax.plot([0, 0], [-Hl, Hl], color=pal.ink, lw=2.2, zorder=3)
    ang = 1 if f > 0 else -1
    for yy in (Hl, -Hl):
        d = np.sign(yy)
        for sx in (-1, 1):
            ax.plot([0, sx * 0.18], [yy, yy - d * ang * 0.28 * 1], color=pal.ink, lw=2.2, zorder=3) if False else None
        ax.plot([-0.16, 0, 0.16] if f > 0 else [-0.16, 0, 0.16], [yy - d * 0.2 * (1 if f > 0 else -1) * 1, yy, yy - d * 0.2 * (1 if f > 0 else -1) * 1],
                color=pal.ink, lw=2.2, zorder=3)
    for xx, lab in ((f, "F'"), (-f, "F")):
        ax.scatter([xx], [0], s=24, color=pal.ink, zorder=5)
        ax.text(xx, -0.28 * max(abs(h), 0.6), lab, fontsize=11.5, ha="center", va="top", color=pal.ink)
    # object
    arrow(ax, (-s, 0), (-s, h), pal.ink, lw=2.8, ms=14, z=6)
    ax.text(-s, -0.28 * max(abs(h), 0.6), "O", fontsize=11.5, ha="center", va="top", color=pal.ink)
    cols = pal.series(3)
    ytop = h
    # ray 1: parallel -> passes through F'
    d1 = np.sign(f) * np.array([f, -h])
    t1 = (xr - 0) / d1[0]
    _ray(ax, [(-s, h), (0, h)], cols[0], pal)
    _ray(ax, [(0, h), (xr, h + d1[1] / d1[0] * xr)], cols[0], pal)
    if f < 0:
        _ray(ax, [(0, h), (f, 0)], cols[0], pal)
        ax.lines[-1].set_linestyle((0, (4, 3)))
    # ray 2: through the centre
    sl = -h / s
    _ray(ax, [(-s, h), (xr, h + (-h / -s) * 0 + (-h / s) * (xr + s) * (-1) * (-1))], cols[1], pal) if False else None
    _ray(ax, [(-s, h), (xr, h - h / s * (xr + s))], cols[1], pal)
    # ray 3: aimed at the front focus
    yl = -h * f / (s - f) if abs(s - f) > 1e-9 else None
    if yl is not None:
        _ray(ax, [(-s, h), (0, yl)], cols[2], pal)
        _ray(ax, [(0, yl), (xr, yl)], cols[2], pal)
        if f < 0:
            pass
    if np.isfinite(si):
        virtual = si < 0
        xi = si
        # virtual extensions (backwards)
        if virtual:
            for col, (p0, yv) in zip(cols, [((0, h), None), ((0, 0), None), ((0, yl), None)]):
                pass
            for col, p0 in zip(cols, [(0, h), (0, 0), (0, yl if yl is not None else 0)]):
                ax.plot([p0[0], xi], [p0[1], hi], color=col, lw=1.4, ls=(0, (4, 3)), zorder=3)
        ax.annotate("", xy=(xi, hi), xytext=(xi, 0), zorder=6,
                    arrowprops=dict(arrowstyle="-|>", color=pal.secondary if not pal.outline else pal.ink, lw=2.8,
                                    mutation_scale=14, shrinkA=0, shrinkB=0, ls="--" if virtual else "-"))
        ax.text(xi, (-0.28 if hi > 0 else 0.28) * max(abs(h), 0.6), "I", fontsize=11.5, ha="center",
                va="top" if hi > 0 else "bottom", color=pal.deep(pal.secondary, .3))
        info = f"s' = {si:.3g}{(' ' + unit.symbol) if unit else ''} ({'virtual' if virtual else 'real'}),  m = {m:.3g}"
        ax.text(xr, Hl * 1.02, info, fontsize=10, color=pal.muted, ha="right", va="bottom")
    ax.set_xlim(xl, xr)
    ax.set_ylim(-Hl * 1.15, Hl * 1.25)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def mirror(f=2.0, s=5.0, h=1.0, title=None, ax=None, figsize=(7.2, 3.6), save=None, style=None):
    """Spherical mirror: ``f>0`` concave, ``f<0`` convex. Principal rays and image."""
    pal = get_palette(style)
    (f, s, h), unit = read_values(f, s, h)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    den = 1 / f - 1 / s
    si = 1 / den if abs(den) > 1e-9 else np.inf
    m = -si / s if np.isfinite(si) else np.nan
    hi = m * h
    Hl = min(max(abs(h), abs(hi) if np.isfinite(hi) else 0, 1.0) * 1.3, 3 * abs(h) + 1)
    xl = -max(s, si if np.isfinite(si) and si > 0 else 0) * 1.15 - 0.4
    xr = max(1.0, abs(f), (-si if (np.isfinite(si) and si < 0) else 0)) * 1.4 + 0.3
    ax.plot([xl, xr], [0, 0], color=pal.tone(0.55), lw=1.2, zorder=1)
    yy = np.linspace(-Hl, Hl, 120)
    Rm = 2 * abs(f)
    xm = (Rm - np.sqrt(np.maximum(Rm ** 2 - yy ** 2, 0))) * (-1 if f > 0 else 1) * 0 + (np.sign(-f)) * (Rm - np.sqrt(np.maximum(Rm ** 2 - yy ** 2, 0)))
    xm = -np.sign(f) * (Rm - np.sqrt(np.maximum(Rm ** 2 - yy ** 2, 0))) * 0.55
    ax.plot(xm, yy, color=pal.ink, lw=2.6, zorder=3)
    for y0 in np.linspace(-Hl, Hl, 20):
        x0 = -np.sign(f) * (Rm - np.sqrt(max(Rm ** 2 - y0 ** 2, 0))) * 0.55
        ax.plot([x0, x0 + 0.22], [y0, y0 + 0.18], color=pal.ink, lw=1, zorder=2)
    for xx, lab in ((-f, "F"), (-2 * f, "C")):
        ax.scatter([xx], [0], s=24, color=pal.ink, zorder=5)
        ax.text(xx, -0.3 * max(abs(h), 0.6), lab, fontsize=11.5, ha="center", va="top", color=pal.ink)
    arrow(ax, (-s, 0), (-s, h), pal.ink, lw=2.8, ms=14, z=6)
    cols = pal.series(3)
    xm0 = 0.0
    # 1: parallel
    d1 = np.sign(f) * np.array([-f, -h])
    ext = abs(xl)
    _ray(ax, [(-s, h), (0, h)], cols[0], pal)
    _ray(ax, [(0, h), (d1[0] / d1[1] * (-1) * 0 + (0 + d1[0] / abs(d1[1]) * (Hl * 1.5)) if False else (d1[0] / d1[1] * (Hl * 2 * np.sign(d1[1]) * 1) , h + np.sign(d1[1]) * Hl * 2))], cols[0], pal) if False else None
    t = (xl - 0) / d1[0]
    _ray(ax, [(0, h), (xl, h + d1[1] * t)] if abs(h + d1[1] * t) < Hl * 4 else [(0, h), (0 + d1[0] * 3, h + d1[1] * 3)], cols[0], pal)
    if f < 0:
        _ray(ax, [(0, h), (-f, 0)], cols[0], pal)
        ax.lines[-1].set_linestyle((0, (4, 3)))
    # 3: to the vertex
    _ray(ax, [(-s, h), (0, 0), (xl, -h * (-xl) / s * 1)], cols[1], pal)
    # 2: through the focus
    ym = -h * f / (s - f) if abs(s - f) > 1e-9 else None
    if ym is not None:
        _ray(ax, [(-s, h), (0, ym), (xl, ym)], cols[2], pal)
    if np.isfinite(si):
        xi = -si
        virtual = si < 0
        if virtual:
            for col, p0 in zip(cols, [(0, h), (0, 0), (0, ym if ym is not None else 0)]):
                ax.plot([p0[0], xi], [p0[1], hi], color=col, lw=1.4, ls=(0, (4, 3)), zorder=3)
        ax.annotate("", xy=(xi, hi), xytext=(xi, 0), zorder=6,
                    arrowprops=dict(arrowstyle="-|>", color=pal.secondary if not pal.outline else pal.ink, lw=2.8,
                                    mutation_scale=14, shrinkA=0, shrinkB=0, ls="--" if virtual else "-"))
        ax.text(xl + 0.1, Hl * 1.0, f"s' = {si:.3g} ({'virtual' if virtual else 'real'}),  m = {m:.3g}", fontsize=10,
                color=pal.muted, ha="left", va="bottom")
    ax.set_xlim(xl, xr)
    ax.set_ylim(-Hl * 1.15, Hl * 1.25)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
def _refract(d, nrm, n1, n2):
    d = d / np.linalg.norm(d)
    c = -nrm @ d
    r = n1 / n2
    k = 1 - r ** 2 * (1 - c ** 2)
    if k < 0:
        return None
    return r * d + (r * c - np.sqrt(k)) * nrm


@figure
def prism_dispersion(apex=60.0, incidence=50.0, n_red=1.50, n_blue=1.54, title=None, ax=None,
                     figsize=(6.4, 4.2), save=None, style=None):
    """Dispersion of white light in a prism (red to violet, with increasing ``n``)."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    A = np.radians(apex)
    side = 3.0
    P = np.array([[-side / 2, 0], [side / 2, 0], [0, side * np.sin(A) * 0 + side / 2 / np.tan(A / 2)]])
    ax.add_patch(Polygon(P, closed=True, fc=pal.soft(pal.primary, 0.12), ec=pal.ink, lw=2.2, zorder=2))
    a0, a1 = P[0], P[2]
    e = (a1 - a0) / np.linalg.norm(a1 - a0)
    nL = np.array([-e[1], e[0]])
    nL = nL if nL[0] < 0 else -nL                              # outward normal of the left face
    c = (a0 + a1) / 2
    ti = np.radians(incidence)
    dir_in = -(nL * np.cos(ti)) + e * np.sin(ti) * (-1)
    dir_in = -nL * np.cos(ti) + e * np.sin(ti) * -1 * -1
    dir_in /= np.linalg.norm(dir_in)
    start = c - dir_in * 2.4
    ax.plot([start[0], c[0]], [start[1], c[1]], color=pal.ink, lw=2.4, zorder=4)
    arrow(ax, start, start + dir_in * 1.3, pal.ink, lw=2.4, ms=13, z=5)
    b0, b1 = P[2], P[1]
    eR = (b1 - b0) / np.linalg.norm(b1 - b0)
    nR = np.array([-eR[1], eR[0]])
    nR = nR if nR[0] > 0 else -nR
    wls = np.linspace(700, 400, 7)
    for wl in wls:
        n = np.interp(wl, [400, 700], [n_blue, n_red])
        d1 = _refract(dir_in, nL, 1.0, n)
        if d1 is None:
            continue
        # intersection with the right face
        M = np.array([d1, -eR]).T
        t, u = np.linalg.solve(M, b0 - c)
        q = c + d1 * t
        d2 = _refract(d1, nR, n, 1.0)
        col = wavelength_to_rgb(wl) if not pal.outline else pal.ink
        ax.plot([c[0], q[0]], [c[1], q[1]], color=col if not pal.outline else pal.ink, lw=1.6, zorder=3)
        if d2 is not None:
            end = q + d2 * 3.0
            ax.plot([q[0], end[0]], [q[1], end[1]], color=col, lw=2.0, zorder=3)
    ax.text(P[2][0], P[2][1] + 0.15, rf"$\alpha={apex:g}^\circ$", fontsize=11, ha="center", color=pal.muted)
    set_extent(ax, [-3.0, 4.5], [-0.9, P[2][1] + 0.5], 0.0)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
def _sinc2(x):
    return np.sinc(x) ** 2


@figure
def diffraction(d_over_a=4.0, slits=2, orders=4, envelope=True, strip=True, title=None, ax=None,
                figsize=(6.5, 3.2), save=None, style=None):
    """
    Diffraction/interference intensity (single slit, double slit or a grating of ``slits`` slits)
    as a function of ``a·sinθ/λ``. ``d_over_a`` = slit separation / slit width.
    """
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel=r"$a\,\sin\theta\,/\,\lambda$", ylabel=r"$I/I_0$",
                                   yticks=False)
    x = np.linspace(-orders, orders, 4000)
    env = _sinc2(x)
    if slits > 1:
        al = np.pi * d_over_a * x
        with np.errstate(divide="ignore", invalid="ignore"):
            g = (np.sin(slits * al) / (slits * np.sin(al))) ** 2
        g = np.where(np.abs(np.sin(al)) < 1e-9, 1.0, g)
    else:
        g = np.ones_like(x)
    I = env * g
    ax.fill_between(x, I, color=pal.soft(pal.primary, 0.3), zorder=1) if not pal.outline else None
    ax.plot(x, I, color=pal.primary, lw=2.0, zorder=3)
    if envelope and slits > 1:
        ax.plot(x, env, color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
    if strip and not pal.outline:
        img = np.tile(I[None, :] ** 0.6, (12, 1))
        from matplotlib.colors import LinearSegmentedColormap
        cm = LinearSegmentedColormap.from_list("fr", [pal.bg, pal.primary])
        ax.imshow(img, extent=[-orders, orders, -0.2, -0.05], aspect="auto", cmap=cm, vmin=0, vmax=1, zorder=1)
    ax.set_xlim(-orders, orders)
    ax.set_ylim(-0.25 if strip and not pal.outline else 0, 1.1)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
_PRESETS = {
    "H": [410.2, 434.0, 486.1, 656.3], "He": [447.1, 471.3, 492.2, 501.6, 587.6, 667.8],
    "Na": [568.8, 589.0, 589.6, 615.4], "Hg": [404.7, 435.8, 546.1, 577.0, 579.1],
    "Ne": [585.2, 603.0, 614.3, 640.2, 650.6, 692.9], "Ar": [696.5, 706.7, 738.4, 750.4],
}


@figure
def spectrum(lines="H", kind="emission", wl_range=(380, 760), ticks=True, labels=True, title=None, ax=None,
             figsize=(7, 1.9), save=None, style=None):
    """
    Atomic spectrum. ``lines``: "H", "He", "Na", "Hg", "Ne", "Ar", "continuous" or a list of λ (nm).
    ``kind``: "emission" (black background) | "absorption" (continuous background with dark lines). True spectral colours.
    """
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, yticks=False)
    for sp in ("left",):
        ax.spines[sp].set_visible(False)
    lo, hi = wl_range
    wl = np.linspace(lo, hi, 800)
    cont = np.array([wavelength_to_rgb(w) for w in wl])
    L = _PRESETS.get(lines, None) if isinstance(lines, str) else list(lines)
    if isinstance(lines, str) and lines == "continuous":
        L = []
    if L is None:
        raise ValueError(f"Preset desconocido: {lines!r}. Disponibles: {sorted(_PRESETS)} o 'continuous'.")
    if pal.outline:
        for w in L:
            ax.plot([w, w], [0, 1], color=pal.ink, lw=2)
            if labels:
                ax.text(w, 1.12, f"{w:g}", fontsize=8, rotation=90, ha="center", va="bottom")
        ax.add_patch(Rectangle((lo, 0), hi - lo, 1, fc="none", ec=pal.ink, lw=1.2))
    else:
        if kind == "emission":
            img = np.zeros((10, len(wl), 3)) + 0.04
            for w in L:
                prof = np.exp(-0.5 * ((wl - w) / 1.6) ** 2)[:, None] * np.array(wavelength_to_rgb(w))[None, :]
                img += prof[None, :, :]
        else:
            img = np.tile(cont[None, :, :], (10, 1, 1))
            for w in L:
                prof = np.exp(-0.5 * ((wl - w) / 1.6) ** 2)
                img = img * (1 - 0.95 * prof)[None, :, None]
        ax.imshow(np.clip(img, 0, 1), extent=[lo, hi, 0, 1], aspect="auto", zorder=1)
        if labels:
            for w in L:
                ax.text(w, 1.12, f"{w:g}", fontsize=8, rotation=90, ha="center", va="bottom", color=pal.muted)
    ax.set_xlim(lo, hi)
    ax.set_ylim(0, 1.0 + (0.45 if labels and L else 0))
    ax.set_yticks([])
    ax.set_xlabel("λ (nm)", fontsize=10.5, color=pal.ink)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def blackbody(T=(3000, 4000, 5000, 6000), wien=True, visible=True, title=None, ax=None, figsize=(6.2, 4),
              save=None, style=None):
    """Planck curves (spectral radiance) for several temperatures, with the Wien peak and the visible band."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel=r"$\lambda$ ($\mu$m)",
                                   ylabel=r"$B_\lambda$ (u. arb.)", yticks=False)
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    lam = np.linspace(0.08, 3.0, 1500) * 1e-6
    Ts = list(np.atleast_1d(T))
    cols = pal.series(len(Ts))
    B = lambda l, t: 2 * h * c ** 2 / l ** 5 / np.expm1(h * c / (l * k * t))
    norm = max(B(2.898e-3 / t, t) for t in Ts)
    if visible:
        if pal.outline:
            ax.axvline(0.38, color=pal.ink, lw=0.8, ls=":")
            ax.axvline(0.75, color=pal.ink, lw=0.8, ls=":")
        else:
            wl = np.linspace(0.38, 0.75, 60)
            for a, b in zip(wl[:-1], wl[1:]):
                ax.axvspan(a, b, color=wavelength_to_rgb((a + b) / 2 * 1000), alpha=0.22, lw=0, zorder=0)
    pk = []
    for t, col in zip(Ts, cols):
        ax.plot(lam * 1e6, B(lam, t) / norm, color=col, lw=2.2, zorder=3, label=f"{t:g} K")
        lm = 2.8977719e-3 / t
        pk.append((lm * 1e6, B(lm, t) / norm))
        ax.text(2.8977719e-3 / t * 1e6 + 0.06, B(2.8977719e-3 / t, t) / norm + 0.012, f"{t:g} K", fontsize=9.5,
                color=pal.deep(col, .3), ha="left", va="bottom")
    if wien:
        xs = np.array([p[0] for p in pk]); ys = np.array([p[1] for p in pk])
        o = np.argsort(xs)
        ax.plot(xs[o], ys[o], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
        ax.scatter(xs, ys, s=22, color=pal.ink, zorder=5)
    ax.set_xlim(0, 3.0)
    ax.set_ylim(0, 1.12)
    finish(fig, created, save)
    return fig, ax
