"""
Mechanics and dynamics: ``pendulum``, ``spring_mass``, ``projectile``, ``atwood``,
``collision``, ``orbit``, ``doppler``, ``lorentz_force``, ``phase_portrait`` and
``lissajous``.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, Rectangle, Polygon, Ellipse

from ._core import (figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow,
                    dimension_line, angle_marker, read_values, fmt, text_of, mix)
from ._draw import spring, ground, wall, arc_text, box_label

__all__ = ["pendulum", "spring_mass", "projectile", "atwood", "collision", "orbit", "doppler",
           "lorentz_force", "phase_portrait", "lissajous"]


def _vlabel(name):
    return rf"$\vec{{{name}}}$"


# ============================================================================
@figure
def pendulum(angle=30.0, length=2.0, forces=False, trace=True, labels=True, title=None, ax=None,
             figsize=(4.6, 4.6), save=None, style=None):
    """Simple pendulum displaced by ``angle`` degrees; ``forces=True`` draws weight, tension and components."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    L, th = length, np.radians(angle)
    bob = np.array([L * np.sin(th), -L * np.cos(th)])
    ground(ax, -0.9, 0.9, 0.0, pal.tone(0.6))
    ax.plot([0, 0], [0, -L * 1.12], color=pal.tone(0.45), lw=1.2, ls=(0, (4, 3)), zorder=1)
    if trace:
        t = np.linspace(-abs(th), abs(th), 80) - np.pi / 2
        ax.plot(L * np.cos(t), L * np.sin(t), color=pal.tone(0.45), lw=1.1, ls=(0, (2, 3)), zorder=1)
    ax.plot([0, bob[0]], [0, bob[1]], color=pal.ink, lw=1.8, zorder=3)
    ax.add_patch(Circle(bob, 0.17, fc=pal.soft(pal.primary, 0.5) if not pal.outline else pal.bg, ec=pal.primary, lw=2.2, zorder=5))
    ax.scatter([0], [0], s=22, color=pal.ink, zorder=6)
    if labels:
        arc_text(ax, (0, 0), 0.6 * L, -90, -90 + angle, rf"$\theta$", pal.secondary, rt=1.4)
        ax.text(bob[0] / 2 + 0.17 * np.cos(th), bob[1] / 2 + 0.17 * np.sin(th), "L", fontsize=12, color=pal.ink,
                ha="center", va="center", bbox=dict(boxstyle="square,pad=0.1", fc=pal.bg, ec="none"), zorder=7)
    if forces:
        u = bob / L                                         # radial, outwards
        tg = np.array([np.cos(th), np.sin(th)])
        s = 0.9
        arrow(ax, bob, bob + [0, -s], pal.secondary, lw=2.2, ms=13, z=6)
        ax.text(bob[0] + 0.12, bob[1] - s, r"$m\vec{g}$", fontsize=12, color=pal.deep(pal.secondary, .3), va="top")
        arrow(ax, bob, bob - u * s * np.cos(th), pal.primary, lw=2.2, ms=13, z=6)
        ax.text(*(bob - u * s * np.cos(th) - tg * 0.16 + [-0.12, 0.05]), r"$\vec{T}$", fontsize=12, color=pal.deep(pal.primary, .3), ha="right")
        arrow(ax, bob, bob - tg * s * np.sin(th), pal.tone(0.6), lw=1.6, ms=11, z=6, ls=(0, (3, 2)))
    pts = [[0, 0.3], [L * 1.0, -L * 1.15], [-L * 1.0, -L * 1.15], bob + [1.0, -1.0]]
    P = np.array(pts)
    set_extent(ax, P[:, 0], P[:, 1], 0.08)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def spring_mass(displacement=0.5, masses=1, damper=False, friction=True, labels=True, title=None,
                ax=None, figsize=(6.5, 2.6), save=None, style=None):
    """Horizontal mass-spring system. ``masses=2`` -> coupled oscillators; ``damper`` adds a dashpot."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    ink = pal.ink
    bw, bh = 1.0, 0.8
    xs = [3.0 + 3.6 * i for i in range(masses)]
    xs = [x + displacement * (1 if i == 0 else 0.4) for i, x in enumerate(xs)]
    total = xs[-1] + bw + 1.0
    ground(ax, -0.3, total, 0.0, pal.tone(0.6))
    wall(ax, 0.0, 0.0, 2.0, pal.tone(0.6))
    prev = 0.0
    for i, x in enumerate(xs):
        y = bh / 2
        spring(ax, (prev, y + (0.2 if damper and i == 0 else 0)), (x, y + (0.2 if damper and i == 0 else 0)), ink, n=7, w=0.2)
        if damper and i == 0:
            xa, xb = prev, x
            ym = y - 0.2
            xm = (xa + xb) / 2
            ax.plot([xa, xm - 0.4], [ym, ym], color=ink, lw=1.8, zorder=3)
            ax.add_patch(Rectangle((xm - 0.4, ym - 0.17), 0.8, 0.34, fc="none", ec=ink, lw=1.8, zorder=3))
            ax.plot([xm - 0.1, xm - 0.1], [ym - 0.14, ym + 0.14], color=ink, lw=1.8, zorder=3)
            ax.plot([xm - 0.1, xb], [ym, ym], color=ink, lw=1.8, zorder=3)
            ax.plot([xa, xa, xa], [ym, ym, ym], color=ink)
            ax.plot([xa, xa], [ym, y + 0.2], color=ink, lw=1.8, zorder=3)
            ax.plot([xb, xb], [ym, y + 0.2], color=ink, lw=1.8, zorder=3)
        ax.add_patch(Rectangle((x, 0), bw, bh, fc=pal.soft(pal.primary, 0.25), ec=pal.primary, lw=2.2, zorder=4))
        if labels:
            ax.text(x + bw / 2, bh / 2, f"m$_{{{i + 1}}}$" if masses > 1 else "m", fontsize=14, ha="center", va="center", color=ink, zorder=5)
            mid = (prev + x) / 2
            if not (damper and i == 0):
                ax.text(mid, bh / 2 + 0.55, f"k$_{{{i + 1}}}$" if masses > 1 else "k", fontsize=13, ha="center", color=ink)
            elif damper and i == 0:
                ax.text(mid, bh / 2 + 0.6, "k", fontsize=13, ha="center", color=ink)
                ax.text(mid, -0.45 + 0.02, "c", fontsize=13, ha="center", color=ink)
        prev = x + bw
    x0 = 3.0
    ax.plot([x0 + bw / 2] * 2, [bh + 0.15, bh + 1.0], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.plot([xs[0] + bw / 2] * 2, [bh + 0.15, bh + 1.0], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=1)
    if displacement:
        arrow(ax, (x0 + bw / 2, bh + 0.8), (xs[0] + bw / 2, bh + 0.8), pal.secondary, lw=1.8, ms=11, z=5)
        ax.text((x0 + xs[0]) / 2 + bw / 2, bh + 1.02, "x", fontsize=13, ha="center", color=pal.deep(pal.secondary, .3))
    ax.set_xlim(-0.6, total + 0.1)
    ax.set_ylim(-0.7, bh + 1.5)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def projectile(v0=20.0, angle=45.0, g=9.81, h0=0.0, vectors=True, markers=True, title=None, ax=None,
               figsize=(6.5, 3.6), save=None, style=None):
    """Projectile motion: trajectory, velocity vectors, range R, maximum height H and angle."""
    pal = get_palette(style)
    (v0, h0), unit = read_values(v0, h0)
    th = np.radians(angle)
    vx, vy = v0 * np.cos(th), v0 * np.sin(th)
    tf = (vy + np.sqrt(vy ** 2 + 2 * g * h0)) / g
    t = np.linspace(0, tf, 200)
    x, y = vx * t, h0 + vy * t - 0.5 * g * t ** 2
    R, H = x[-1], h0 + vy ** 2 / (2 * g)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xticks=False, yticks=False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect("equal")
    ax.plot(x, y, color=pal.primary, lw=2.4, zorder=3)
    ground(ax, -0.05 * R, R * 1.08, 0.0, pal.tone(0.6), depth=0.06 * H)
    sc = 0.16 * R / v0
    pts = [0, vx * 0 + 0]
    if vectors:
        for tt in np.linspace(0, tf, 5)[:-1]:
            px, py = vx * tt, h0 + vy * tt - 0.5 * g * tt ** 2
            vyy = vy - g * tt
            arrow(ax, (px, py), (px + vx * sc, py + vyy * sc), pal.secondary, lw=1.8, ms=11, z=5)
            if tt == 0:
                ax.plot([px, px + vx * sc], [py, py], color=pal.tone(0.55), lw=1.1, ls=":", zorder=2)
                ax.plot([px + vx * sc] * 2, [py, py + vyy * sc], color=pal.tone(0.55), lw=1.1, ls=":", zorder=2)
        arc_text(ax, (0, h0), 0.07 * R, 0, angle, r"$\theta$", pal.secondary, rt=1.7)
        ax.text(vx * sc * 0.5, h0 + vy * sc * 0.55 + 0.04 * H, r"$\vec{v}_0$", fontsize=12, color=pal.deep(pal.secondary, .3), ha="right", va="bottom")
    if markers:
        tp = vy / g
        ax.plot([tp * vx] * 2, [0, H], color=pal.tone(0.5), lw=1.1, ls=(0, (4, 3)), zorder=1)
        dimension_line(ax, (R, -0.03 * H), (0, -0.03 * H), fmt(R, unit, 4) if True else "R", pal, offset=-0.12 * H, side=1) if False else None
        dimension_line(ax, (0, 0), (R, 0), "R", pal, offset=-0.2 * H, side=1)
        dimension_line(ax, (tp * vx * 1.0 + 0.0, 0), (tp * vx, H), "H", pal, offset=0.03 * R, side=1)
    ax.set_xlim(-0.12 * R, R * 1.12)
    ax.set_ylim(-0.4 * H, H * 1.35)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def atwood(m1=2.0, m2=1.0, labels=True, forces=True, title=None, ax=None, figsize=(3.8, 5), save=None, style=None):
    """Atwood machine: pulleys, masses (proportional size), acceleration and tension."""
    pal = get_palette(style)
    (a_, b_), _ = read_values(m1, m2)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    R = 0.6
    ax.plot([-1.2, 1.2], [R + 0.9, R + 0.9], color=pal.tone(0.6), lw=2)
    for x in np.linspace(-1.2, 1.2, 12):
        ax.plot([x, x + 0.15], [R + 0.9, R + 1.05], color=pal.tone(0.6), lw=1)
    ax.plot([0, 0], [R + 0.9, R], color=pal.ink, lw=2)
    ax.add_patch(Circle((0, 0), R, fc=pal.soft(pal.primary, 0.12), ec=pal.ink, lw=2.2, zorder=3))
    ax.scatter([0], [0], s=30, color=pal.ink, zorder=5)
    # a > 0 if m1 > m2 : m1 goes down
    sz = lambda m: 0.55 + 0.5 * np.sqrt(m / max(a_, b_))
    sh = 0.35 if a_ != b_ else 0
    y1 = -2.2 - (sh if a_ > b_ else -sh)
    y2 = -2.2 + (sh if a_ > b_ else -sh)
    for x, y, m, nm, col in ((-R, y1, a_, "m$_1$", pal.primary), (R, y2, b_, "m$_2$", pal.secondary)):
        s = sz(m)
        ax.plot([x, x], [0, y + s / 2 * 1.0], color=pal.ink, lw=1.8, zorder=2)
        ax.add_patch(Rectangle((x - s / 2, y - s / 2), s, s, fc=pal.soft(col, 0.3), ec=col, lw=2.2, zorder=4))
        ax.text(x, y, nm, fontsize=13, ha="center", va="center", zorder=5, color=pal.ink)
        if forces:
            arrow(ax, (x + s / 2 + 0.0, y), (x + s / 2 + 0.0, y - 0.8 * (m / max(a_, b_))), pal.tone(0.55), lw=1.8, ms=11, z=6) if x > 0 else \
                arrow(ax, (x - s / 2, y), (x - s / 2, y - 0.8 * (m / max(a_, b_))), pal.tone(0.55), lw=1.8, ms=11, z=6)
            ax.text(x + (s / 2 + 0.17) * np.sign(x), y - 0.55 * (m / max(a_, b_)), rf"$m_{1 if x < 0 else 2}\vec g$", fontsize=10.5, ha="center", color=pal.muted)
    if forces:
        for x in (-R, R):
            ax.text(x + np.sign(x) * 0.17, -0.7, r"$\vec T$", fontsize=11, ha="center", color=pal.muted)
    if a_ != b_:
        sgn = -1 if a_ > b_ else 1
        arrow(ax, (-R - 1.0, -1.1), (-R - 1.0, -1.1 + sgn * 0.9 * 1), pal.secondary, lw=2.2, ms=13, z=6)
        arrow(ax, (R + 1.0, -1.1), (R + 1.0, -1.1 - sgn * 0.9 * 1), pal.secondary, lw=2.2, ms=13, z=6)
        ax.text(-R - 1.0, -1.1 + sgn * 1.1, r"$\vec a$", fontsize=12, ha="center", va="center", color=pal.deep(pal.secondary, .3))
        ax.text(R + 1.0, -1.1 - sgn * 1.1, r"$\vec a$", fontsize=12, ha="center", va="center", color=pal.deep(pal.secondary, .3))
    ax.set_xlim(-2.4, 2.4)
    ax.set_ylim(-3.8, 2.3)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def collision(m1=2.0, v1=3.0, m2=1.0, v2=-1.0, e=1.0, title=None, ax=None, figsize=(6.5, 3.3), save=None, style=None):
    """
    1D collision before/after with coefficient of restitution ``e``
    (1 = elastic, 0 = perfectly inelastic). Shows the final velocities.
    """
    pal = get_palette(style)
    (m1, v1, m2, v2), _ = read_values(m1, v1, m2, v2)
    M = m1 + m2
    u1 = (m1 * v1 + m2 * v2 + m2 * e * (v2 - v1)) / M
    u2 = (m1 * v1 + m2 * v2 + m1 * e * (v1 - v2)) / M
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    r1, r2 = 0.35 + 0.25 * np.sqrt(m1 / max(m1, m2)), 0.35 + 0.25 * np.sqrt(m2 / max(m1, m2))
    vmax = max(abs(v1), abs(v2), abs(u1), abs(u2), 1e-9)

    def row(y, a, b, va, vb, tag, touching=False):
        ground(ax, -0.5, 7.5, y - 0.9, pal.tone(0.6), depth=0.15)
        xa, xb = (3.0 - r1, 3.0 + r2) if touching else (a, b)
        for x, r, v, nm, col in ((xa, r1, va, "m$_1$", pal.primary), (xb, r2, vb, "m$_2$", pal.secondary)):
            ax.add_patch(Circle((x, y), r, fc=pal.soft(col, 0.3), ec=col, lw=2.2, zorder=4))
            ax.text(x, y, nm, fontsize=12, ha="center", va="center", zorder=5, color=pal.ink)
            if abs(v) > 1e-9:
                L = 1.3 * abs(v) / vmax
                arrow(ax, (x, y + r + 0.25), (x + np.sign(v) * L, y + r + 0.25), pal.ink, lw=2.2, ms=13, z=6)
                ax.text(x + np.sign(v) * L / 2, y + r + 0.5, f"{v:.3g}", fontsize=10.5, ha="center", color=pal.muted)
        ax.text(-0.4, y + 1.35, tag, fontsize=12, fontweight="bold", color=pal.ink, ha="left")

    row(1.7, 1.3, 5.3, v1, v2, "before")
    row(-0.9, 1.0, 5.6, u1, u2, "after", touching=(e == 0))
    ax.set_xlim(-0.6, 7.6)
    ax.set_ylim(-2.1, 3.7)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
def _kepler(M, e):
    E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


@figure
def orbit(e=0.6, a=1.0, areas=True, labels=True, title=None, ax=None, figsize=(6, 4.2), save=None, style=None):
    """Keplerian orbit with foci, perihelion/aphelion and equal areas swept in equal times."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    b = a * np.sqrt(1 - e ** 2)
    c = a * e
    th = np.linspace(0, 2 * np.pi, 400)
    ax.add_patch(Ellipse((-c, 0), 2 * a, 2 * b, fc="none", ec=pal.primary, lw=2.2, zorder=3))
    def pos(M):
        E = _kepler(np.atleast_1d(M), e)
        return np.c_[a * (np.cos(E) - e), b * np.sin(E)]
    if areas:
        for M0, col in ((0.0, pal.primary), (np.pi * 1.05, pal.secondary)):
            Ms = np.linspace(M0, M0 + 0.9, 40)
            P = pos(Ms)
            ax.add_patch(Polygon(np.vstack([[0, 0], P]), closed=True, fc=pal.soft(col, 0.25), ec=col, lw=1.3, zorder=2,
                                 hatch="///" if pal.outline else None))
            ax.scatter(*P[0], s=36, color=col if not pal.outline else pal.ink, zorder=6)
            ax.scatter(*P[-1], s=36, color=col if not pal.outline else pal.ink, zorder=6)
        for k_, M0 in ((1, 0.0), (2, np.pi * 1.05)):
            P = pos(np.linspace(M0, M0 + 0.9, 40))
            cen = np.vstack([[0, 0], P]).mean(0) * 0.8
            ax.text(*cen, f"A$_{k_}$", fontsize=12, color=pal.ink, ha="center", va="center", zorder=7)
    ax.scatter([0], [0], s=170, color=pal.secondary if not pal.outline else pal.ink, zorder=6, edgecolors=pal.ink, linewidths=1)
    ax.scatter([-2 * c], [0], s=22, color=pal.muted, zorder=6)
    if labels:
        ax.text(0.04, -0.12 * b, "S", fontsize=12, color=pal.ink, ha="left")
        ax.plot([-c - a, -c + a], [0, 0], color=pal.tone(0.45), lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.text(a * (1 - e) + 0.03 * a, 0.12 * b, "perihelion", fontsize=9.5, color=pal.muted, ha="left")
        ax.text(-2 * c - a * (1 - e) - 0.03 * a, 0.12 * b, "aphelion", fontsize=9.5, color=pal.muted, ha="right")
        ax.plot([-c, -c + a], [0, 0], color=pal.muted, lw=1.2, zorder=2)
        ax.text(-c + a / 2, -0.12 * b, "a", fontsize=11, color=pal.ink, ha="center")
        ax.text(-c, 0.09 * b, f"e = {e:g}", fontsize=10, color=pal.muted, ha="center")
    set_extent(ax, [-c - a * 1.05, -c + a * 1.05], [-b * 1.05, b * 1.05], 0.1)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def doppler(mach=0.5, n=9, observers=True, title=None, ax=None, figsize=(6.5, 4), save=None, style=None):
    """Wavefronts of a moving source (Doppler effect); ``mach>1`` draws the Mach cone."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    v, c = mach, 1.0
    T = 0.55
    tn = np.arange(n)[::-1] * T                    # emission times (oldest = largest)
    xs = -v * tn
    for k, (x0, t) in enumerate(zip(xs, tn)):
        if t > 0:
            ax.add_patch(Circle((x0, 0), c * t, fc="none", ec=pal.primary, lw=1.6, zorder=2))
    ax.scatter([0], [0], s=70, color=pal.secondary if not pal.outline else pal.ink, zorder=5, edgecolors=pal.ink, linewidths=1)
    arrow(ax, (0.18, 0), (0.18 + 0.9, 0), pal.ink, lw=2.2, ms=13, z=6)
    ax.text(0.65, 0.17, r"$\vec v$", fontsize=12, ha="center", color=pal.ink)
    R = c * tn.max()
    if mach > 1:
        al = np.arcsin(1 / mach)
        L = R * 1.1
        for s in (-1, 1):
            ax.plot([0, -L * np.cos(al)], [0, s * L * np.sin(al)], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, zorder=4)
        ax.text(-0.35 * R, 0.5 * R * np.tan(al) * 0.5 + 0.1, rf"$\sin\alpha = 1/M$", fontsize=11, color=pal.muted)
    if observers:
        ax.text(R * 1.0 + abs(xs.min()) * 0 + 1.1, 0, "B", fontsize=13, fontweight="bold", ha="center", va="center", color=pal.ink)
        ax.text(xs.min() - R - 0.2, 0, "A", fontsize=13, fontweight="bold", ha="center", va="center", color=pal.ink)
    ax.set_xlim(xs.min() - R * 1.15, R * 1.05 + 1.4)
    ax.set_ylim(-R * 1.1, R * 1.1)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def lorentz_force(charge=+1, field="out", speed=1.0, radius=1.0, grid=5, title=None, ax=None,
                  figsize=(5, 5), save=None, style=None):
    """Charged particle in a uniform magnetic field (``field`` = "out" ⊙ or "in" ⊗): circular path, v and F."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    sgn = (1 if field == "in" else -1) * np.sign(charge)       # sense of rotation (counter-clockwise = +1)
    # F = q v x B : with B pointing out (+z) and q>0 it rotates clockwise
    sgn = -np.sign(charge) if field == "out" else np.sign(charge)
    lim = radius * 2.0
    for x in np.linspace(-lim, lim, grid + 2):
        for y in np.linspace(-lim, lim, grid + 2):
            if field == "out":
                ax.scatter(x, y, s=22, color=pal.tone(0.5), zorder=1)
                ax.add_patch(Circle((x, y), 0.09 * radius, fc="none", ec=pal.tone(0.5), lw=1, zorder=1))
            else:
                d = 0.07 * radius
                ax.plot([x - d, x + d], [y - d, y + d], color=pal.tone(0.5), lw=1.2, zorder=1)
                ax.plot([x - d, x + d], [y + d, y - d], color=pal.tone(0.5), lw=1.2, zorder=1)
    t = np.linspace(0, 2 * np.pi, 300)
    ax.plot(radius * np.cos(t), radius * np.sin(t), color=pal.primary, lw=2.2, zorder=3)
    ang = np.radians(-30)
    p = radius * np.array([np.cos(ang), np.sin(ang)])
    vdir = sgn * np.array([-np.sin(ang), np.cos(ang)])
    fdir = -p / radius
    ax.add_patch(Circle(p, 0.13 * radius, fc=pal.strong(pal.secondary) if not pal.outline else pal.bg, ec=pal.ink, lw=1.5, zorder=6))
    ax.text(*p, "+" if charge > 0 else "−", fontsize=10, ha="center", va="center", zorder=7,
            color=pal.on(pal.secondary) if not pal.outline else pal.ink, fontweight="bold")
    arrow(ax, p, p + vdir * 0.9 * radius, pal.ink, lw=2.2, ms=13, z=7)
    arrow(ax, p, p + fdir * 0.8 * radius, pal.secondary if not pal.outline else pal.ink, lw=2.2, ms=13, z=7, ls="-")
    ax.text(*(p + vdir * 1.05 * radius), r"$\vec v$", fontsize=13, ha="center", va="center", color=pal.ink)
    ax.text(*(p + fdir * 0.95 * radius + [-0.1 * radius, 0.1 * radius]), r"$\vec F$", fontsize=13, ha="center", va="center",
            color=pal.deep(pal.secondary, .3))
    ax.plot([0, -radius * 0.7], [0, radius * 0.7], color=pal.muted, lw=1.2, zorder=2)
    ax.text(-0.38 * radius, 0.46 * radius, "r", fontsize=12, color=pal.ink)
    ax.text(-lim * 0.97, lim * 0.97, r"$\vec B$ " + ("⊙" if field == "out" else "⊗"), fontsize=13, ha="left", va="top", color=pal.muted)
    ax.set_xlim(-lim * 1.05, lim * 1.05)
    ax.set_ylim(-lim * 1.05, lim * 1.05)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def phase_portrait(system="pendulum", damping=0.0, trajectories=9, xlim=None, ylim=None, starts=None,
                   title=None, ax=None, figsize=(5.5, 4.6), save=None, style=None):
    """
    Phase portrait (θ, ω): ``system`` = "pendulum" | "harmonic" | "duffing" | "vanderpol".
    Draws trajectories and the direction field; ``damping`` adds damping.

    **Custom system**: ``system=f`` with ``f(x, v) -> (dx/dt, dv/dt)``, ``xlim``, ``ylim`` and ``starts=[(x0, v0), ...]``::

        phase_portrait(lambda x, v: (v, -x - 0.2 * v + x ** 3 / 6), xlim=(-3, 3), ylim=(-3, 3),
                       starts=[(1, 0), (2, 0), (-2, 1)])
    """
    pal = get_palette(style)
    custom = callable(system)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="x" if (custom or system != "pendulum") else r"$\theta$",
                                   ylabel=r"$\dot x$" if (custom or system != "pendulum") else r"$\omega$", xticks=False, yticks=False)
    f = system if custom else {"pendulum": lambda x, v: (v, -np.sin(x) - damping * v),
         "harmonic": lambda x, v: (v, -x - damping * v),
         "duffing": lambda x, v: (v, x - x ** 3 - damping * v),
         "vanderpol": lambda x, v: (v, (damping or 1.0) * (1 - x ** 2) * v - x)}[system]
    lim = (max(abs(xlim[0]), abs(xlim[1])), max(abs(ylim[0]), abs(ylim[1]))) if (custom and xlim and ylim) else \
        (3.0, 3.0) if custom else {"pendulum": (2 * np.pi, 3.0), "harmonic": (3.0, 3.0), "duffing": (2.2, 2.0), "vanderpol": (3.5, 4.0)}[system]
    X, V = np.meshgrid(np.linspace(-lim[0], lim[0], 22), np.linspace(-lim[1], lim[1], 18))
    U, W = f(X, V)
    N = np.hypot(U, W) + 1e-9
    ax.quiver(X, V, U / N, W / N, color=pal.tone(0.35), width=0.0028, pivot="mid", scale=40, zorder=1)
    rng = np.random.default_rng(3)
    cols = pal.series(2)
    seeds = list(starts) if starts is not None else [(rng.uniform(-lim[0] * 0.85, lim[0] * 0.85),
                                                      rng.uniform(-lim[1] * 0.85, lim[1] * 0.85)) for _ in range(trajectories)]
    for k, (x0, v0) in enumerate(seeds):
        xs = [(x0, v0)]
        dt = 0.02
        x, v = x0, v0
        for _ in range(1500):
            k1 = np.array(f(x, v)); k2 = np.array(f(x + dt / 2 * k1[0], v + dt / 2 * k1[1]))
            k3 = np.array(f(x + dt / 2 * k2[0], v + dt / 2 * k2[1])); k4 = np.array(f(x + dt * k3[0], v + dt * k3[1]))
            x, v = np.array([x, v]) + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            if abs(x) > lim[0] * 1.2 or abs(v) > lim[1] * 1.2:
                break
            xs.append((x, v))
        P = np.array(xs)
        ax.plot(P[:, 0], P[:, 1], color=cols[k % 2], lw=1.6, zorder=3)
    ax.axhline(0, color=pal.tone(0.4), lw=1, zorder=0)
    ax.axvline(0, color=pal.tone(0.4), lw=1, zorder=0)
    ax.set_xlim(-lim[0], lim[0])
    ax.set_ylim(-lim[1], lim[1])
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def lissajous(a=3, b=2, delta=np.pi / 2, curves=None, title=None, ax=None, figsize=(4.6, 4.6), save=None, style=None):
    """Lissajous curve x = sin(a t + δ), y = sin(b t). ``curves=[(a,b,δ),...]`` for several."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    t = np.linspace(0, 2 * np.pi, 2000)
    lst = curves or [(a, b, delta)]
    cols = pal.series(len(lst))
    for (aa, bb, dd), col in zip(lst, cols):
        ax.plot(np.sin(aa * t + dd), np.sin(bb * t), color=col, lw=2.0, zorder=3)
    ax.add_patch(Rectangle((-1.05, -1.05), 2.1, 2.1, fc="none", ec=pal.tone(0.45), lw=1.2, zorder=1))
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    finish(fig, created, save)
    return fig, ax
