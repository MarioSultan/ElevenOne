"""
Solid state: ``lattice2d``, ``crystal``, ``brillouin_zone``, ``band_structure``,
``band_diagram``, ``pn_junction``, ``dos``, ``phonons`` and ``bragg``.
"""
from __future__ import annotations

import itertools

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle

from ._core import (figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow,
                    dimension_line, mix, apply_rc)
from ._draw import arc_text, box_label
from .solids import _canvas3d, _view, _draw_poly, _orient, _seg, _txt, _clampview, HIDDEN

__all__ = ["lattice2d", "crystal", "brillouin_zone", "band_structure", "band_diagram", "pn_junction",
           "dos", "phonons", "bragg"]


# ============================================================================
def _clip(poly, n, c):
    """Clip the polygon with the half-plane n·x <= c (Sutherland–Hodgman)."""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        dp, dq = n @ p - c, n @ q - c
        if dp <= 0:
            out.append(p)
        if dp * dq < 0:
            out.append(p + (q - p) * dp / (dp - dq))
    return np.array(out)


def _wigner_seitz(a1, a2):
    big = 6 * max(np.hypot(*a1), np.hypot(*a2))
    poly = np.array([[-big, -big], [big, -big], [big, big], [-big, big]], float)
    for i, j in itertools.product(range(-2, 3), repeat=2):
        if (i, j) == (0, 0):
            continue
        R = i * a1 + j * a2
        poly = _clip(poly, R / np.hypot(*R), np.hypot(*R) / 2)
    return poly


@figure
def lattice2d(kind="hexagonal", a=1.0, b=None, gamma=None, n=3, cell=True, vectors=True,
              wigner_seitz=False, bonds=None, a1=None, a2=None, basis=None, title=None, ax=None,
              figsize=(5.4, 4.6), save=None, style=None):
    """
    2D Bravais lattice: "square", "rectangular", "hexagonal", "oblique" or "honeycomb" (graphene,
    2-atom basis with bonds). ``cell`` shades the primitive cell, ``wigner_seitz`` draws
    the Wigner–Seitz cell and ``vectors`` the primitive vectors a₁, a₂.

    **Explicit**: ``a1=(x, y), a2=(x, y)`` set the primitive vectors and ``basis=[("A", (f1, f2)),
    ("B", (0.5, 0.5))]`` the basis (fractional coordinates, with species names); ``bonds=d`` joins with
    a line the atoms at distance ≤ d::

        lattice2d(a1=(1, 0), a2=(0.3, 1.1), basis=[("Na", (0, 0)), ("Cl", (0.5, 0.5))], bonds=0.8)
    """
    pal = get_palette(style)
    species_basis = basis
    basis = [(0.0, 0.0)]
    if a1 is not None and a2 is not None:
        a1, a2 = np.array(a1, float), np.array(a2, float)
        a = float(np.hypot(*a1))
    elif kind == "square":
        a1, a2 = np.array([a, 0.0]), np.array([0.0, a])
    elif kind == "rectangular":
        a1, a2 = np.array([a, 0.0]), np.array([0.0, b or 1.5 * a])
    elif kind in ("hexagonal", "honeycomb"):
        a1, a2 = np.array([a, 0.0]), np.array([a / 2, a * np.sqrt(3) / 2])
        if kind == "honeycomb":
            basis = [(0.0, 0.0), (1 / 3, 1 / 3)]
    elif kind == "oblique":
        bb, g = (b or 1.35 * a), np.radians(gamma or 70)
        a1, a2 = np.array([a, 0.0]), np.array([bb * np.cos(g), bb * np.sin(g)])
    else:
        raise ValueError("kind: square, rectangular, hexagonal, oblique, honeycomb")
    sp_names = None
    if species_basis is not None:
        sp_names = [x[0] for x in species_basis]
        basis = [tuple(x[1]) for x in species_basis]
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    lim = n * a * 0.9
    pts = []
    for i, j in itertools.product(range(-n - 2, n + 3), repeat=2):
        for k, (f1, f2) in enumerate(basis):
            p = (i + f1) * a1 + (j + f2) * a2
            if abs(p[0]) <= lim * 1.25 and abs(p[1]) <= lim:
                pts.append((p, k))
    if cell:
        P = np.array([[0, 0], a1, a1 + a2, a2])
        ax.add_patch(Polygon(P, closed=True, fc=pal.soft(pal.primary, 0.2), ec=pal.primary, lw=1.6, zorder=1,
                             hatch="///" if pal.outline else None))
    if wigner_seitz:
        W = _wigner_seitz(a1, a2)
        ax.add_patch(Polygon(W, closed=True, fc=pal.soft(pal.secondary, 0.18), ec=pal.secondary, lw=1.8, ls=(0, (4, 2)), zorder=2))
    if kind == "honeycomb":
        A = [p for p, k in pts if k == 0]; B = [p for p, k in pts if k == 1]
        dmin = a / np.sqrt(3)
        for p in A:
            for q in B:
                if abs(np.hypot(*(p - q)) - dmin) < 1e-6:
                    ax.plot(*zip(p, q), color=pal.ink, lw=2.0, zorder=3)
    cols = [pal.ink if pal.outline else pal.primary, pal.secondary]
    if sp_names:
        uniq = list(dict.fromkeys(sp_names))
        scol = dict(zip(uniq, pal.series(len(uniq))))
        cols = [scol[n_] for n_ in sp_names]
    if isinstance(bonds, (int, float)) and not isinstance(bonds, bool):
        for (p, k1), (q, k2) in itertools.combinations(pts, 2):
            if 1e-6 < np.hypot(*(p - q)) <= bonds + 1e-6:
                ax.plot(*zip(p, q), color=pal.ink, lw=2.0, zorder=3)
    for p, k in pts:
        ax.add_patch(Circle(p, 0.07 * a * (1.4 if sp_names else 1.0),
                            fc=pal.bg if (pal.outline and k % 2 == 1) else (pal.ink if pal.outline else cols[k]),
                            ec=pal.ink, lw=1.3, zorder=5))
    if vectors:
        arrow(ax, (0, 0), a1, pal.ink, lw=2.4, ms=14, z=7)
        arrow(ax, (0, 0), a2, pal.ink, lw=2.4, ms=14, z=7)
        ax.text(*(a1 * 0.5 + [0, -0.14 * a]), r"$\vec a_1$", fontsize=13, ha="center", va="top", color=pal.ink, zorder=8)
        ax.text(*(a2 * 0.5 + [-0.15 * a, 0.02 * a]), r"$\vec a_2$", fontsize=13, ha="right", va="center", color=pal.ink, zorder=8)
    if sp_names and not pal.outline:
        for i_, (nm, col) in enumerate(scol.items()):
            ax.text(-lim * 1.2, lim * (0.92 - 0.12 * i_), f"● {nm}", color=pal.deep(col, .3), fontsize=12, va="center")
    ax.set_xlim(-lim * 1.25, lim * 1.25)
    ax.set_ylim(-lim, lim)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
_CELLS = {
    "sc": ([("A", (0, 0, 0))], None),
    "bcc": ([("A", (0, 0, 0)), ("A", (.5, .5, .5))], None),
    "fcc": ([("A", p) for p in [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)]], None),
    "diamond": ([("A", p) for p in [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5),
                                    (.25, .25, .25), (.75, .75, .25), (.75, .25, .75), (.25, .75, .75)]], 0.4330127),
    "zincblende": ([("A", p) for p in [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)]] +
                   [("B", p) for p in [(.25, .25, .25), (.75, .75, .25), (.75, .25, .75), (.25, .75, .75)]], 0.4330127),
    "nacl": ([("A", p) for p in [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)]] +
             [("B", p) for p in [(.5, 0, 0), (0, .5, 0), (0, 0, .5), (.5, .5, .5)]], 0.5),
    "cscl": ([("A", (0, 0, 0)), ("B", (.5, .5, .5))], 0.8660254),
}


def _expand(basis):
    out = {}
    for sp, f in basis:
        opts = [[c, c + 1] if abs(c) < 1e-9 else [c] for c in f]
        for p in itertools.product(*opts):
            if all(-1e-9 <= c <= 1 + 1e-9 for c in p):
                out[(sp, tuple(np.round(p, 6)))] = (sp, np.array(p))
    return list(out.values())


@figure
def crystal(kind="fcc", species=("A", "B"), bonds=None, atom_size=1.0, atoms=None, cell=(1, 1, 1),
            angles=(90, 90, 90), radii=None, elev=20, azim=-60, title=None, ax=None,
            figsize=(4.8, 4.8), save=None, style=None):
    """
    3D unit cell: "sc", "bcc", "fcc", "diamond", "zincblende", "nacl", "cscl" or "hcp".
    Dashed hidden edges, atoms sorted by depth. ``bonds`` (bool): nearest-neighbour bonds
    (on by default for diamond/zincblende/NaCl/CsCl).

    **Explicit cell** (any crystal, even triclinic)::

        crystal(atoms=[("Ti", (0, 0, 0)), ("O", (0.3, 0.3, 0)), ("O", (0.5, 0.5, 0.5))],   # fractional coords
                cell=(4.59, 4.59, 2.96), angles=(90, 90, 90),                               # a, b, c (Å) and α, β, γ (°)
                radii={"Ti": 1.2, "O": 0.8}, bonds=[("Ti", "O", 2.1)])                      # (species A, species B, max d)

    ``bonds`` in explicit mode: ``True`` (nearest neighbours) or a list ``(species_a, species_b, max_distance)``.
    """
    custom = atoms
    atoms = None
    cust_cols = {}
    pal = get_palette(style)
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    if custom is not None:
        a_, b_, c_ = cell
        al, be, ga = np.radians(angles)
        va = np.array([a_, 0, 0])
        vb = np.array([b_ * np.cos(ga), b_ * np.sin(ga), 0])
        cx = c_ * np.cos(be)
        cy = c_ * (np.cos(al) - np.cos(be) * np.cos(ga)) / np.sin(ga)
        vc = np.array([cx, cy, np.sqrt(max(c_ ** 2 - cx ** 2 - cy ** 2, 0))])
        M = np.array([va, vb, vc])
        Vc = np.array(list(itertools.product((0, 1), repeat=3)), float) @ M
        faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
        atoms = [(sp, np.array(f, float) @ M) for sp, f in _expand([(sp, tuple(f)) for sp, f in custom])]
        center = M.sum(0) / 2
        V = Vc
        thr, pairs_thr = None, None
        names = list(dict.fromkeys(sp for sp, _ in custom))
        cust_cols = dict(zip(names, pal.series(len(names))))
        kind = "custom"
    elif kind == "hcp":
        c = 1.633
        t = np.radians(np.arange(6) * 60)
        ring = np.c_[np.cos(t), np.sin(t)]
        Vc = np.vstack([np.c_[ring, np.zeros(6)], np.c_[ring, np.full(6, c)]])
        faces = [list(range(6)), list(range(6, 12))] + [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)]
        atoms = [("A", v) for v in Vc] + [("A", np.array([0, 0, 0.0])), ("A", np.array([0, 0, c]))]
        for ang in (30, 150, 270):
            atoms.append(("A", np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang)), c / 2]) / np.sqrt(3)))
        center = np.array([0, 0, c / 2])
        V = Vc
        thr = None
        pairs_thr = 1.0
    elif kind in _CELLS:
        basis, thr = _CELLS[kind]
        atoms = _expand(basis)
        Vc = np.array(list(itertools.product((0, 1), repeat=3)), float)
        faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
        center = np.array([.5, .5, .5])
        V = Vc
        pairs_thr = thr
    else:
        raise ValueError(f"kind: {sorted(_CELLS) + ['hcp']}")
    _draw_poly(ax, V - center, faces, pal, pal.primary, elev, azim, fill=False, lw=1.6)
    pos = [(sp, p - center) for sp, p in atoms]
    species_cols = {"A": pal.primary, "B": pal.secondary}
    want_bonds = (thr is not None) if bonds is None else bonds
    if kind == "custom" and want_bonds:
        rules = bonds if isinstance(bonds, (list, tuple)) else None
        dmin = min(np.linalg.norm(p1 - p2) for (_, p1), (_, p2) in itertools.combinations(pos, 2) if np.linalg.norm(p1 - p2) > 1e-6)
        for (s1, p1), (s2, p2) in itertools.combinations(pos, 2):
            dd = np.linalg.norm(p1 - p2)
            if rules is None:
                ok = dd < dmin * 1.08
            else:
                ok = any({s1, s2} == {ra, rb} and dd <= dm + 1e-6 for ra, rb, dm in rules)
            if ok:
                _seg(ax, p1, p2, pal.tone(0.45), 1.6, z=5)
    elif want_bonds and kind != "hcp":
        for (s1, p1), (s2, p2) in itertools.combinations(pos, 2):
            if abs(np.linalg.norm(p1 - p2) - pairs_thr) < 1e-3 and (kind != "nacl" or s1 != s2):
                _seg(ax, p1, p2, pal.tone(0.45), 1.6, z=5)
    pos.sort(key=lambda sp: sp[1] @ cam)
    base = 620 * atom_size * (1.0 if kind != "hcp" else 0.5)
    for z, (sp, p) in enumerate(pos):
        col = (cust_cols if kind == "custom" else species_cols).get(sp, pal.primary)
        if kind == "custom":
            sz = base * 0.3 * (radii or {}).get(sp, 1.0) ** 2 / 1.2
            fcol = pal.bg if (pal.outline and list(cust_cols).index(sp) % 2 == 1) else (pal.ink if pal.outline else col)
        else:
            sz = base * (0.30 if sp == "A" else 0.4) ** 1.0 / (1.2 if kind in ("sc", "bcc", "fcc") else 1)
            fcol = pal.bg if (pal.outline and sp == "B") else (pal.ink if pal.outline else col)
        ax.scatter(*p, s=sz,
                   color=fcol,
                   edgecolors=pal.ink if pal.outline else pal.deep(col, 0.45), linewidths=1.3, depthshade=False, zorder=8 + z * 0.01)
    allp = np.array([p for _, p in pos] + list(V - center))
    r = np.ptp(allp, axis=0).max() / 2 * 1.1
    ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(-r, r)
    ax.set_box_aspect((1, 1, 1), zoom=1.2)
    ax.set_proj_type("ortho")
    ax.computed_zorder = False
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    if kind == "custom" and len(cust_cols) > 1 and not pal.outline:
        for i_, (nm, col) in enumerate(cust_cols.items()):
            ax.text2D(0.04, 0.94 - 0.06 * i_, f"● {nm}", transform=ax.transAxes, color=pal.deep(col, .3), fontsize=12)
    elif any(s == "B" for s, _ in pos) and not pal.outline:
        ax.text2D(0.04, 0.94, f"● {species[0]}", transform=ax.transAxes, color=pal.deep(pal.primary, .3), fontsize=12)
        ax.text2D(0.04, 0.88, f"● {species[1]}", transform=ax.transAxes, color=pal.deep(pal.secondary, .3), fontsize=12)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
def _faces_from_planes(V, planes):
    faces = []
    for n, off in planes:
        n = np.asarray(n, float)
        idx = [i for i, v in enumerate(V) if abs(n @ v - off) < 1e-6]
        if len(idx) < 3:
            continue
        P = V[idx]
        c = P.mean(0)
        a1 = np.cross(n, [0.3, 0.5, 0.8]); a1 /= np.linalg.norm(a1)
        a2 = np.cross(n, a1)
        ang = [np.arctan2((p - c) @ a2, (p - c) @ a1) for p in P]
        faces.append([idx[j] for j in np.argsort(ang)])
    return faces


def _bz3d(kind):
    if kind == "sc":
        V = np.array(list(itertools.product((-.5, .5), repeat=3)))
        pl = [(e * s, .5) for e in np.eye(3) for s in (1, -1)]
        pts = {"Γ": (0, 0, 0), "X": (.5, 0, 0), "M": (.5, .5, 0), "R": (.5, .5, .5)}
    elif kind == "fcc":
        V = np.array(sorted({tuple(np.array(p) * np.array(s)) for p in set(itertools.permutations((0, .5, 1)))
                             for s in itertools.product((1, -1), repeat=3)}))
        pl = [(e * s, 1.0) for e in np.eye(3) for s in (1, -1)] + \
             [(np.array(s), 1.5) for s in itertools.product((1, -1), repeat=3)]
        pts = {"Γ": (0, 0, 0), "X": (1, 0, 0), "L": (.5, .5, .5), "K": (.75, .75, 0), "W": (1, .5, 0), "U": (1, .25, .25)}
    elif kind == "bcc":
        V = np.array([p for p in itertools.product((-1, 0, 1), repeat=3) if sorted(map(abs, p)) == [0, 0, 1]] +
                     list(itertools.product((-.5, .5), repeat=3)))
        pl = []
        for i, j in itertools.combinations(range(3), 2):
            for s1, s2 in itertools.product((1, -1), repeat=2):
                n = np.zeros(3); n[i], n[j] = s1, s2
                pl.append((n, 1.0))
        pts = {"Γ": (0, 0, 0), "H": (1, 0, 0), "N": (.5, .5, 0), "P": (.5, .5, .5)}
    elif kind in ("hcp", "hex"):
        h = 0.306
        t = np.radians(np.arange(6) * 60)
        R = 2 / 3
        ring = np.c_[R * np.cos(t), R * np.sin(t)]
        V = np.vstack([np.c_[ring, np.full(6, -h)], np.c_[ring, np.full(6, h)]])
        fc = [list(range(6)), list(range(6, 12))] + [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)]
        pts = {"Γ": (0, 0, 0), "A": (0, 0, h), "K": (R, 0, 0), "M": (.5, 1 / (2 * np.sqrt(3)), 0), "H": (R, 0, h),
               "L": (.5, 1 / (2 * np.sqrt(3)), h)}
        return V, fc, pts
    else:
        raise ValueError("kind 3D: sc, fcc, bcc, hcp")
    return V, _faces_from_planes(V, pl), pts


@figure
def brillouin_zone(kind="fcc", points=True, path=True, elev=20, azim=-60, title=None, ax=None, figsize=(4.8, 4.8),
                   save=None, style=None):
    """
    First Brillouin zone with high-symmetry points.
    2D: "square", "hexagonal2d"; 3D: "sc", "fcc", "bcc", "hcp". ``path=True`` draws the Γ→…→Γ path.
    """
    pal = get_palette(style)
    if kind in ("square", "hexagonal2d", "hex2d"):
        fig, ax, created = new_canvas(ax, figsize, pal, title)
        if kind == "square":
            Vv = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float) * 1.0
            pts = {"Γ": (0, 0), "X": (1, 0), "M": (1, 1)}
            order = ["Γ", "X", "M", "Γ"]
            wedge = np.array([[0, 0], [1, 0], [1, 1]])
            ext = 1.9
        else:
            t = np.radians(np.arange(6) * 60 + 0)
            Vv = np.c_[np.cos(t), np.sin(t)] * 1.0
            pts = {"Γ": (0, 0), "K": (1, 0), "M": (np.cos(np.radians(30)) * 0.8660254 * 1.0, 0.5 * 0.8660254 * 1.0)}
            pts["M"] = (0.75, 0.4330127)
            pts["M"] = (np.cos(np.radians(30)) * 0.8660254, np.sin(np.radians(30)) * 0.8660254)
            pts["K"] = (1, 0)
            order = ["Γ", "M", "K", "Γ"]
            wedge = np.array([[0, 0], [pts["M"][0], pts["M"][1]], [1, 0]])
            ext = 1.75
        ax.add_patch(Polygon(Vv, closed=True, fc=pal.soft(pal.primary, 0.13), ec=pal.ink, lw=2.4, joinstyle="round", zorder=2))
        ax.add_patch(Polygon(wedge, closed=True, fc=pal.soft(pal.secondary, 0.3), ec="none", zorder=3,
                             hatch="///" if pal.outline else None))
        arrow(ax, (-ext, 0), (ext, 0), pal.tone(0.55), lw=1.2, ms=10, z=1)
        arrow(ax, (0, -ext), (0, ext), pal.tone(0.55), lw=1.2, ms=10, z=1)
        ax.text(ext, -0.1, r"$k_x$", fontsize=12, ha="right", va="top", color=pal.muted)
        ax.text(0.08, ext, r"$k_y$", fontsize=12, ha="left", va="top", color=pal.muted)
        if path:
            P = np.array([pts[k] for k in order])
            ax.plot(P[:, 0], P[:, 1], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, ls=(0, (5, 2)), zorder=5)
        if points:
            for nm, (x, y) in pts.items():
                ax.scatter([x], [y], s=34, color=pal.ink, zorder=7)
                ax.text(x + 0.08 * (1 if nm != "Γ" else -1) , y + 0.1, nm if nm != "Γ" else r"$\Gamma$", fontsize=13, color=pal.ink, zorder=8,
                        ha="left" if nm != "Γ" else "right", va="bottom")
        ax.set_xlim(-ext, ext); ax.set_ylim(-ext, ext)
        finish(fig, created, save)
        return fig, ax
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    V, F, pts = _bz3d(kind)
    _draw_poly(ax, V, F, pal, pal.primary, elev, azim, fill=True, lw=2.0)
    if path:
        seq = {"fcc": ["Γ", "X", "W", "K", "Γ", "L"], "bcc": ["Γ", "H", "N", "Γ", "P"], "sc": ["Γ", "X", "M", "Γ", "R"],
               "hcp": ["Γ", "M", "K", "Γ", "A"]}.get(kind if kind != "hex" else "hcp", [])
        P = np.array([pts[k] for k in seq])
        ax.plot(P[:, 0], P[:, 1], P[:, 2], color=pal.secondary if not pal.outline else pal.ink, lw=2.0, ls=(0, (5, 2)), zorder=9)
    if points:
        for nm, p in pts.items():
            p = np.array(p, float)
            ax.scatter(*p, s=26, color=pal.ink, depthshade=False, zorder=10)
            _txt(ax, p + 0.08 * (right + 0.5 * up), nm if nm != "Γ" else r"$\Gamma$", pal, fs=12)
    r = np.ptp(V, axis=0).max() / 2 * 1.1
    ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(-r, r)
    ax.set_box_aspect((1, 1, 1), zoom=1.2)
    ax.set_proj_type("ortho")
    ax.computed_zorder = False
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
def _kpath(points, n=120):
    ks, xs, ticks, x0 = [], [], [0.0], 0.0
    for p, q in zip(points[:-1], points[1:]):
        p, q = np.array(p, float), np.array(q, float)
        L = np.hypot(*(q - p))
        t = np.linspace(0, 1, n, endpoint=False)
        ks += list(p[None] + t[:, None] * (q - p)[None])
        xs += list(x0 + t * L)
        x0 += L
        ticks.append(x0)
    ks.append(points[-1]); xs.append(x0)
    return np.array(ks), np.array(xs), ticks


@figure
def band_structure(model="tight_binding", gap=0.0, n_bands=4, P=3.0, t=1.0, bands=None, k_range=(-1, 1),
                   ticks=None, title=None, ax=None, figsize=(5.4, 4.0), save=None, style=None):
    """
    Band structure of simple models:

    "free_electron"  free electron in the reduced zone (``gap`` > 0 -> nearly-free electron)
    "tight_binding"  1D tight-binding band, E = −2t cos(ka)
    "kronig_penney"  periodic delta-function potential (strength ``P``)
    "graphene"       graphene π bands along Γ–M–K–Γ (Dirac cone at K)

    **Custom bands**: ``bands=[f1, f2, ...]`` (functions E(k) or arrays) with ``k_range=(k0, k1)`` and
    ``ticks={0: "Γ", 1: "X"}`` to label the k axis::

        band_structure(bands=[lambda k: -np.cos(np.pi * k), lambda k: 2 + 0.5 * np.cos(np.pi * k)],
                       k_range=(-1, 1), ticks={-1: "−X", 0: "Γ", 1: "X"})
    """
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, ylabel="E", yticks=False, xticks=False)
    cols = pal.series(max(n_bands, 2))
    if bands is not None:
        k = np.linspace(k_range[0], k_range[1], 500)
        for i_, f in enumerate(bands):
            y = f(k) if callable(f) else np.asarray(f)
            ax.plot(k, y, color=cols[i_ % len(cols)] if not pal.outline else pal.ink, lw=2.3, zorder=3)
        if ticks:
            ax.set_xticks(list(ticks)); ax.set_xticklabels(list(ticks.values()))
            for tk in ticks:
                ax.axvline(tk, color=pal.tone(0.3), lw=0.8, zorder=0)
        ax.set_xlim(*k_range)
        ax.set_xlabel("k", fontsize=11, color=pal.ink)
    elif model in ("free_electron", "nearly_free"):
        k = np.linspace(-1, 1, 400)
        Gs = np.arange(-4, 5) * 2
        bands = []
        for kk in k:
            H = np.diag((kk + Gs) ** 2).astype(float)
            for i in range(len(Gs) - 1):
                H[i, i + 1] = H[i + 1, i] = gap / 2
            bands.append(np.linalg.eigvalsh(H)[:n_bands])
        B = np.array(bands)
        for b in range(n_bands):
            ax.plot(k, B[:, b], color=cols[b % len(cols)] if False else pal.primary, lw=2.2, zorder=3)
        ax.set_xticks([-1, 0, 1]); ax.set_xticklabels([r"$-\pi/a$", "0", r"$\pi/a$"])
        ax.set_xlabel("k", fontsize=11, color=pal.ink)
        ax.set_xlim(-1, 1)
        ax.set_ylim(-0.1, B[:, n_bands - 1].max() * 1.02)
    elif model == "tight_binding":
        k = np.linspace(-np.pi, np.pi, 400)
        E = -2 * t * np.cos(k)
        ax.plot(k, E, color=pal.primary, lw=2.5, zorder=3)
        ax.axhline(-2 * t, color=pal.tone(0.5), lw=1, ls=":"); ax.axhline(2 * t, color=pal.tone(0.5), lw=1, ls=":")
        arrow(ax, (np.pi * 1.04, -2 * t), (np.pi * 1.04, 2 * t), pal.secondary if not pal.outline else pal.ink, lw=1.5, ms=10, style="<|-|>", z=5)
        ax.text(np.pi * 1.1, 0, "4t", fontsize=12, va="center", color=pal.deep(pal.secondary, .3))
        ax.set_xticks([-np.pi, 0, np.pi]); ax.set_xticklabels([r"$-\pi/a$", "0", r"$\pi/a$"])
        ax.set_xlim(-np.pi, np.pi * 1.35)
        ax.set_xlabel("k", fontsize=11, color=pal.ink)
    elif model == "kronig_penney":
        al = np.linspace(1e-3, 4.2 * np.pi, 20000)
        F = np.cos(al) + P * np.sin(al) / al
        ok = np.abs(F) <= 1
        E = al ** 2
        kk = np.arccos(np.clip(F, -1, 1))
        for sgn in (-1, 1):
            m = np.where(ok, sgn * kk, np.nan)
            ax.plot(m, np.where(ok, E, np.nan), color=pal.primary, lw=2.2, zorder=3)
        ax.set_xticks([-np.pi, 0, np.pi]); ax.set_xticklabels([r"$-\pi/a$", "0", r"$\pi/a$"])
        ax.set_xlim(-np.pi, np.pi); ax.set_ylim(0, (4.1 * np.pi) ** 2)
        ax.set_xlabel("k", fontsize=11, color=pal.ink)
    elif model == "graphene":
        G = (0.0, 0.0); M = (2 * np.pi / 3, 0.0); K = (2 * np.pi / 3, 2 * np.pi / (3 * np.sqrt(3)))
        ks, xs, ticks = _kpath([G, M, K, G])
        f = np.abs(1 + 2 * np.exp(1j * 1.5 * ks[:, 0]) * np.cos(np.sqrt(3) / 2 * ks[:, 1]))
        ax.plot(xs, t * f, color=pal.primary, lw=2.4, zorder=3)
        ax.plot(xs, -t * f, color=pal.secondary if not pal.outline else pal.ink, lw=2.4, zorder=3)
        ax.axhline(0, color=pal.tone(0.5), lw=1, ls=":")
        ax.set_xticks(ticks); ax.set_xticklabels([r"$\Gamma$", "M", "K", r"$\Gamma$"])
        for tk in ticks:
            ax.axvline(tk, color=pal.tone(0.3), lw=0.8)
        ax.set_xlim(0, xs[-1])
    else:
        raise ValueError("model: free_electron, tight_binding, kronig_penney, graphene")
    finish(fig, created, save)
    return fig, ax


# ============================================================================
def _band_panel(ax, pal, kind, name=None):
    ax.set_xlim(0, 3.4); ax.set_ylim(-3.0, 3.0)
    ax.set_axis_off()
    hatch = "////" if pal.outline else None
    fillc = pal.soft(pal.secondary, 0.35)
    ev = -0.0
    def band(y0, y1, filled, partial=None):
        ax.add_patch(Rectangle((0.6, y0), 2.2, y1 - y0, fc=fillc if filled else pal.bg,
                               ec=pal.ink, lw=2.0, hatch=hatch if filled else None, zorder=2))
    if kind == "metal":
        band(-2.7, -0.9, True)
        ax.add_patch(Rectangle((0.6, -0.9), 2.2, 1.2, fc=fillc, ec=pal.ink, lw=2.0, hatch=hatch, zorder=2))
        band(0.3, 2.7, False)
        ax.plot([0.6, 2.8], [0.3, 0.3], color=pal.ink, lw=2.0, zorder=3)
        ax.add_patch(Rectangle((0.6, -0.9), 2.2, 3.6, fc="none", ec=pal.ink, lw=2.0, zorder=3))
        EF = -0.3 + 0.0
        # partially filled band: fill up to EF
        ax.add_patch(Rectangle((0.6, -2.7), 2.2, EF + 2.7, fc=fillc, ec="none", hatch=hatch, zorder=2))
        ax.add_patch(Rectangle((0.6, -2.7), 2.2, 5.4, fc="none", ec=pal.ink, lw=2.0, zorder=3))
        ax.plot([0.45, 2.95], [EF, EF], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, ls=(0, (5, 2)), zorder=4)
        ax.text(3.0, EF, r"$E_F$", fontsize=13, va="center", color=pal.ink)
        ax.text(1.7, 1.5, "conduction\nband", fontsize=10.5, ha="center", va="center", color=pal.muted, zorder=5)
        return
    gapw = {"semiconductor": 1.2, "insulator": 3.2, "intrinsic": 1.2, "n-type": 1.2, "p-type": 1.2}[kind]
    ec, ev = gapw / 2, -gapw / 2
    ax.add_patch(Rectangle((0.6, ev - 1.6), 2.2, 1.6, fc=fillc, ec=pal.ink, lw=2.0, hatch=hatch, zorder=2))
    ax.add_patch(Rectangle((0.6, ec), 2.2, 1.6, fc=pal.bg, ec=pal.ink, lw=2.0, zorder=2))
    ax.text(1.7, ec + 0.8, "CB", fontsize=12, ha="center", va="center", color=pal.muted)
    ax.text(1.7, ev - 0.8, "VB", fontsize=12, ha="center", va="center", color=pal.muted)
    arrow(ax, (3.05, ev), (3.05, ec), pal.ink, lw=1.4, ms=10, style="<|-|>", z=5)
    ax.text(3.15, 0, r"$E_g$", fontsize=12.5, va="center", color=pal.ink)
    ax.text(0.5, ec, r"$E_c$", fontsize=11.5, ha="right", va="center", color=pal.muted)
    ax.text(0.5, ev, r"$E_v$", fontsize=11.5, ha="right", va="center", color=pal.muted)
    EF = {"semiconductor": 0.0, "intrinsic": 0.0, "insulator": 0.0, "n-type": ec - 0.2, "p-type": ev + 0.2}[kind]
    ax.plot([0.45, 2.95], [EF, EF], color=pal.secondary if not pal.outline else pal.ink, lw=1.8, ls=(0, (5, 2)), zorder=4)
    if abs(EF) < 0.01:
        ax.text(0.5, EF - 0.18, r"$E_F$", fontsize=12, va="top", color=pal.ink, ha="right")
    else:
        ax.text(3.0, EF, r"$E_F$", fontsize=12, va="center", color=pal.ink, ha="left")
    if kind == "n-type":
        ax.plot([1.2, 2.2], [ec - 0.2 - 0.0, ec - 0.2], color=pal.ink, lw=1.2) if False else None
        for x in (1.1, 1.5, 1.9, 2.3):
            ax.plot([x - 0.12, x + 0.12], [ec - 0.12, ec - 0.12], color=pal.ink, lw=1.6, zorder=5)
            ax.scatter([x], [ec - 0.12 + 0.12], s=14, color=pal.ink, zorder=6)
    if kind == "p-type":
        for x in (1.1, 1.5, 1.9, 2.3):
            ax.plot([x - 0.12, x + 0.12], [ev + 0.12, ev + 0.12], color=pal.ink, lw=1.6, zorder=5)
            ax.add_patch(Circle((x, ev + 0.12 - 0.12), 0.06, fc=pal.bg, ec=pal.ink, lw=1.3, zorder=6))
    if kind in ("semiconductor", "n-type", "intrinsic"):
        for x in (1.0, 1.6, 2.2):
            ax.scatter([x], [ec + 0.18], s=14, color=pal.ink, zorder=6)


@figure
def band_diagram(kind=("metal", "semiconductor", "insulator"), title=None, ax=None, figsize=None, save=None, style=None):
    """
    Schematic band diagrams (VB, CB, E_g, E_F). ``kind`` = "metal", "semiconductor",
    "insulator", "n-type", "p-type" or a list of them (several panels side by side).
    """
    pal = get_palette(style)
    kinds = [kind] if isinstance(kind, str) else list(kind)
    apply_rc()
    if ax is None:
        fig, axs = plt.subplots(1, len(kinds), figsize=figsize or (2.6 * len(kinds), 3.6), dpi=200)
        axs = np.atleast_1d(axs)
        created = True
        fig.patch.set_facecolor(pal.bg)
    else:
        fig, created = ax.get_figure(), False
        axs = [ax]
        kinds = kinds[:1]
    names = {"metal": "metal", "semiconductor": "semiconductor", "insulator": "insulator", "n-type": "n-type", "p-type": "p-type",
             "intrinsic": "intrinsic"}
    for a, k in zip(axs, kinds):
        a.set_facecolor(pal.bg)
        _band_panel(a, pal, k)
        if not pal.outline:
            a.text(1.7, -3.0, names[k], fontsize=12, ha="center", va="top", color=pal.ink, fontweight="bold", clip_on=False)
    finish(fig, created, save, tight=False)
    if created:
        fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.08, wspace=0.05)
    return fig, (axs[0] if len(axs) == 1 else axs)


@figure
def pn_junction(bias=0.0, Eg=1.2, title=None, ax=None, figsize=(6.4, 3.8), save=None, style=None):
    """
    Bands of an abrupt p–n junction: equilibrium (``bias=0``), forward (``bias>0``) or reverse (``bias<0``).
    Shows the depletion region, eV_bi and the Fermi levels (quasi-Fermi levels under bias).
    """
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    d0 = 0.8
    Vbi = Eg - 0.5
    Veff = max(Vbi - bias, 0.05)
    d = d0 * np.sqrt(Veff / Vbi)
    x = np.linspace(-3.2, 3.2, 800)
    Ec_p = Eg - 0.25
    Ec = np.where(x <= -d, Ec_p,
         np.where(x <= 0, Ec_p - Veff / 2 * ((x + d) / d) ** 2,
         np.where(x <= d, Ec_p - Veff + Veff / 2 * ((d - x) / d) ** 2, Ec_p - Veff)))
    Ev = Ec - Eg
    ax.plot(x, Ec, color=pal.ink, lw=2.6, zorder=4)
    ax.plot(x, Ev, color=pal.ink, lw=2.6, zorder=4)
    EFp = 0.0
    EFn = bias
    ax.plot(x[x <= -d], np.full((x <= -d).sum(), EFp), color=pal.secondary if not pal.outline else pal.ink, lw=1.8, ls=(0, (5, 2)), zorder=3)
    ax.plot(x[x >= d], np.full((x >= d).sum(), EFn), color=pal.secondary if not pal.outline else pal.ink, lw=1.8, ls=(0, (5, 2)), zorder=3)
    ax.plot([-d, d], [EFp, EFn], color=pal.secondary if not pal.outline else pal.ink, lw=1.2, ls=":", zorder=3)
    ax.axvspan(-d, d, color=pal.soft(pal.primary, 0.12), zorder=0) if not pal.outline else None
    for xx in (-d, d):
        ax.axvline(xx, color=pal.tone(0.5), lw=1, ls=(0, (3, 3)), zorder=1)
    ax.axvline(0, color=pal.tone(0.35), lw=0.8, zorder=1)
    ax.text(-1.9, Ec_p + 0.25, "p", fontsize=16, fontweight="bold", ha="center", color=pal.ink)
    ax.text(1.9, Ec_p - Veff + 0.25, "n", fontsize=16, fontweight="bold", ha="center", color=pal.ink)
    ax.text(0, Ec_p + 0.62, "depletion region", fontsize=10, ha="center", color=pal.muted)
    ax.text(-3.25, Ec_p, r"$E_c$", fontsize=11, ha="right", va="center", color=pal.muted)
    ax.text(-3.25, Ec_p - Eg, r"$E_v$", fontsize=11, ha="right", va="center", color=pal.muted)
    ax.text(3.25, EFn, r"$E_{Fn}$" if bias else r"$E_F$", fontsize=11, va="center", color=pal.deep(pal.secondary, .3))
    if bias:
        ax.text(-3.25, EFp, r"$E_{Fp}$", fontsize=11, ha="right", va="center", color=pal.deep(pal.secondary, .3))
    arrow(ax, (2.7, Ec_p), (2.7, Ec_p - Veff), pal.ink, lw=1.4, ms=10, style="<|-|>", z=5)
    ax.plot([-1.5, 2.7], [Ec_p, Ec_p], color=pal.tone(0.4), lw=0.9, ls=":", zorder=1)
    ax.text(2.8, Ec_p - Veff / 2, r"$e(V_{bi}-V)$" if bias else r"$eV_{bi}$", fontsize=11, va="center", color=pal.ink)
    ax.scatter([-2.4, -2.0, -1.6], [Ev[0] + 0.12] * 3, s=0) if False else None
    for xh in (-2.6, -2.2, -1.8):
        ax.add_patch(Circle((xh, Ev[0] + 0.12 + 0.0), 0.07, fc=pal.bg, ec=pal.ink, lw=1.3, zorder=6))
    for xe in (1.8, 2.2, 2.6):
        ax.scatter([xe], [Ec[-1] - 0.12 + 0.0], s=16, color=pal.ink, zorder=6)
    ax.set_xlim(-3.9, 4.6)
    ax.set_ylim(Ec_p - Eg - Veff - 0.2, Ec_p + 1.0)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def dos(dim=(3, 2, 1, 0), fermi=None, title=None, ax=None, figsize=None, save=None, style=None):
    """
    Density of states g(E) of free-electron gases in 3D (√E), 2D (step), 1D (1/√E)
    and 0D (deltas). ``dim`` can be an integer or several (panels). ``fermi`` fills up to E_F.
    """
    pal = get_palette(style)
    dims = [dim] if isinstance(dim, int) else list(dim)
    apply_rc()
    if ax is None:
        fig, axs = plt.subplots(1, len(dims), figsize=figsize or (2.5 * len(dims) + 0.4, 3.2), dpi=200)
        axs = np.atleast_1d(axs)
        created = True
        fig.patch.set_facecolor(pal.bg)
    else:
        fig, created = ax.get_figure(), False
        axs = [ax]
        dims = dims[:1]
    E = np.linspace(1e-4, 1.0, 600)
    lab = {3: "3D", 2: "2D", 1: "1D", 0: "0D"}
    for a, dd in zip(axs, dims):
        a.set_facecolor(pal.bg)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            a.spines[sp].set_color(pal.ink if pal.outline else pal.tone(0.45))
        a.set_xticks([]); a.set_yticks([])
        if dd == 3:
            g = np.sqrt(E)
        elif dd == 2:
            g = np.ones_like(E) * 0.5
        elif dd == 1:
            g = 0.15 / np.sqrt(E)
        else:
            g = None
        if g is not None:
            g = np.minimum(g, 1.6)
            a.plot(g, E, color=pal.primary, lw=2.5, zorder=3)
            if fermi:
                m = E <= fermi
                a.fill_betweenx(E[m], 0, g[m], color=pal.soft(pal.secondary, 0.35), zorder=1,
                                hatch="///" if pal.outline else None, edgecolor=pal.ink if pal.outline else "none")
            if dd == 2:
                for e0 in (0.0, 0.45, 0.8):
                    pass
            a.set_xlim(0, 1.7)
        else:
            for k, e0 in enumerate((0.15, 0.45, 0.75)):
                a.plot([0, 1.2], [e0, e0], color=pal.primary, lw=3, zorder=3)
            a.set_xlim(0, 1.7)
        if dd == 2:
            E2 = np.linspace(0, 1, 600)
            gg = 0.5 * (1 + (E2 > 0.45) + (E2 > 0.8))
            a.lines[-1].set_visible(False) if a.lines else None
            a.plot(gg * 0.5, E2, color=pal.primary, lw=2.5, drawstyle="steps-pre", zorder=3)
            a.set_xlim(0, 1.7)
        if fermi:
            a.axhline(fermi, color=pal.secondary if not pal.outline else pal.ink, lw=1.4, ls=(0, (5, 2)), zorder=4)
            a.text(1.7, fermi, r"$E_F$", fontsize=10.5, va="bottom", ha="right", color=pal.ink)
        a.set_ylim(0, 1.02)
        a.set_xlabel("g(E)", fontsize=10.5, color=pal.ink)
        if a is axs[0]:
            a.set_ylabel("E", fontsize=11, color=pal.ink)
        if not pal.outline:
            a.set_title(lab[dd], fontsize=12, fontweight="bold", color=pal.ink)
    finish(fig, created, save, tight=False)
    if created:
        fig.subplots_adjust(left=0.07, right=0.98, top=0.9, bottom=0.17, wspace=0.18)
    return fig, (axs[0] if len(axs) == 1 else axs)


@figure
def phonons(model="diatomic", mass_ratio=2.0, annotate=True, title=None, ax=None, figsize=(5.4, 4.0), save=None, style=None):
    """Phonon dispersion of a linear chain: "monoatomic" or "diatomic" (acoustic and optical branches)."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, ylabel=r"$\omega$", xticks=False, yticks=False)
    k = np.linspace(-1, 1, 600)          # in units of π/a
    if model == "monoatomic":
        w = 2 * np.abs(np.sin(np.pi * k / 2))
        ax.plot(k, w, color=pal.primary, lw=2.6, zorder=3)
        if annotate:
            ax.text(0.03, 2.1, r"$\omega_{max}=2\sqrt{C/m}$", fontsize=10.5, color=pal.muted)
        ax.set_ylim(0, 2.5)
    else:
        m1, m2 = 1.0, mass_ratio
        s = (1 / m1 + 1 / m2)
        q = np.sin(np.pi * k / 2) ** 2
        root = np.sqrt(s ** 2 - 4 * q / (m1 * m2))
        wa = np.sqrt(np.maximum(s - root, 0))
        wo = np.sqrt(s + root)
        ax.plot(k, wa, color=pal.primary, lw=2.6, zorder=3)
        ax.plot(k, wo, color=pal.secondary if not pal.outline else pal.ink, lw=2.6, zorder=3)
        if annotate:
            ax.text(0, wo.max() * 1.03, "optical", ha="center", fontsize=11, color=pal.deep(pal.secondary, .3))
            ax.text(0.5, wa.max() * 0.4, "acoustic", ha="left", fontsize=11, color=pal.deep(pal.primary, .3))
            ax.axhspan(wa.max(), wo.min(), color=pal.soft(pal.tone(0.6), 0.2) if not pal.outline else pal.bg, zorder=0)
            ax.text(0.0, (wa.max() + wo.min()) / 2, "gap", ha="center", va="center", fontsize=10.5, color=pal.muted)
        ax.set_ylim(0, wo.max() * 1.15)
    ax.set_xticks([-1, 0, 1]); ax.set_xticklabels([r"$-\pi/a$", "0", r"$\pi/a$"])
    ax.set_xlim(-1, 1)
    ax.set_xlabel("k", fontsize=11, color=pal.ink)
    finish(fig, created, save)
    return fig, ax


@figure
def bragg(theta=30.0, planes=4, title=None, ax=None, figsize=(6, 4.2), save=None, style=None):
    """Bragg diffraction: lattice planes, incident/reflected rays, spacing d and angle θ (2d sinθ = nλ)."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    th = np.radians(theta)
    d = 0.9
    W = 6.0
    for p in range(planes):
        y = -p * d
        ax.plot([0, W], [y, y], color=pal.tone(0.55), lw=1.2, zorder=1)
        for x in np.arange(0.4, W, 0.8):
            ax.add_patch(Circle((x, y), 0.11, fc=pal.strong(pal.primary) if not pal.outline else pal.bg,
                                ec=pal.ink if pal.outline else pal.deep(pal.primary, .4), lw=1.3, zorder=3))
    dirin = np.array([np.cos(th), -np.sin(th)])
    dirout = np.array([np.cos(th), np.sin(th)])
    H = 1.2
    X1 = 1.9
    X2 = X1 + d / np.tan(th) * 1.0 + 0.0
    for X, k, col in ((X1, 0, pal.primary), (X1 + d / np.tan(th), 1, pal.secondary)):
        hit = np.array([X, -k * d])
        s0 = hit - dirin * ((H + k * d) / np.sin(th))
        e0 = hit + dirout * (H + k * d) / np.sin(th)
        c = col if not pal.outline else pal.ink
        ax.plot([s0[0], hit[0]], [s0[1], hit[1]], color=c, lw=2.2, zorder=4)
        ax.plot([hit[0], e0[0]], [hit[1], e0[1]], color=c, lw=2.2, zorder=4)
        arrow(ax, hit - dirin * 0.9, hit - dirin * 0.8 + dirin * 0.01, c, lw=2.2, ms=12, z=5)
        arrow(ax, hit + dirout * 0.8, hit + dirout * 0.9, c, lw=2.2, ms=12, z=5)
    P1 = np.array([X1, 0.0])
    arc_text(ax, P1, 0.7, 180 - 0, 180 + theta, "", pal.ink) if False else None
    arc_text(ax, P1, 0.75, 0, theta, r"$\theta$", pal.deep(pal.secondary, .3), rt=1.45)
    arc_text(ax, P1, 0.75, 180 - theta, 180, r"$\theta$", pal.deep(pal.secondary, .3), rt=1.45)
    dimension_line(ax, (W + 0.1, 0), (W + 0.1, -d), "d", pal, offset=0.35, side=1)
    ax.text(0.15, -(planes - 1) * d - 0.55, r"$2d\sin\theta=n\lambda$", fontsize=13, color=pal.ink, ha="left")
    ax.set_xlim(-0.3, W + 1.1)
    ax.set_ylim(-(planes - 1) * d - 0.9, H + 0.4)
    finish(fig, created, save, tight=False)
    return fig, ax
