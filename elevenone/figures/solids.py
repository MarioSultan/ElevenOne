"""
3D solids in technical-drawing style (orthographic projection, dashed hidden
edges): ``cube``, ``box``, ``prism``, ``pyramid``, ``cylinder``, ``cone``,
``sphere``, ``platonic`` (tetrahedron, cube, octahedron, dodecahedron, icosahedron) and
``polyhedron`` (explicit vertices and faces).

``labels``: ``False`` | ``True`` (default symbols) | dict ``{"r": "2 cm"}``
(only the given keys are drawn). Values may be ``Quantity``.
``elev`` / ``azim``: view angles in degrees.
"""
from __future__ import annotations

import itertools

import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from ._core import figure, get_palette, new_canvas, finish, read_values, fmt, text_of, mix

__all__ = ["cube", "box", "prism", "pyramid", "cylinder", "cone", "sphere", "platonic", "polyhedron"]

HIDDEN = (0, (3.5, 3))


# ----------------------------------------------------------------------------
# View utilities
# ----------------------------------------------------------------------------
def _view(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.array([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)])
    return cam, right, up


def _setup3d(ax, fig, pal, pts, elev, azim, zoom=1.15):
    pts = np.asarray(pts, float).reshape(-1, 3)
    c = (pts.max(0) + pts.min(0)) / 2
    r = (pts.max(0) - pts.min(0)).max() / 2 * 1.06
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1), zoom=zoom)
    ax.set_proj_type("ortho")
    ax.computed_zorder = False
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_facecolor(pal.bg)
    return r


def _canvas3d(ax, figsize, pal, title):
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False, off=True, projection="3d")
    if not hasattr(ax, "set_zlim"):
        raise ValueError("3D figures need an 'ax' created with projection='3d'.")
    return fig, ax, created


def _labels(labels, defaults, digits=4):
    if not labels:
        return {}
    if labels is True:
        return dict(defaults)
    return {k: text_of(v, digits) for k, v in labels.items()}


def _txt(ax, p, s, pal, color=None, fs=12):
    ax.text(*p, s, fontsize=fs, color=color or pal.ink, ha="center", va="center", zorder=20)


def _seg(ax, p, q, color, lw=1.6, ls="-", z=5):
    ax.plot(*zip(p, q), color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="round")


def _clampview(elev):
    return float(np.clip(elev, 5, 85))


# ----------------------------------------------------------------------------
# Generic polyhedra
# ----------------------------------------------------------------------------
def _orient(V, faces):
    cen = V.mean(0)
    out = []
    for f in faces:
        P = V[f]
        n = sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
        if n @ (P.mean(0) - cen) < 0:
            f = list(f)[::-1]
        out.append(list(f))
    return out


def _normals(V, faces):
    ns = []
    for f in faces:
        P = V[f]
        n = sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
        ns.append(n / np.linalg.norm(n))
    return np.array(ns)


def _draw_poly(ax, V, faces, pal, color, elev, azim, fill=True, lw=2.0):
    """Draw a convex polyhedron. Returns the set of visible edges."""
    cam, right, up = _view(elev, azim)
    faces = _orient(V, faces)
    N = _normals(V, faces)
    front = N @ cam > 1e-9
    light = cam + 0.55 * up - 0.7 * right
    light /= np.linalg.norm(light)
    fcols = [pal.soft(color, 0.10 + 0.34 * max(0.0, n @ light)) for n in N]
    polys = [V[f] for f, fr in zip(faces, front) if fr]
    cols = [c for c, fr in zip(fcols, front) if fr]
    if fill:
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors="none", zorder=1))
    edges = {}
    for fi, f in enumerate(faces):
        for i in range(len(f)):
            e = tuple(sorted((f[i], f[(i + 1) % len(f)])))
            edges.setdefault(e, []).append(fi)
    vis = set()
    for e, fl in edges.items():
        visible = any(front[j] for j in fl)
        if visible:
            vis.add(e)
        _seg(ax, V[e[0]], V[e[1]], color if visible else pal.muted, lw=lw if visible else 1.1,
             ls="-" if visible else HIDDEN, z=6 if visible else 3)
    return vis, (cam, right, up)


def _poly_finish(ax, fig, pal, V, elev, azim):
    _setup3d(ax, fig, pal, V, elev, azim)


# ----------------------------------------------------------------------------
# Box / cube / prism / pyramid
# ----------------------------------------------------------------------------
_BOX_FACES = [[0, 2, 3, 1], [4, 6, 7, 5], [0, 4, 5, 1], [2, 6, 7, 3], [0, 4, 6, 2], [1, 5, 7, 3]]


@figure
def box(a=2.0, b=1.4, c=1.0, labels=False, digits=4, color=None, elev=22, azim=-55,
        title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Rectangular prism with edges ``a`` (x), ``b`` (y) and ``c`` (z)."""
    (a_, b_, c_), unit = read_values(a, b, c)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    V = np.array([[x * a_, y * b_, z * c_] for x, y, z in itertools.product((0, 1), repeat=3)], float)
    V -= V.mean(0)
    vis, (cam, right, up) = _draw_poly(ax, V, _BOX_FACES, pal, color, elev, azim)
    labs = _labels(labels, {"a": "a", "b": "b", "c": "c"}) if labels is not True else \
        {"a": fmt(a_, unit, digits) if unit else "a", "b": fmt(b_, unit, digits) if unit else "b",
         "c": fmt(c_, unit, digits) if unit else "c"}
    size = max(a_, b_, c_)
    scr = lambda p: np.array([p @ right, p @ up])
    for key, axis in (("a", 0), ("b", 1), ("c", 2)):
        if key not in labs:
            continue
        cand = [e for e in vis if np.count_nonzero(V[e[0]] != V[e[1]]) == 1 and V[e[0]][axis] != V[e[1]][axis]]
        if axis < 2:
            e = min(cand, key=lambda e: scr((V[e[0]] + V[e[1]]) / 2)[1])
            pos = (V[e[0]] + V[e[1]]) / 2 - up * 0.09 * size
        else:
            e = max(cand, key=lambda e: scr((V[e[0]] + V[e[1]]) / 2)[0])
            pos = (V[e[0]] + V[e[1]]) / 2 + right * 0.09 * size
        _txt(ax, pos, labs[key], pal)
    _poly_finish(ax, fig, pal, V, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def cube(a=1.0, **kw):
    """Cube with edge ``a`` (same signature as ``box``)."""
    labels = kw.pop("labels", False)
    if isinstance(labels, dict):
        labels = {("a" if k == "a" else k): v for k, v in labels.items()}
    return box(a, a, a, labels=({"a": "a"} if labels is True else labels), **kw)


def _ring(n, R, z=0.0, phase=None):
    phase = -np.pi / 2 - np.pi / n if phase is None else phase
    t = phase + 2 * np.pi * np.arange(n) / n
    return np.c_[R * np.cos(t), R * np.sin(t), np.full(n, z)]


def _vertical_dim(ax, p0, p1, text, pal, right, size):
    _seg(ax, p0, p1, pal.muted, lw=1.3, ls=HIDDEN, z=4)
    _txt(ax, (p0 + p1) / 2 + right * 0.08 * size, text, pal)


@figure
def prism(n=6, side=1.0, height=2.0, labels=False, digits=4, color=None, elev=22, azim=-55,
          title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Regular right prism with an ``n``-sided base (side ``side``) and height ``height``."""
    (s, h), unit = read_values(side, height)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    R = s / (2 * np.sin(np.pi / n))
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    V = np.vstack([_ring(n, R, 0), _ring(n, R, h)])
    faces = [list(range(n)), list(range(n, 2 * n))] + \
            [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    vis, (cam, right, up) = _draw_poly(ax, V, faces, pal, color, elev, azim)
    labs = _labels(labels, {"a": "a", "h": "h"}) if labels is not True else \
        {"a": fmt(s, unit, digits) if unit else "a", "h": fmt(h, unit, digits) if unit else "h"}
    size = max(2 * R, h)
    if "h" in labs:
        _vertical_dim(ax, np.array([0, 0, 0.0]), np.array([0, 0, h]), labs["h"], pal, right, size)
    if "a" in labs:
        cand = [e for e in vis if e[0] < n and e[1] < n]
        if cand:
            e = min(cand, key=lambda e: ((V[e[0]] + V[e[1]]) / 2) @ up)
            _txt(ax, (V[e[0]] + V[e[1]]) / 2 - up * 0.09 * size, labs["a"], pal)
    _poly_finish(ax, fig, pal, V, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def pyramid(n=4, side=1.5, height=2.0, labels=False, digits=4, color=None, elev=22, azim=-55,
            title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Regular right pyramid with an ``n``-sided base (side ``side``) and height ``height``."""
    (s, h), unit = read_values(side, height)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    R = s / (2 * np.sin(np.pi / n))
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    V = np.vstack([_ring(n, R, 0), [[0, 0, h]]])
    faces = [list(range(n))] + [[i, (i + 1) % n, n] for i in range(n)]
    vis, (cam, right, up) = _draw_poly(ax, V, faces, pal, color, elev, azim)
    labs = _labels(labels, {"a": "a", "h": "h"}) if labels is not True else \
        {"a": fmt(s, unit, digits) if unit else "a", "h": fmt(h, unit, digits) if unit else "h"}
    size = max(2 * R, h)
    if "h" in labs:
        _vertical_dim(ax, np.array([0, 0, 0.0]), np.array([0, 0, h]), labs["h"], pal, right, size)
        ax.scatter(0, 0, 0, s=14, color=pal.muted, zorder=7, depthshade=False)
    if "a" in labs:
        cand = [e for e in vis if e[0] < n and e[1] < n]
        if cand:
            e = min(cand, key=lambda e: ((V[e[0]] + V[e[1]]) / 2) @ up)
            _txt(ax, (V[e[0]] + V[e[1]]) / 2 - up * 0.09 * size, labs["a"], pal)
    _poly_finish(ax, fig, pal, V, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


# ----------------------------------------------------------------------------
# Platonic solids
# ----------------------------------------------------------------------------
def _triangles_from_edges(V):
    d = np.linalg.norm(V[:, None] - V[None], axis=2)
    e = d[d > 1e-9].min()
    adj = np.abs(d - e) < 1e-6
    n = len(V)
    return [list(t) for t in itertools.combinations(range(n), 3)
            if adj[t[0], t[1]] and adj[t[1], t[2]] and adj[t[0], t[2]]]


def _platonic_data(name):
    phi = (1 + 5 ** 0.5) / 2
    if name == "tetrahedron":
        V = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
        return V, _triangles_from_edges(V)
    if name == "cube":
        V = np.array(list(itertools.product((-1, 1), repeat=3)), float)
        return V, [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    if name == "octahedron":
        V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
        return V, _triangles_from_edges(V)
    if name in ("icosahedron", "dodecahedron"):
        I = []
        for s1, s2 in itertools.product((-1, 1), repeat=2):
            I += [[0, s1, s2 * phi], [s1, s2 * phi, 0], [s2 * phi, 0, s1]]
        I = np.array(I, float)
        T = _triangles_from_edges(I)
        if name == "icosahedron":
            return I, T
        C = np.array([I[t].mean(0) for t in T])
        faces = []
        for v in range(len(I)):
            idx = [i for i, t in enumerate(T) if v in t]
            n = I[v] / np.linalg.norm(I[v])
            a1 = np.cross(n, [0.3, 0.5, 0.8]); a1 /= np.linalg.norm(a1)
            a2 = np.cross(n, a1)
            ang = [np.arctan2((C[i] - C[idx].mean(0)) @ a2, (C[i] - C[idx].mean(0)) @ a1) for i in idx]
            faces.append([idx[j] for j in np.argsort(ang)])
        return C, faces
    raise ValueError("Unknown solid. Use: tetrahedron, cube, octahedron, dodecahedron, icosahedron.")


_ALIASES = {}


@figure
def platonic(name="dodecahedron", color=None, elev=None, azim=None, title=None, ax=None,
             figsize=(5, 5), save=None, style=None):
    """Platonic solid: tetrahedron, cube, octahedron, dodecahedron or icosahedron."""
    name = _ALIASES.get(name.lower(), name.lower())
    V, F = _platonic_data(name)
    dflt = {"tetrahedron": (32, 25), "octahedron": (25, -35)}.get(name, (22, -55))
    elev = dflt[0] if elev is None else elev
    azim = dflt[1] if azim is None else azim
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    _draw_poly(ax, V, F, pal, color, elev, azim)
    _poly_finish(ax, fig, pal, V, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


# ----------------------------------------------------------------------------
# Curved surfaces
# ----------------------------------------------------------------------------
def _front_split(P, cam):
    """Split a closed curve into visible and hidden parts (according to cam)."""
    front = (P @ cam) > np.mean(P @ cam)
    vis = np.where(front[:, None], P, np.nan)
    hid = np.where(~front[:, None], P, np.nan)
    return vis, hid


def _curve(ax, P, color, pal, cam, front_axis=None, z=6, lw=2.0):
    """Curve with a dashed hidden part. ``front_axis``: vector pointing towards the viewer."""
    f = (P @ (front_axis if front_axis is not None else cam)) >= 0
    for mask, ls, col, w, zz in ((f, "-", color, lw, z), (~f, HIDDEN, pal.muted, 1.1, 3)):
        Q = np.where(mask[:, None], P, np.nan)
        ax.plot(Q[:, 0], Q[:, 1], Q[:, 2], color=col, ls=ls, lw=w, zorder=zz)


def _surface(ax, X, Y, Z, pal, color, alpha=0.16):
    ax.plot_surface(X, Y, Z, color=pal.soft(color, 0.9), alpha=alpha, linewidth=0,
                    antialiased=True, shade=False, zorder=1, rcount=60, ccount=90)


@figure
def cylinder(radius=1.0, height=2.0, labels=False, digits=4, color=None, elev=22, azim=-55,
             title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Right circular cylinder with radius ``radius`` and height ``height``."""
    (r, h), unit = read_values(radius, height)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    t = np.linspace(0, 2 * np.pi, 361)
    ring = np.c_[r * np.cos(t), r * np.sin(t), np.zeros_like(t)]
    top = ring + [0, 0, h]
    th, zz = np.meshgrid(np.linspace(0, 2 * np.pi, 120), np.linspace(0, h, 2))
    _surface(ax, r * np.cos(th), r * np.sin(th), zz, pal, color)
    # top cap (filled ellipse)
    ax.add_collection3d(Poly3DCollection([top[:-1]], facecolors=[pal.soft(color, 0.30)],
                                         edgecolors="none", zorder=2))
    _curve(ax, ring, color, pal, cam, front_axis=np.array([cam[0], cam[1], 0.0]))
    ax.plot(top[:, 0], top[:, 1], top[:, 2], color=color, lw=2.0, zorder=6)
    for sgn in (-1, 1):
        phi = np.radians(azim) + sgn * np.pi / 2
        _seg(ax, [r * np.cos(phi), r * np.sin(phi), 0], [r * np.cos(phi), r * np.sin(phi), h], color, 2.0, z=6)
    labs = _labels(labels, {"r": "r", "h": "h"}) if labels is not True else \
        {"r": fmt(r, unit, digits) if unit else "r", "h": fmt(h, unit, digits) if unit else "h"}
    size = max(2 * r, h)
    if "h" in labs:
        _vertical_dim(ax, np.zeros(3), np.array([0, 0, h]), labs["h"], pal, right, size)
    if "r" in labs:
        c = np.array([0, 0, h])
        _seg(ax, c, c + right * r, pal.muted, 1.5, z=7)
        ax.scatter(*c, s=14, color=pal.ink, zorder=8, depthshade=False)
        _txt(ax, c + right * r / 2 + up * 0.08 * size, labs["r"], pal)
    pts = np.vstack([ring, top])
    _setup3d(ax, fig, pal, pts, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def cone(radius=1.0, height=2.0, labels=False, digits=4, color=None, elev=22, azim=-55,
         title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Right circular cone with radius ``radius`` and height ``height``."""
    (r, h), unit = read_values(radius, height)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    t = np.linspace(0, 2 * np.pi, 361)
    ring = np.c_[r * np.cos(t), r * np.sin(t), np.zeros_like(t)]
    th, u = np.meshgrid(np.linspace(0, 2 * np.pi, 120), np.linspace(0, 1, 2))
    _surface(ax, r * (1 - u) * np.cos(th), r * (1 - u) * np.sin(th), h * u, pal, color)
    _curve(ax, ring, color, pal, cam, front_axis=np.array([cam[0], cam[1], 0.0]))
    apex = np.array([0, 0, h])
    val = -(r / h) * np.tan(np.radians(elev))
    if abs(val) < 1:
        d = np.arccos(val)
        for sgn in (-1, 1):
            phi = np.radians(azim) + sgn * d
            _seg(ax, [r * np.cos(phi), r * np.sin(phi), 0], apex, color, 2.0, z=6)
    labs = _labels(labels, {"r": "r", "h": "h"}) if labels is not True else \
        {"r": fmt(r, unit, digits) if unit else "r", "h": fmt(h, unit, digits) if unit else "h"}
    size = max(2 * r, h)
    if "h" in labs:
        _vertical_dim(ax, np.zeros(3), apex, labs["h"], pal, right, size)
    if "r" in labs:
        _seg(ax, np.zeros(3), right * r, pal.muted, 1.5, z=7)
        ax.scatter(0, 0, 0, s=14, color=pal.ink, zorder=8, depthshade=False)
        _txt(ax, right * r / 2 - up * 0.08 * size, labs["r"], pal)
    _setup3d(ax, fig, pal, np.vstack([ring, apex[None]]), elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def sphere(radius=1.0, labels=False, digits=4, color=None, elev=22, azim=-55, title=None,
           ax=None, figsize=(5, 5), save=None, style=None):
    """Sphere with equator, poles and a dimensioned radius."""
    (r,), unit = read_values(radius)
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 120), np.linspace(0, np.pi, 60))
    _surface(ax, r * np.cos(u) * np.sin(v), r * np.sin(u) * np.sin(v), r * np.cos(v), pal, color, 0.20)
    t = np.linspace(0, 2 * np.pi, 361)
    sil = r * (np.outer(np.cos(t), right) + np.outer(np.sin(t), up))
    ax.plot(sil[:, 0], sil[:, 1], sil[:, 2], color=color, lw=2.0, zorder=6)
    eq = np.c_[r * np.cos(t), r * np.sin(t), np.zeros_like(t)]
    _curve(ax, eq, color, pal, cam, front_axis=np.array([cam[0], cam[1], 0.0]), lw=1.5)
    _seg(ax, [0, 0, -r], [0, 0, r], pal.muted, 1.0, HIDDEN, z=3)
    labs = _labels(labels, {"r": "r"}) if labels is not True else {"r": fmt(r, unit, digits) if unit else "r"}
    if "r" in labs:
        _seg(ax, np.zeros(3), right * r, pal.muted, 1.6, z=8)
        ax.scatter(0, 0, 0, s=14, color=pal.ink, zorder=9, depthshade=False)
        _txt(ax, right * r / 2 + up * 0.1 * r, labs["r"], pal)
    _setup3d(ax, fig, pal, np.array([[-r] * 3, [r] * 3]), elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax


@figure
def polyhedron(vertices, faces, vertex_labels=False, edge_labels=None, color=None, elev=22, azim=-55, fill=True,
               title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """
    Explicitly defined CONVEX polyhedron.

    vertices      : list of ``(x, y, z)``
    faces         : list of lists of vertex indices (each face, in cyclic order)
    vertex_labels : True (A, B, C...) or a list of texts
    edge_labels   : dict ``{(i, j): "a"}`` with text at the midpoint of each edge
    fill          : False -> wireframe only (dashed hidden edges)

    >>> polyhedron([(0,0,0),(2,0,0),(1,2,0),(1,0.7,1.8)], [[0,2,1],[0,1,3],[1,2,3],[2,0,3]], vertex_labels=True)
    """
    pal = get_palette(style)
    color = color or pal.primary
    elev = _clampview(elev)
    cam, right, up = _view(elev, azim)
    V = np.array(vertices, float)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    _draw_poly(ax, V, [list(f) for f in faces], pal, color, elev, azim, fill=fill)
    size = np.ptp(V, axis=0).max()
    if vertex_labels:
        names = [chr(65 + i) for i in range(len(V))] if vertex_labels is True else list(vertex_labels)
        c = V.mean(0)
        for p_, nm in zip(V, names):
            d = p_ - c
            d = d / (np.linalg.norm(d) or 1)
            _txt(ax, p_ + d * 0.09 * size, nm, pal, fs=13)
    for (i, j), t in (edge_labels or {}).items():
        mid = (V[i] + V[j]) / 2
        _txt(ax, mid - up * 0.07 * size, t, pal)
    _poly_finish(ax, fig, pal, V, elev, azim)
    finish(fig, created, save, tight=False)
    return fig, ax
