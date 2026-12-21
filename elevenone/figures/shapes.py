"""
2D geometry and physics diagrams: ``polygon``, ``triangle``, ``rectangle``,
``circle``, ``ellipse``, ``vectors`` and ``free_body``.

All return ``(fig, ax)``. Common parameters: ``color``, ``title``, ``ax``,
``figsize``, ``save`` (image/PDF path) and ``style`` (style name or dict).
Lengths may be given as ``Quantity`` (e.g. ``3 * cm``).
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import Polygon, Circle, Ellipse, Wedge, Rectangle

from ._core import (figure, get_palette, new_canvas, set_extent, finish, arrow, dimension_line,
                    angle_marker, read_values, fmt, text_of, letters)

__all__ = ["polygon", "triangle", "rectangle", "circle", "ellipse", "vectors", "free_body"]


def _unit_vec(a):
    a = np.asarray(a, float)
    return a / np.hypot(*a)


def _upright(deg):
    """Readable text angle (between -90 and 90)."""
    d = (deg + 90) % 180 - 90
    return d


def _labels_arg(arg, default):
    if arg is True:
        return list(default)
    if not arg:
        return None
    return list(arg)


# ============================================================================
# POLYGONS
# ============================================================================
@figure
def polygon(n=None, vertices=None, side=1.0, rotation=None, labels=False, sides=False,
            angles=False, fill=True, dots=True, digits=4, color=None, title=None,
            ax=None, figsize=(5, 5), save=None, style=None):
    """
    Regular polygon with ``n`` sides (side length ``side``) or defined by ``vertices``.

    labels : True | list  -> vertex names (A, B, C...)
    sides  : True | list  -> length of each side (True computes them) or custom texts
    angles : True | list  -> interior angles (degrees); right angles get a small square
    rotation : rotation in degrees (by default the base is horizontal)

    >>> polygon(6, side=2, labels=True, angles=True)
    """
    pal = get_palette(style)
    color = color or pal.primary
    unit = None
    if vertices is None:
        if n is None or n < 3:
            raise ValueError("Give 'n' (>=3) or a list of 'vertices'.")
        (side_v,), unit = read_values(side)
        R = side_v / (2 * np.sin(np.pi / n))
        th0 = -np.pi / 2 - np.pi / n if rotation is None else np.radians(rotation)
        t = th0 + 2 * np.pi * np.arange(n) / n
        V = np.c_[R * np.cos(t), R * np.sin(t)]
    else:
        flat, unit = read_values(*[c for v in vertices for c in v])
        V = np.array(flat, float).reshape(-1, 2)
        if rotation:
            c, s = np.cos(np.radians(rotation)), np.sin(np.radians(rotation))
            V = V @ np.array([[c, s], [-s, c]])
    n = len(V)

    fig, ax, created = new_canvas(ax, figsize, pal, title)
    area2 = np.sum(V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1])
    sgn = 1.0 if area2 > 0 else -1.0          # +1 = counter-clockwise
    cen = V.mean(axis=0)
    edges = np.roll(V, -1, axis=0) - V
    elen = np.hypot(edges[:, 0], edges[:, 1])
    size = max(np.ptp(V[:, 0]), np.ptp(V[:, 1]))
    off = 0.07 * size

    ax.add_patch(Polygon(V, closed=True, fc=pal.soft(color, 0.14) if fill else "none",
                         ec=color, lw=2.2, joinstyle="round", zorder=2))

    names = _labels_arg(labels, letters(n))
    if dots:
        ax.scatter(V[:, 0], V[:, 1], s=26, color=color, zorder=5, edgecolors=pal.bg, linewidths=1.0)
    if names:
        for p, nm in zip(V, names):
            d = _unit_vec(p - cen) if np.hypot(*(p - cen)) > 1e-9 else np.array([0, 1.0])
            q = p + d * off * 1.9
            ax.text(*q, nm, fontsize=12, fontweight="bold", color=pal.ink, ha="center",
                    va="center", zorder=6)

    side_txt = sides
    if sides is True:
        side_txt = [fmt(L, unit, digits) for L in elen]
    side_txt = _labels_arg(side_txt, []) if sides else None
    if side_txt:
        for i, txt in enumerate(side_txt):
            mid = V[i] + edges[i] / 2
            nrm = sgn * np.array([edges[i][1], -edges[i][0]]) / elen[i]
            ax.text(*(mid + nrm * off * 1.5), txt, fontsize=11, color=pal.ink, ha="center",
                    va="center", zorder=6)

    if angles:
        vals = []
        for i in range(n):
            u_next = _unit_vec(V[(i + 1) % n] - V[i])
            u_prev = _unit_vec(V[i - 1] - V[i])
            # ccw: interior = counter-clockwise turn from the next edge to the previous one
            r = 0.16 * elen.min() if n > 3 else 0.2 * elen.min()
            if sgn > 0:
                sw = angle_marker(ax, V[i], u_next, u_prev, r, pal, color=pal.secondary, fontsize=9.5)
            else:
                sw = angle_marker(ax, V[i], u_prev, u_next, r, pal, color=pal.secondary, fontsize=9.5)
            vals.append(sw)
        ang_txt = _labels_arg(angles, [f"{v:.4g}°" for v in vals])
        for i, txt in enumerate(ang_txt):
            u_next, u_prev = _unit_vec(V[(i + 1) % n] - V[i]), _unit_vec(V[i - 1] - V[i])
            bis = _unit_vec(u_next + u_prev) if np.hypot(*(u_next + u_prev)) > 1e-9 else _unit_vec(cen - V[i])
            ax.text(*(V[i] + bis * 0.16 * elen.min() * 2.2), txt, fontsize=9.5,
                    color=pal.deep(pal.secondary, 0.35), ha="center", va="center", zorder=6)

    set_extent(ax, V[:, 0], V[:, 1], 0.22)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
# TRIANGLES
# ============================================================================
def _solve_triangle(a, b, c, A, B, C):
    S = {"a": a, "b": b, "c": c}
    G = {"A": A, "B": B, "C": C}
    ns = sum(v is not None for v in S.values())
    na = sum(v is not None for v in G.values())
    if ns == 2 and na >= 1:
        miss = next(k for k, v in S.items() if v is None)
        ang = G[miss.upper()]
        if ang is None:
            raise ValueError("Two sides and a non-included angle (SSA) is ambiguous; "
                             "give the angle between the two sides.")
        x, y = [v for v in S.values() if v is not None]
        S[miss] = np.sqrt(x * x + y * y - 2 * x * y * np.cos(np.radians(ang)))
    elif ns == 1 and na >= 2:
        known = [k for k, v in G.items() if v is not None]
        if na == 2:
            third = next(k for k in G if G[k] is None)
            G[third] = 180.0 - sum(G[k] for k in known)
        if G[next(iter(G))] is not None and min(G.values()) <= 0:
            raise ValueError("The given angles do not form a triangle.")
        k = next(k for k, v in S.items() if v is not None)
        ratio = S[k] / np.sin(np.radians(G[k.upper()]))
        for s in S:
            S[s] = ratio * np.sin(np.radians(G[s.upper()]))
    elif ns < 3:
        raise ValueError("Insufficient data: give 3 sides, 2 sides + included angle, "
                         "or 1 side + 2 angles.")
    a, b, c = S["a"], S["b"], S["c"]
    if a + b <= c or a + c <= b or b + c <= a:
        raise ValueError("The sides violate the triangle inequality.")
    A_ = np.degrees(np.arccos((b * b + c * c - a * a) / (2 * b * c)))
    B_ = np.degrees(np.arccos((a * a + c * c - b * b) / (2 * a * c)))
    return a, b, c, A_, B_, 180.0 - A_ - B_


@figure
def triangle(a=None, b=None, c=None, A=None, B=None, C=None, labels=True, sides=True,
             angles=True, digits=4, color=None, title=None, ax=None, figsize=(5, 4),
             save=None, style=None):
    """
    Triangle from (sides a, b, c; angles A, B, C in degrees).
    Side ``a`` is opposite vertex ``A``. Supports SSS, SAS and ASA/AAS.

    >>> triangle(a=3, b=4, c=5)                # right triangle, with the little square
    >>> triangle(b=5, c=7, A=60)               # SAS
    >>> triangle(a=6, B=50, C=70)              # ASA
    """
    (a, b, c), unit = read_values(a, b, c)
    a, b, c, A_, B_, C_ = _solve_triangle(a, b, c, A, B, C)
    Bp, Cp = np.array([0.0, 0.0]), np.array([a, 0.0])
    Ap = np.array([c * np.cos(np.radians(B_)), c * np.sin(np.radians(B_))])
    verts = [tuple(Ap), tuple(Bp), tuple(Cp)]          # A -> B -> C  (counter-clockwise)
    side_txt = False
    if sides:
        side_txt = [f"c = {fmt(c, unit, digits)}", f"a = {fmt(a, unit, digits)}",
                    f"b = {fmt(b, unit, digits)}"] if sides is True else sides
    ang_txt = False
    if angles:
        ang_txt = [f"{v:.{digits}g}°" for v in (A_, B_, C_)] if angles is True else angles
    return polygon(vertices=verts, labels=["A", "B", "C"] if labels is True else labels,
                   sides=side_txt, angles=ang_txt, color=color, title=title, ax=ax,
                   figsize=figsize, save=save, style=style)


# ============================================================================
# RECTANGLE WITH DIMENSION LINES
# ============================================================================
@figure
def rectangle(width=2.0, height=1.0, dimensions=True, diagonal=False, labels=False,
              digits=4, color=None, title=None, ax=None, figsize=(5, 4), save=None, style=None):
    """
    Rectangle with technical dimension lines. ``dimensions`` may be True (values),
    ``("b", "h")`` (symbols) or False. ``diagonal=True`` draws and measures the diagonal.
    """
    (w, h), unit = read_values(width, height)
    pal = get_palette(style)
    color = color or pal.primary
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    V = np.array([[0, 0], [w, 0], [w, h], [0, h]], float)
    ax.add_patch(Polygon(V, closed=True, fc=pal.soft(color, 0.14), ec=color, lw=2.2,
                         joinstyle="round", zorder=2))
    size = max(w, h)
    if dimensions:
        tw, th = (fmt(w, unit, digits), fmt(h, unit, digits)) if dimensions is True else \
                 (text_of(dimensions[0]), text_of(dimensions[1]))
        dimension_line(ax, V[0], V[1], tw, pal, offset=-0.14 * size, side=1)
        dimension_line(ax, V[1], V[2], th, pal, offset=0.14 * size, side=1)
    if diagonal:
        ax.plot([0, w], [0, h], color=pal.secondary, lw=1.6, ls=(0, (4, 3)), zorder=3)
        d = np.hypot(w, h)
        ax.text(w / 2, h / 2, fmt(d, unit, digits) if diagonal is True else text_of(diagonal),
                fontsize=10.5, color=pal.deep(pal.secondary), ha="center", va="center",
                rotation=np.degrees(np.arctan2(h, w)), rotation_mode="anchor", zorder=5,
                bbox=dict(boxstyle="square,pad=0.15", fc=pal.soft(color, 0.14), ec="none"))
    for i in range(4):
        u1 = _unit_vec(V[(i + 1) % 4] - V[i]); u2 = _unit_vec(V[i - 1] - V[i])
        angle_marker(ax, V[i], u1, u2, 0.07 * size, pal, color=pal.secondary)
    if labels:
        nm = letters(4) if labels is True else labels
        for p, t in zip(V, nm):
            d = _unit_vec(p - V.mean(axis=0))
            ax.text(*(p + d * 0.08 * size), t, fontsize=12, fontweight="bold", color=pal.ink,
                    ha="center", va="center", zorder=6)
    set_extent(ax, [-0.2 * size, w + 0.2 * size], [-0.2 * size, h + 0.2 * size], 0.05)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
# CIRCLE / ELLIPSE
# ============================================================================
@figure
def circle(radius=1.0, sector=None, radius_label=True, diameter=False, center=True,
           arc=False, digits=4, color=None, title=None, ax=None, figsize=(5, 5),
           save=None, style=None):
    """
    Circle with a dimensioned radius. ``sector=(a0, a1)`` (degrees) highlights a sector with its
    angle; ``diameter=True`` adds the diameter; ``arc=True`` emphasises the arc.
    ``radius_label``: True (value), str (symbol) or False.
    """
    (r,), unit = read_values(radius)
    pal = get_palette(style)
    color = color or pal.primary
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    ax.add_patch(Circle((0, 0), r, fc=pal.soft(color, 0.12), ec=color, lw=2.2, zorder=2))

    ang_r = 35.0
    if sector is not None:
        a0, a1 = sector
        ax.add_patch(Wedge((0, 0), r, a0, a1, fc=pal.soft(pal.secondary, 0.22),
                           ec=pal.secondary, lw=1.8, zorder=3))
        for a in (a0, a1):
            ax.plot([0, r * np.cos(np.radians(a))], [0, r * np.sin(np.radians(a))],
                    color=pal.secondary, lw=1.8, zorder=4)
        sweep = (a1 - a0) % 360
        angle_marker(ax, (0, 0), (np.cos(np.radians(a0)), np.sin(np.radians(a0))),
                     (np.cos(np.radians(a1)), np.sin(np.radians(a1))), 0.3 * r, pal,
                     text=f"{sweep:.{digits}g}°", color=pal.secondary, fontsize=11)
        ang_r = a0 + sweep / 2 + 180 if sweep < 180 else a0 + sweep / 2
        ang_r = ang_r % 360
        if arc:
            ax.add_patch(Wedge((0, 0), r, a0, a1, width=0.001 * r, ec=pal.secondary, lw=4, zorder=5))
    if diameter:
        t = np.radians(ang_r)
        p, q = r * np.array([np.cos(t), np.sin(t)]), -r * np.array([np.cos(t), np.sin(t)])
        ax.plot(*zip(p, q), color=pal.muted, lw=1.6, zorder=4)
        ax.text(*(0.5 * (p + q) + 0.07 * r * np.array([-np.sin(t), np.cos(t)])),
                "d" if diameter is True else text_of(diameter), fontsize=11, color=pal.ink,
                ha="center", va="bottom", rotation=_upright(np.degrees(t)),
                rotation_mode="anchor", zorder=6)
    elif radius_label:
        t = np.radians(ang_r)
        p = r * np.array([np.cos(t), np.sin(t)])
        ax.plot([0, p[0]], [0, p[1]], color=pal.muted, lw=1.6, zorder=4)
        txt = fmt(r, unit, digits) if radius_label is True else text_of(radius_label)
        rot = _upright(np.degrees(t))
        ax.text(*(p / 2 + 0.07 * r * np.array([-np.sin(t), np.cos(t)])), txt, fontsize=11,
                color=pal.ink, ha="center", va="bottom", rotation=rot, rotation_mode="anchor", zorder=6)
    if center:
        ax.scatter([0], [0], s=22, color=pal.ink, zorder=7)
        ax.text(-0.07 * r, -0.07 * r, "O", fontsize=10.5, color=pal.ink, ha="right", va="top", zorder=6)
    set_extent(ax, [-r, r], [-r, r], 0.15)
    finish(fig, created, save)
    return fig, ax


@figure
def ellipse(a=2.0, b=1.0, foci=True, axes=True, eccentricity=False, digits=4, color=None,
            title=None, ax=None, figsize=(6, 4), save=None, style=None):
    """Ellipse with semi-axes ``a`` (horizontal) and ``b``, with foci, axes and eccentricity."""
    (a_, b_), unit = read_values(a, b)
    pal = get_palette(style)
    color = color or pal.primary
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    ax.add_patch(Ellipse((0, 0), 2 * a_, 2 * b_, fc=pal.soft(color, 0.12), ec=color, lw=2.2, zorder=2))
    big, small = max(a_, b_), min(a_, b_)
    c = np.sqrt(big ** 2 - small ** 2)
    horiz = a_ >= b_
    if axes:
        ax.plot([0, a_], [0, 0], color=pal.muted, lw=1.5, zorder=3)
        ax.plot([0, 0], [0, b_], color=pal.muted, lw=1.5, zorder=3)
        ax.text(a_ / 2, 0.04 * big, "a" if axes is True else text_of(axes[0]), fontsize=11,
                ha="center", va="bottom", color=pal.ink, zorder=6)
        ax.text(0.04 * big, b_ / 2, "b" if axes is True else text_of(axes[1]), fontsize=11,
                ha="left", va="center", color=pal.ink, zorder=6)
    if foci:
        F = [(-c, 0), (c, 0)] if horiz else [(0, -c), (0, c)]
        for i, f in enumerate(F, 1):
            ax.scatter(*f, s=34, color=pal.secondary, zorder=7, edgecolors=pal.bg, linewidths=1)
            ax.text(f[0], f[1] - 0.09 * big, f"F$_{i}$", fontsize=11, ha="center", va="top",
                    color=pal.deep(pal.secondary, 0.4), zorder=6)
    ax.scatter([0], [0], s=14, color=pal.ink, zorder=7)
    if eccentricity:
        ax.text(0, -b_ - 0.18 * big, f"e = c/a = {c / big:.{digits}g}", fontsize=10.5,
                color=pal.muted, ha="center", va="top")
    set_extent(ax, [-a_, a_], [-b_ - (0.2 * big if eccentricity else 0), b_], 0.15)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
# VECTORS
# ============================================================================
def _vec_label(name):
    if "$" not in name and re.fullmatch(r"[A-Za-z](_\w+)?", name):
        return rf"$\vec{{{name}}}$"
    return name


@figure
def vectors(vecs, tip_to_tail=False, resultant=False, components=False, angles=False,
            axes=True, notation=True, digits=3, title=None, ax=None, figsize=(5.5, 5),
            save=None, style=None):
    """
    2D vector diagram.

    vecs : dict {"F_1": (3, 1), "F_2": (1, 2)}  or  list of (x, y)
    tip_to_tail : chain the vectors head-to-tail
    resultant   : True | "R" -> draws the sum
    components  : projections on the axes (only without tip_to_tail)
    angles      : angle with respect to the x axis (only without tip_to_tail)
    """
    pal = get_palette(style)
    if not isinstance(vecs, dict):
        vecs = {f"v_{i + 1}": v for i, v in enumerate(vecs)}
    names = list(vecs)
    V = [np.asarray(vecs[k], float) for k in names]
    cols = pal.series(len(V))
    fig, ax, created = new_canvas(ax, figsize, pal, title)

    starts, p = [], np.zeros(2)
    for v in V:
        starts.append(p.copy())
        if tip_to_tail:
            p = p + v
    R = np.sum(V, axis=0)
    pts = [np.zeros(2)] + [s + v for s, v in zip(starts, V)] + ([R] if resultant else [])
    P = np.array(pts)
    span = max(np.ptp(P[:, 0]), np.ptp(P[:, 1]), 1e-9)

    if axes:
        xr = (min(P[:, 0].min(), 0) - 0.12 * span, max(P[:, 0].max(), 0) + 0.18 * span)
        yr = (min(P[:, 1].min(), 0) - 0.12 * span, max(P[:, 1].max(), 0) + 0.18 * span)
        arrow(ax, (xr[0], 0), (xr[1], 0), pal.hairline, lw=1.2, ms=9, z=1)
        arrow(ax, (0, yr[0]), (0, yr[1]), pal.hairline, lw=1.2, ms=9, z=1)
        ax.text(xr[1], -0.03 * span, "x", color=pal.muted, fontsize=10, ha="right", va="top")
        ax.text(0.03 * span, yr[1], "y", color=pal.muted, fontsize=10, ha="left", va="top")
        P = np.vstack([P, [xr[0], yr[0]], [xr[1], yr[1]]])

    for s, v, nm, col in zip(starts, V, names, cols):
        arrow(ax, s, s + v, col, lw=2.4, ms=15, z=5)
        L = np.hypot(*v)
        u = v / L if L > 0 else np.array([1.0, 0])
        n = np.array([-u[1], u[0]])
        if components and not tip_to_tail:
            ax.plot([s[0], s[0] + v[0]], [s[1], s[1]], color=col, lw=1.2, ls=":", zorder=2)
            ax.plot([s[0] + v[0]] * 2, [s[1], s[1] + v[1]], color=col, lw=1.2, ls=":", zorder=2)
        if angles and not tip_to_tail and L > 0:
            th = np.degrees(np.arctan2(v[1], v[0]))
            angle_marker(ax, s, (1, 0), v, 0.12 * span, pal, text=f"{th:.{digits}g}°",
                         color=col, right_angle=False, fontsize=9.5)
        lab = _vec_label(nm) if notation else nm
        ax.text(*(s + v / 2 + n * 0.045 * span * (1 if L > 0 else 0)), lab, fontsize=13,
                color=pal.deep(col, 0.35), ha="center", va="center", zorder=6)

    if resultant:
        arrow(ax, np.zeros(2), R, pal.ink, lw=2.4, ms=15, z=6, ls=(0, (5, 2.5)) if tip_to_tail else "-")
        rn = "R" if resultant is True else resultant
        u = R / np.hypot(*R)
        ax.text(*(R / 2 - np.array([-u[1], u[0]]) * 0.05 * span), _vec_label(rn) if notation else rn,
                fontsize=13, color=pal.ink, ha="center", va="center", zorder=6)
    set_extent(ax, P[:, 0], P[:, 1], 0.12)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
# FREE-BODY DIAGRAM
# ============================================================================
def _parse_force(f, i):
    if isinstance(f, dict):
        return f["label"], float(f["angle"]), f.get("magnitude"), f.get("color")
    f = tuple(f)
    return f[0], float(f[1]), (f[2] if len(f) > 2 else None), (f[3] if len(f) > 3 else None)


@figure
def free_body(forces=None, incline=None, friction=False, body="block", components=False,
              axes=False, title=None, ax=None, figsize=(5.5, 5), save=None, style=None):
    """
    Free-body diagram.

    forces : list of ``(label, angle_in_degrees[, magnitude])``. Magnitudes
             (if given) scale the arrows; without them all arrows have equal length.
    incline: angle of an inclined plane (degrees). If ``forces`` is not given, weight,
             normal (and friction if ``friction=True``) are drawn.
    body   : "block" | "circle"
    components : with an inclined plane, resolves the weight (dashed).

    >>> free_body([("N", 90), ("mg", 270), ("F", 0, 2), ("f", 180, 1)])
    >>> free_body(incline=30, friction=True, components=True)
    """
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    bw, bh = 1.0, 0.62
    th = np.radians(incline or 0.0)
    cen = np.zeros(2)
    rot = 0.0
    pts = []

    if incline is not None:
        Lr = 4.2
        base = np.array([[0, 0], [Lr, 0], [Lr, Lr * np.tan(th)]])
        ax.add_patch(Polygon(base, closed=True, fc=pal.soft(pal.muted, 0.16), ec=pal.muted, lw=1.8, zorder=1,
                             joinstyle="round"))
        s = 0.55 * Lr / np.cos(th)
        n = np.array([-np.sin(th), np.cos(th)])
        cen = s * np.array([np.cos(th), np.sin(th)]) + n * bh / 2
        rot = incline
        pts += [base[0], base[1], base[2]]
        angle_marker(ax, base[0], (1, 0), (np.cos(th), np.sin(th)), 0.55, pal, text=f"{incline:g}°",
                     color=pal.secondary, right_angle=False, fontsize=10.5)
        if forces is None:
            forces = [("N", incline + 90), ("mg", 270)]
            if friction:
                forces.append(("f", incline))

    if forces is None:
        forces = [("N", 90), ("mg", 270)]

    if body == "circle" and incline is None:
        ax.add_patch(Circle(cen, 0.42, fc=pal.soft(pal.primary, 0.2), ec=pal.primary, lw=2.2, zorder=3))
        pts += [cen - 0.42, cen + 0.42]
    else:
        c, sn = np.cos(np.radians(rot)), np.sin(np.radians(rot))
        Rm = np.array([[c, -sn], [sn, c]])
        corners = np.array([[-bw / 2, -bh / 2], [bw / 2, -bh / 2], [bw / 2, bh / 2], [-bw / 2, bh / 2]]) @ Rm.T + cen
        ax.add_patch(Polygon(corners, closed=True, fc=pal.soft(pal.primary, 0.2), ec=pal.primary,
                             lw=2.2, joinstyle="round", zorder=3))
        pts += list(corners)
    ax.scatter(*cen, s=18, color=pal.ink, zorder=8)

    parsed = [_parse_force(f, i) for i, f in enumerate(forces)]
    mags = [m for _, _, m, _ in parsed if m is not None]
    mx = max(mags) if mags else 1.0
    cols = pal.series(len(parsed))
    for (lab, ang, mag, col), dc in zip(parsed, cols):
        col = col or dc
        L = 1.35 * (mag / mx if mag is not None else 0.85) + 0.15
        d = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])
        tip = cen + d * (L + 0.35)
        arrow(ax, cen, tip, col, lw=2.4, ms=15, z=7)
        lab_t = lab if "$" in lab or not re.fullmatch(r"[A-Za-z](_\w+)?", lab) else rf"$\vec{{{lab}}}$"
        ax.text(*(tip + d * 0.16), lab_t, fontsize=13, color=pal.deep(col, 0.35), ha="center",
                va="center", zorder=9)
        pts += [tip + d * 0.3]

    if components and incline is not None:
        w = np.array([0, -1.0]) * 1.2
        par = np.array([np.cos(th), np.sin(th)])
        pr = (w @ par) * par
        pp = w - pr
        for v, lab in ((pr, "mg sin θ"), (pp, "mg cos θ")):
            arrow(ax, cen, cen + v, pal.muted, lw=1.5, ms=11, z=6, ls=(0, (3, 2)))
        ax.plot([cen[0] + pr[0]] * 1 + [cen[0] + w[0]], [cen[1] + pr[1], cen[1] + w[1]],
                color=pal.muted, lw=1.0, ls=":", zorder=2)
        ax.plot([cen[0] + pp[0], cen[0] + w[0]], [cen[1] + pp[1], cen[1] + w[1]],
                color=pal.muted, lw=1.0, ls=":", zorder=2)
        for v, lab in ((pr, r"$mg\sin\theta$"), (pp, r"$mg\cos\theta$")):
            q = cen + v
            nrm = _unit_vec(v)
            ax.text(*(q + nrm * 0.2), lab, fontsize=10, color=pal.muted, ha="center", va="center", zorder=9)
        pts += [cen + pr, cen + pp, cen + w]

    if axes:
        arrow(ax, (-1.6, -1.3), (-0.8, -1.3), pal.hairline, lw=1.2, ms=9, z=1)
        arrow(ax, (-1.6, -1.3), (-1.6, -0.5), pal.hairline, lw=1.2, ms=9, z=1)
        pts += [(-1.7, -1.4)]

    P = np.array(pts)
    set_extent(ax, P[:, 0], P[:, 1], 0.12)
    finish(fig, created, save)
    return fig, ax
