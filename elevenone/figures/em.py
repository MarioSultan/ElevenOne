"""
Electromagnetism: ``field_lines``, ``magnetic_field``, ``circuit``, ``phasors`` and ``em_wave``.
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import Circle, Polygon

from ._core import figure, get_palette, new_canvas, set_extent, finish, arrow, mix
from .solids import _canvas3d, _view

__all__ = ["field_lines", "magnetic_field", "circuit", "phasors", "em_wave"]


# ============================================================================
def _charge_patch(ax, pal, q, x, y, r):
    col = pal.secondary if q > 0 else pal.primary
    ax.add_patch(Circle((x, y), r, fc=pal.strong(col), ec=pal.ink if pal.outline else col, lw=1.6, zorder=6))
    ax.text(x, y, "+" if q > 0 else "−", fontsize=11 * r / 0.2, ha="center", va="center", zorder=7,
            color=pal.ink if pal.outline else pal.on(col), fontweight="bold")


@figure
def field_lines(charges=((1, -1, 0), (-1, 1, 0)), lines_per_charge=14, equipotentials=False, extent=None,
                title=None, ax=None, figsize=(5.6, 4.4), save=None, style=None):
    """
    Electric field lines of point charges ``[(q, x, y), ...]`` (dipole by default).
    ``equipotentials=True`` adds the equipotential surfaces (dashed).
    """
    pal = get_palette(style)
    Q = np.array(charges, float)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    if extent is None:
        sp = max(np.ptp(Q[:, 1]), np.ptp(Q[:, 2]), 1.0)
        cx, cy = Q[:, 1].mean(), Q[:, 2].mean()
        extent = (cx - 1.9 * sp - 0.6, cx + 1.9 * sp + 0.6, cy - 1.4 * sp - 0.6, cy + 1.4 * sp + 0.6)
    x0, x1, y0, y1 = extent

    def E(p):
        d = p[None, :] - Q[:, 1:]
        r2 = (d ** 2).sum(1) + 1e-12
        return (Q[:, 0:1] * d / r2[:, None] ** 1.5).sum(0)

    sign = 1.0
    seeds_from = Q[Q[:, 0] > 0]
    if len(seeds_from) == 0:
        seeds_from, sign = Q[Q[:, 0] < 0], -1.0
    r0 = 0.13
    for q, cx_, cy_ in seeds_from:
        n = max(int(round(lines_per_charge * abs(q))), 4)
        for k in range(n):
            a = 2 * np.pi * (k + 0.5) / n
            p = np.array([cx_ + r0 * np.cos(a), cy_ + r0 * np.sin(a)])
            pts = [p.copy()]
            h = 0.05
            for _ in range(4000):
                f = sign * E(p)
                nf = np.hypot(*f)
                if nf < 1e-9:
                    break
                p1 = p + 0.5 * h * f / nf
                f2 = sign * E(p1)
                p = p + h * f2 / (np.hypot(*f2) + 1e-12)
                pts.append(p.copy())
                if not (x0 - 0.5 < p[0] < x1 + 0.5 and y0 - 0.5 < p[1] < y1 + 0.5):
                    break
                if any(np.hypot(*(p - qq[1:])) < r0 * 0.9 for qq in Q if qq[0] * sign < 0):
                    break
            P = np.array(pts)
            ax.plot(P[:, 0], P[:, 1], color=pal.primary if not pal.outline else pal.ink, lw=1.4, zorder=3)
            seg = np.hypot(*np.diff(P, axis=0).T).cumsum()
            for frac in (0.35,):
                if len(seg) and seg[-1] > 0.8:
                    j = np.searchsorted(seg, frac * seg[-1])
                    j = min(max(j, 1), len(P) - 2)
                    arrow(ax, P[j], P[j + 1], pal.primary if not pal.outline else pal.ink, lw=1.4, ms=10, z=4)
    if equipotentials:
        X, Y = np.meshgrid(np.linspace(x0, x1, 300), np.linspace(y0, y1, 300))
        V = sum(q / np.maximum(np.hypot(X - x, Y - y), 0.05) for q, x, y in Q)
        lv = np.array([-4, -2, -1, -0.5, -0.2, 0.2, 0.5, 1, 2, 4])
        ax.contour(X, Y, V, levels=lv, colors=[pal.secondary if not pal.outline else pal.ink], linewidths=0.9,
                   linestyles="--", zorder=2)
    for q, x, y in Q:
        _charge_patch(ax, pal, q, x, y, 0.1 + 0.07 * np.sqrt(abs(q)))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def magnetic_field(wires=None, kind="two_wires", extent=3.0, density=0.9, title=None, ax=None,
                   figsize=(5.2, 4.4), save=None, style=None):
    """
    Magnetic field lines of wires perpendicular to the plane: ``wires=[(I, x, y), ...]``
    (I>0 out of the page ⊙, I<0 into the page ⊗). ``kind`` presets: "wire", "two_wires", "antiparallel",
    "helmholtz", "solenoid" (cross-sections).
    """
    pal = get_palette(style)
    if wires is None:
        wires = {"wire": [(1, 0, 0)], "two_wires": [(1, -1, 0), (1, 1, 0)],
                 "antiparallel": [(1, -1, 0), (-1, 1, 0)],
                 "helmholtz": [(1, -0.8, 1.0), (-1, -0.8, -1.0), (1, 0.8, 1.0), (-1, 0.8, -1.0)],
                 "solenoid": [(s, x, s * 0.9) for x in np.linspace(-1.8, 1.8, 7) for s in (1, -1)]}[kind]
    W = np.array(wires, float)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    lim = extent
    xs = np.linspace(-lim * 1.25, lim * 1.25, 260)
    ys = np.linspace(-lim, lim, 260)
    X, Y = np.meshgrid(xs, ys)
    Bx = np.zeros_like(X); By = np.zeros_like(X)
    for I, x, y in W:
        dx, dy = X - x, Y - y
        r2 = dx ** 2 + dy ** 2 + 1e-4
        Bx += -I * dy / r2
        By += I * dx / r2
    mask = np.zeros_like(X, bool)
    for I, x, y in W:
        mask |= np.hypot(X - x, Y - y) < 0.16
    Bx = np.ma.array(Bx, mask=mask); By = np.ma.array(By, mask=mask)
    ax.streamplot(X, Y, Bx, By, color=pal.primary if not pal.outline else pal.ink, density=density, linewidth=1.3,
                  arrowsize=1.1, zorder=2)
    for I, x, y in W:
        ax.add_patch(Circle((x, y), 0.15, fc=pal.bg, ec=pal.ink if pal.outline else (pal.secondary if I > 0 else pal.ink), lw=1.8, zorder=6))
        if I > 0:
            ax.scatter([x], [y], s=14, color=pal.ink, zorder=7)
        else:
            d = 0.085
            ax.plot([x - d, x + d], [y - d, y + d], color=pal.ink, lw=1.5, zorder=7)
            ax.plot([x - d, x + d], [y + d, y - d], color=pal.ink, lw=1.5, zorder=7)
    ax.set_xlim(-lim * 1.25, lim * 1.25)
    ax.set_ylim(-lim, lim)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
def _zig(n=6, a=0.45, h=0.2):
    xs = np.linspace(-a, a, n + 1)
    ys = [0] + [h * (1 if i % 2 == 0 else -1) for i in range(n - 1)] + [0]
    return np.c_[np.r_[-0.6, xs, 0.6], np.r_[0, ys, 0]]


def _coil(n=4):
    pts = [(-0.6, 0), (-0.4, 0)]
    for k in range(n):
        cx = -0.3 + 0.2 * k
        t = np.linspace(np.pi, 0, 18)
        pts += list(np.c_[cx + 0.1 * np.cos(t), 0.2 * np.sin(t)])
    pts += [(0.4, 0), (0.6, 0)]
    return np.array(pts)


def _symbol(kind):
    """-> (polylines, circles, texts, thick) in local coordinates (total length 1.2, x axis)."""
    L = [np.array([[-0.6, 0], [-0.3, 0]]), np.array([[0.3, 0], [0.6, 0]])]
    if kind == "R":
        return [_zig()], [], [], []
    if kind == "C":
        return [np.array([[-0.6, 0], [-0.08, 0]]), np.array([[-0.08, -0.32], [-0.08, 0.32]]),
                np.array([[0.08, -0.32], [0.08, 0.32]]), np.array([[0.08, 0], [0.6, 0]])], [], [], []
    if kind == "L":
        return [_coil()], [], [], []
    if kind == "V":
        return [np.array([[-0.6, 0], [-0.12, 0]]), np.array([[-0.12, -0.32], [-0.12, 0.32]]),
                np.array([[0.12, 0], [0.6, 0]])], [], [("+", -0.3, 0.3)], [np.array([[0.12, -0.18], [0.12, 0.18]])]
    if kind == "AC":
        t = np.linspace(-0.2, 0.2, 40)
        return L + [np.c_[t, 0.1 * np.sin(np.pi * t / 0.2)]], [(0, 0, 0.3)], [], []
    if kind == "S":
        return [np.array([[-0.6, 0], [-0.3, 0]]), np.array([[-0.3, 0], [0.28, 0.32]]), np.array([[0.3, 0], [0.6, 0]])], [], [], []
    if kind == "lamp":
        d = 0.3 * np.sqrt(0.5)
        return L + [np.array([[-d, -d], [d, d]]), np.array([[-d, d], [d, -d]])], [(0, 0, 0.3)], [], []
    if kind in ("A", "Vm"):
        return L, [(0, 0, 0.3)], [("A" if kind == "A" else "V", 0, 0)], []
    if kind == "D":
        return [np.array([[-0.6, 0], [-0.15, 0]]), np.array([[-0.15, -0.22], [-0.15, 0.22], [0.15, 0], [-0.15, -0.22]]),
                np.array([[0.15, -0.22], [0.15, 0.22]]), np.array([[0.15, 0], [0.6, 0]])], [], [], []
    raise ValueError(f"Unknown component: {kind!r}. Use R, C, L, V, AC, S, lamp, A, Vm, D.")


def _parse(el):
    m = re.match(r"\s*([A-Za-z]+?)(\d*)\s*(?:=\s*(.*))?$", el)
    if not m:
        raise ValueError(f"Invalid element: {el!r}")
    kind = m.group(1)
    kind = {"r": "R", "c": "C", "l": "L", "v": "V", "ac": "AC", "s": "S", "bulb": "lamp", "a": "A", "vm": "Vm", "d": "D"}.get(kind.lower(), kind)
    name = (m.group(1) + m.group(2)) if kind in ("R", "C", "L", "V") and m.group(1) == kind else (m.group(1) + m.group(2) if kind not in ("A", "Vm", "lamp", "S", "D", "AC") else "")
    label = f"{m.group(1) if kind in ('R','C','L','V') else ''}{m.group(2)}"
    val = m.group(3)
    txt = (f"{label} = {val}" if val and label else val or label)
    return kind, txt


def _draw_symbol(ax, pal, kind, c, ang, txt, off_dir, lw=2.0, z=4, ha="center"):
    polys, circles, texts, thick = _symbol(kind)
    ca, sa = np.cos(ang), np.sin(ang)
    R = np.array([[ca, -sa], [sa, ca]])
    tr = lambda P: np.asarray(P) @ R.T + c
    for P in polys:
        Q = tr(P)
        ax.plot(Q[:, 0], Q[:, 1], color=pal.ink, lw=lw, zorder=z, solid_joinstyle="round", solid_capstyle="round")
    for P in thick:
        Q = tr(P)
        ax.plot(Q[:, 0], Q[:, 1], color=pal.ink, lw=lw * 2.4, zorder=z, solid_capstyle="butt")
    for cx, cy, r in circles:
        ax.add_patch(Circle(tr([[cx, cy]])[0], r, fc=pal.bg, ec=pal.ink, lw=lw, zorder=z - 0.5))
    for s, x, y in texts:
        q = tr([[x, y]])[0]
        ax.text(*q, s, fontsize=13 if s != "+" else 12, ha="center", va="center", color=pal.ink, zorder=z + 1, fontweight="bold")
    if txt:
        q = c + np.array(off_dir) * 0.55
        ax.text(*q, txt, fontsize=11.5, ha=ha, va="center", color=pal.ink, zorder=z + 1)


@figure
def circuit(elements=None, height=2.2, spacing=2.1, parts=None, wires=None, nodes=None, title=None, ax=None,
            figsize=None, save=None, style=None):
    """
    Loop circuit schematic. ``elements`` are placed on the top branch from left to right;
    the first source ("V" battery or "AC") goes on the left side. For parallel branches use
    ``("parallel", [[branch1...], [branch2...]])``.

    Components: "R", "C", "L", "V", "AC", "S" (switch), "lamp", "A" (ammeter),
    "Vm" (voltmeter), "D" (diode). Values: ``"R1=100 Ω"``, ``"C=10 µF"``.

    >>> circuit(["V=12 V", "S", "R1=100 Ω", ("parallel", [["C=10 µF"], ["L=1 mH", "R2=47 Ω"]])])

    **Free mode** (everything explicit, on a grid where one component is 1.2 long)::

        circuit(parts=[("V", (0, 0), (0, 3), "V=9 V"), ("R", (0, 3), (3, 3), "R1=1 kΩ"),
                       ("C", (3, 3), (3, 0), "C=1 µF"), dict(kind="D", a=(3, 3), b=(6, 3), label="D1")],
                wires=[[(0, 0), (6, 0), (6, 3)], [(3, 0), (3, 0.5)]], nodes=[(3, 3), (3, 0)])

    Each part is ``(kind, a, b[, label])`` or ``dict(kind, a, b, label)``; wires are polylines
    ``[(x, y), ...]``; ``nodes`` draws junction dots. Terminals are added between ``a`` and ``b``.
    """
    pal = get_palette(style)
    if parts is not None:
        return _circuit_free(pal, parts, wires or [], nodes or [], title, ax, figsize, save)
    els = list(elements)
    src = None
    left_pad = 0.5
    for i, e in enumerate(els):
        if isinstance(e, str) and _parse(e)[0] in ("V", "AC"):
            src = els.pop(i)
            break
    H = height
    # --- total width
    BS = 2.5
    widths = [(len(e[1]) * BS + 0.4 if isinstance(e, tuple) else spacing) for e in els]
    x_end = 0.5 + sum(widths) + 0.5
    figsize = figsize or (0.5 * x_end + 1.6, 0.55 * H + 1.8)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    lw = 2.0
    wire = lambda P: ax.plot(*zip(*P), color=pal.ink, lw=lw, zorder=3, solid_joinstyle="round", solid_capstyle="round")
    # left side
    if src:
        k, t = _parse(src)
        wire([(0, H), (0, H / 2 + 0.6)]); wire([(0, H / 2 - 0.6), (0, 0)])
        _draw_symbol(ax, pal, k, np.array([0.0, H / 2]), np.pi / 2, t, (-0.9, 0), ha="right")
        left_pad = 0.5 + 0.095 * len(t)
    else:
        wire([(0, 0), (0, H)])
    wire([(0, 0), (x_end, 0)])
    wire([(x_end, 0), (x_end, H)])
    cur = 0.5
    prev = (0.0, H)
    for e, w in zip(els, widths):
        if isinstance(e, tuple):
            branches = e[1]
            xb = [cur + 0.9 + BS * i for i in range(len(branches))]
            wire([prev, (xb[0], H)])
            wire([(xb[0], H), (xb[-1], H)])
            wire([(xb[0], 0), (xb[-1], 0)])
            for x_, br in zip(xb, branches):
                n = len(br)
                ys = np.linspace(H, 0, n + 2)[1:-1]
                wire([(x_, H), (x_, ys[0] + 0.6)])
                for j, (y_, el) in enumerate(zip(ys, br)):
                    k, t = _parse(el)
                    _draw_symbol(ax, pal, k, np.array([x_, y_]), -np.pi / 2, t, (0.8, 0), ha="left")
                    nxt = ys[j + 1] + 0.6 if j + 1 < n else 0
                    wire([(x_, y_ - 0.6), (x_, nxt)])
            prev = (xb[-1], H)
            cur += w
        else:
            k, t = _parse(e)
            c = np.array([cur + w / 2, H])
            wire([prev, (c[0] - 0.6, H)])
            _draw_symbol(ax, pal, k, c, 0.0, t, (0, 0.72))
            prev = (c[0] + 0.6, H)
            cur += w
    wire([prev, (x_end, H)])
    ax.set_xlim(-(left_pad + 0.3) if src else -0.5, x_end + 0.5)
    ax.set_ylim(-0.5, H + 1.2)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def phasors(R=3.0, XL=5.0, XC=1.5, kind="voltage", title=None, ax=None, figsize=(5, 4.2), save=None, style=None):
    """Phasor diagram of a series RLC circuit (voltages or impedances). Computes Z and the phase φ."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    X = XL - XC
    Z = np.hypot(R, X)
    phi = np.degrees(np.arctan2(X, R))
    v = kind == "voltage"
    nm = {"R": r"$V_R$" if v else "R", "L": r"$V_L$" if v else r"$X_L$", "C": r"$V_C$" if v else r"$X_C$",
          "Z": r"$V$" if v else "Z"}
    arrow(ax, (-0.3, 0), (R * 1.25 + 0.5, 0), pal.hairline, lw=1.2, ms=9, z=1)
    arrow(ax, (0, -XC * 1.2 - 0.3), (0, XL * 1.2 + 0.4), pal.hairline, lw=1.2, ms=9, z=1)
    arrow(ax, (0, 0), (R, 0), pal.primary, lw=2.6, ms=15, z=5)
    ax.text(R / 2, -0.22, nm["R"], fontsize=13, ha="center", va="top", color=pal.deep(pal.primary, .3))
    arrow(ax, (0, 0), (0, XL), pal.secondary, lw=2.6, ms=15, z=5)
    ax.text(-0.15, XL / 2, nm["L"], fontsize=13, ha="right", va="center", color=pal.deep(pal.secondary, .3))
    arrow(ax, (0, 0), (0, -XC), pal.accent_mid if not pal.outline else pal.ink, lw=2.6, ms=15, z=5)
    ax.text(-0.15, -XC / 2, nm["C"], fontsize=13, ha="right", va="center", color=pal.deep(pal.accent_mid, .3))
    ax.plot([R, R], [0, X], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
    ax.plot([0, R], [X, X], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
    arrow(ax, (0, 0), (R, X), pal.ink, lw=2.8, ms=16, z=6)
    ax.text(R / 2 + 0.1, X / 2 + 0.28, nm["Z"], fontsize=14, ha="center", color=pal.ink)
    from ._draw import arc_text
    arc_text(ax, (0, 0), 0.9, 0, phi, rf"$\varphi={phi:.1f}^\circ$", pal.muted, rt=1.8, fs=10.5)
    ax.set_xlim(-1.4, R * 1.35 + 0.7)
    ax.set_ylim(-XC * 1.3 - 0.6, XL * 1.25 + 0.5)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def em_wave(cycles=2.0, polarization="linear", title=None, ax=None, figsize=(6.5, 3.6), save=None, style=None):
    """Plane electromagnetic wave: E (vertical) and B (horizontal) in phase, propagating along x."""
    pal = get_palette(style)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    L = cycles * 2 * np.pi
    x = np.linspace(0, L, 400)
    E = np.sin(x)
    ax.plot(x, 0 * x, 0 * x, color=pal.ink, lw=1.4, zorder=2)
    ax.plot(x, 0 * x, E, color=pal.primary, lw=2.6, zorder=6)
    ax.plot(x, E, 0 * x, color=pal.secondary if not pal.outline else pal.ink, lw=2.6, zorder=6,
            ls="-" if not pal.outline else (0, (5, 2)))
    xs = np.linspace(0.3, L - 0.3, int(cycles * 14))
    for xx in xs:
        ax.plot([xx, xx], [0, 0], [0, np.sin(xx)], color=pal.primary, lw=1.0, alpha=0.8, zorder=3)
        ax.plot([xx, xx], [0, np.sin(xx)], [0, 0], color=pal.secondary if not pal.outline else pal.ink, lw=1.0, alpha=0.8, zorder=3)
    ax.quiver([L + 0.1], [0], [0], [1.6], [0], [0], color=pal.ink, arrow_length_ratio=0.25, lw=2)
    ax.text(L + 1.9, 0, 0, r"$\vec k$", fontsize=14, color=pal.ink)
    ax.text(L * 0.14, 0, 1.4, r"$\vec E$", fontsize=14, color=pal.deep(pal.primary, .3), ha="center")
    ax.text(L * 0.14, 1.4, 0, r"$\vec B$", fontsize=14, color=pal.deep(pal.secondary, .3), ha="center")
    ax.set_xlim(0, L + 2.2)
    ax.set_ylim(-1.5, 1.5)
    ax.set_zlim(-1.5, 1.5)
    ax.set_box_aspect((3.0, 1, 1), zoom=1.3)
    ax.set_proj_type("ortho")
    ax.computed_zorder = False
    ax.view_init(elev=24, azim=-50)
    ax.set_axis_off()
    finish(fig, created, save, tight=False)
    return fig, ax


def _circuit_free(pal, parts, wires, nodes, title, ax, figsize, save):
    P = []
    plist = []
    for pt in parts:
        d = dict(kind=pt[0], a=pt[1], b=pt[2], label=pt[3] if len(pt) > 3 else None) if not isinstance(pt, dict) else dict(pt)
        a, b = np.asarray(d["a"], float), np.asarray(d["b"], float)
        if np.hypot(*(b - a)) < 1.2 - 1e-9:
            raise ValueError("Each component needs an a–b distance of at least 1.2.")
        plist.append((d, a, b))
        P += [a, b]
    for w in wires:
        P += [np.asarray(q, float) for q in w]
    P += [np.asarray(n, float) for n in nodes]
    P = np.array(P)
    ext = P.max(0) - P.min(0)
    figsize = figsize or (0.62 * ext[0] + 1.6, 0.62 * ext[1] + 1.8)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    lw = 2.0
    for w in wires:
        Q = np.array(w, float)
        ax.plot(Q[:, 0], Q[:, 1], color=pal.ink, lw=lw, zorder=3, solid_joinstyle="round", solid_capstyle="round")
    for d, a, b in plist:
        c = (a + b) / 2
        u = (b - a) / np.hypot(*(b - a))
        ang = np.arctan2(u[1], u[0])
        for p0, p1 in ((a, c - u * 0.6), (c + u * 0.6, b)):
            ax.plot(*zip(p0, p1), color=pal.ink, lw=lw, zorder=3, solid_capstyle="round")
        kind = _parse(d["kind"])[0] if isinstance(d["kind"], str) else d["kind"]
        n = np.array([-u[1], u[0]])
        if n[1] < 0 or (abs(n[1]) < 1e-9 and n[0] < 0):
            n = -n
        lab = d.get("label")
        txt = None
        if lab:
            txt = _parse(lab)[1] if "=" in lab else lab
        _draw_symbol(ax, pal, kind, c, ang, txt, n, ha="left" if abs(n[0]) > 0.7 else "center")
    for q in nodes:
        ax.scatter(*q, s=40, color=pal.ink, zorder=6)
    ax.set_xlim(P[:, 0].min() - 1.0, P[:, 0].max() + 1.0)
    ax.set_ylim(P[:, 1].min() - 0.8, P[:, 1].max() + 0.9)
    finish(fig, created, save, tight=False)
    return fig, ax
