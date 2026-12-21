"""
``Sketch``: explicit builder of 2D scenes (geometry, physics, custom diagrams).

Define named points and elements that refer to them (or to raw coordinates)::

    sk = Sketch()
    sk.point("A", 0, 0).point("B", 4, 0).point("C", 1.5, 3)
    sk.polygon(["A", "B", "C"], fill="primary")
    sk.angle("A", "B", "C", label=r"$\\alpha$")          # angle at A (from AB to AC)
    sk.dim("A", "B", "c = 4 cm", offset=-0.5)
    sk.arrow((1.5, 3), (1.5, 1), label=r"$\\vec F$", color="secondary")
    sk.spring((5, 0), (5, 2)); sk.wave((6, 1), (9, 1)); sk.ground(-1, 10, 0)
    fg.sketch(sk)                      # new figure
    fg.cylinder(1, 2, extra=sk)        # or on top of another figure

Colours: "ink", "primary", "secondary", "muted", "accent", "none" or any matplotlib colour.
In outline mode (``outline=True``) everything is drawn in black with no fills.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Circle, Ellipse, Rectangle, FancyBboxPatch, Arc

from ._core import (figure, get_palette, new_canvas, finish, arrow, dimension_line, angle_marker, mix)
from ._draw import spring, wavy, coil, ground, wall

__all__ = ["Sketch", "sketch"]

_LS = {"solid": "-", "dashed": (0, (5, 3)), "dotted": (0, (1.5, 2.5)), "dashdot": (0, (6, 2, 1.5, 2))}


def _spline(P, n=24):
    P = np.asarray(P, float)
    if len(P) < 3:
        return P
    Q = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1][None])
    return np.vstack(out)


class Sketch:
    """Explicit 2D scene. All methods return ``self`` (chainable)."""

    def __init__(self):
        self.points: dict = {}
        self.items: list = []

    # ---- construction -------------------------------------------------
    def point(self, name, x, y, label=None, dot=True, color="ink", label_angle=None, size=5.0):
        """Named point. ``label=True`` uses the name; ``label_angle`` sets the label direction (degrees)."""
        self.points[name] = np.array([x, y], float)
        self.items.append(("point", dict(name=name, label=(name if label is True else label), dot=dot, color=color,
                                         label_angle=label_angle, size=size)))
        return self

    def _add(self, kind, **kw):
        self.items.append((kind, kw))
        return self

    def line(self, a, b, style="solid", color="ink", lw=2.0, label=None, label_pos=0.5, label_offset=0.18, z=3):
        return self._add("line", a=a, b=b, style=style, color=color, lw=lw, label=label, label_pos=label_pos,
                         label_offset=label_offset, z=z)

    def polyline(self, points, closed=False, fill=None, color="ink", lw=2.0, style="solid", smooth=False, z=3):
        return self._add("polyline", points=points, closed=closed, fill=fill, color=color, lw=lw, style=style, smooth=smooth, z=z)

    def polygon(self, points, fill="primary", color="primary", lw=2.0, style="solid", z=2):
        return self._add("polyline", points=points, closed=True, fill=fill, color=color, lw=lw, style=style, smooth=False, z=z)

    def curve(self, points, color="primary", lw=2.4, style="solid", z=3):
        """Smooth curve through the points (Catmull–Rom spline)."""
        return self._add("polyline", points=points, closed=False, fill=None, color=color, lw=lw, style=style, smooth=True, z=z)

    def arrow(self, a, b, label=None, color="ink", lw=2.2, label_offset=0.2, style="solid", z=5, both=False):
        return self._add("arrow", a=a, b=b, label=label, color=color, lw=lw, label_offset=label_offset, style=style, z=z, both=both)

    def circle(self, center, r, fill=None, color="ink", lw=2.0, style="solid", z=2):
        return self._add("circle", center=center, r=r, fill=fill, color=color, lw=lw, style=style, z=z)

    def ellipse(self, center, a, b, angle=0.0, fill=None, color="ink", lw=2.0, z=2):
        return self._add("ellipse", center=center, a=a, b=b, angle=angle, fill=fill, color=color, lw=lw, z=z)

    def arc(self, center, r, a0, a1, color="ink", lw=2.0, label=None, style="solid", z=3):
        return self._add("arc", center=center, r=r, a0=a0, a1=a1, color=color, lw=lw, label=label, style=style, z=z)

    def angle(self, vertex, p1, p2, label=None, radius=0.35, color="secondary", right_angle=True, ccw=True):
        """Angle at ``vertex`` from the direction to ``p1`` to the direction to ``p2``."""
        return self._add("angle", vertex=vertex, p1=p1, p2=p2, label=label, radius=radius, color=color,
                         right_angle=right_angle, ccw=ccw)

    def dim(self, a, b, text, offset=0.4, side=1):
        """Technical dimension line between two points."""
        return self._add("dim", a=a, b=b, text=text, offset=offset, side=side)

    def text(self, pos, s, fs=12, color="ink", ha="center", va="center", rotation=0, weight="normal", bg=False, z=8):
        return self._add("text", pos=pos, s=s, fs=fs, color=color, ha=ha, va=va, rotation=rotation, weight=weight, bg=bg, z=z)

    def dot(self, pos, r=0.07, fill="ink", color="ink", z=6):
        return self._add("circle", center=pos, r=r, fill=fill, color=color, lw=1.2, style="solid", z=z, solid=True)

    def rect(self, corner, w, h, fill=None, color="ink", lw=2.0, text=None, fs=12, round=0.0, z=2):
        return self._add("rect", corner=corner, w=w, h=h, fill=fill, color=color, lw=lw, text=text, fs=fs, round=round, z=z)

    def box(self, center, w, h, text=None, fill="primary", color="primary", lw=2.2, fs=13, round=0.06, z=3):
        c = np.asarray(center, float)
        return self.rect((c[0] - w / 2, c[1] - h / 2), w, h, fill=fill, color=color, lw=lw, text=text, fs=fs, round=round, z=z)

    def spring(self, a, b, n=8, w=0.2, color="ink", lw=1.8):
        return self._add("spring", a=a, b=b, n=n, w=w, color=color, lw=lw)

    def wave(self, a, b, amp=0.12, wl=0.35, color="secondary", lw=1.8):
        """Wavy line (photon, wave)."""
        return self._add("wave", a=a, b=b, amp=amp, wl=wl, color=color, lw=lw)

    def coil(self, a, b, r=0.1, wl=0.2, color="secondary", lw=1.8):
        """Spiral (gluon)."""
        return self._add("coil", a=a, b=b, r=r, wl=wl, color=color, lw=lw)

    def ground(self, x0, x1, y, depth=0.25):
        return self._add("ground", x0=x0, x1=x1, y=y, depth=depth)

    def wall(self, x, y0, y1, side=-1, depth=0.25):
        return self._add("wall", x=x, y0=y0, y1=y1, side=side, depth=depth)

    def axes(self, origin=(0, 0), length=(3, 3), labels=("x", "y"), color="muted"):
        return self._add("axes", origin=origin, length=length, labels=labels, color=color)

    # ---- utilities ---------------------------------------------------
    def _p(self, p):
        if isinstance(p, str):
            if p not in self.points:
                raise KeyError(f"Unknown point: {p!r}. Defined: {list(self.points)}")
            return self.points[p]
        return np.asarray(p, float)

    def _col(self, pal, c, default="ink"):
        c = c or default
        if c == "none":
            return "none"
        if pal.outline:
            return pal.ink
        return {"ink": pal.ink, "primary": pal.primary, "secondary": pal.secondary, "muted": pal.muted,
                "accent": pal.accent_mid}.get(c, c)

    def _fill(self, pal, f, solid=False):
        if f is None or f == "none":
            return "none"
        if pal.outline:
            return pal.bg if solid is False else pal.ink
        base = self._col(pal, f)
        return base if solid else pal.soft(base, 0.2)

    def bounds(self):
        pts = list(self.points.values())
        for kind, kw in self.items:
            for key in ("a", "b", "pos", "center", "vertex", "p1", "p2", "corner"):
                if key in kw and kw[key] is not None and not (key == "center" and kind in ("ellipse",) and False):
                    try:
                        pts.append(self._p(kw[key]))
                    except KeyError:
                        pass
            if kind in ("polyline",):
                pts += [self._p(p) for p in kw["points"]]
            if kind == "circle":
                c = self._p(kw["center"]); r = kw["r"]
                pts += [c + [r, r], c - [r, r]]
            if kind == "arc":
                c = self._p(kw["center"]); r = kw["r"]
                pts += [c + [r, r], c - [r, r]]
            if kind == "ellipse":
                c = self._p(kw["center"]); m = max(kw["a"], kw["b"])
                pts += [c + [m, m], c - [m, m]]
            if kind == "rect":
                c = self._p(kw["corner"]); pts.append(c + [kw["w"], kw["h"]])
            if kind == "ground":
                pts += [np.array([kw["x0"], kw["y"] - kw["depth"]]), np.array([kw["x1"], kw["y"]])]
            if kind == "wall":
                pts += [np.array([kw["x"] + kw["side"] * kw["depth"], kw["y0"]]), np.array([kw["x"], kw["y1"]])]
            if kind == "axes":
                o = np.asarray(kw["origin"], float); L = kw["length"]
                pts += [o, o + [L[0], L[1]]]
        P = np.array(pts) if pts else np.zeros((1, 2))
        return P.min(0), P.max(0)

    # ---- drawing ---------------------------------------------------------
    def __call__(self, ax, pal=None):
        pal = pal or get_palette()
        cen = np.mean(list(self.points.values()), axis=0) if self.points else np.zeros(2)
        lo, hi = self.bounds()
        span = max(*(hi - lo), 1e-9)
        for kind, kw in self.items:
            getattr(self, "_draw_" + kind)(ax, pal, kw, cen, span)
        return ax

    def _draw_point(self, ax, pal, kw, cen, span):
        p = self.points[kw["name"]]
        col = self._col(pal, kw["color"])
        if kw["dot"]:
            ax.scatter([p[0]], [p[1]], s=kw["size"] ** 2 * 1.2, color=col, zorder=7, edgecolors=pal.bg, linewidths=1.0)
        if kw["label"]:
            if kw["label_angle"] is not None:
                t = np.radians(kw["label_angle"]); d = np.array([np.cos(t), np.sin(t)])
            else:
                d = p - cen
                d = d / np.hypot(*d) if np.hypot(*d) > 1e-9 else np.array([0, 1.0])
            ax.text(*(p + d * 0.045 * span * 1.8), kw["label"], fontsize=13, fontweight="bold", color=pal.ink,
                    ha="center", va="center", zorder=8)

    def _draw_line(self, ax, pal, kw, cen, span):
        a, b = self._p(kw["a"]), self._p(kw["b"])
        col = self._col(pal, kw["color"])
        ax.plot(*zip(a, b), color=col, lw=kw["lw"], ls=_LS.get(kw["style"], kw["style"]), zorder=kw["z"], solid_capstyle="round")
        if kw["label"]:
            d = b - a
            n = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
            m = a + d * kw["label_pos"] + n * kw["label_offset"]
            ax.text(*m, kw["label"], fontsize=12, color=pal.ink, ha="center", va="center", zorder=8)

    def _draw_polyline(self, ax, pal, kw, cen, span):
        P = np.array([self._p(p) for p in kw["points"]])
        if kw["smooth"]:
            P = _spline(np.vstack([P, P[:1]]) if kw["closed"] else P)
        col = self._col(pal, kw["color"])
        if kw["closed"] and kw["fill"] is not None:
            ax.add_patch(Polygon(P, closed=True, fc=self._fill(pal, kw["fill"]), ec="none", zorder=kw["z"] - 0.5))
        ax.plot(*(np.vstack([P, P[:1]]).T if kw["closed"] else P.T), color=col, lw=kw["lw"], ls=_LS.get(kw["style"], kw["style"]),
                zorder=kw["z"], solid_joinstyle="round", solid_capstyle="round")

    def _draw_arrow(self, ax, pal, kw, cen, span):
        a, b = self._p(kw["a"]), self._p(kw["b"])
        col = self._col(pal, kw["color"])
        arrow(ax, a, b, col, lw=kw["lw"], ms=14, z=kw["z"], ls=_LS.get(kw["style"], kw["style"]),
              style="<|-|>" if kw["both"] else "-|>")
        if kw["label"]:
            d = b - a
            n = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
            ax.text(*((a + b) / 2 + n * kw["label_offset"]), kw["label"], fontsize=13, color=pal.deep(col, .25) if col != "none" and not pal.outline else pal.ink,
                    ha="center", va="center", zorder=8)

    def _draw_circle(self, ax, pal, kw, cen, span):
        col = self._col(pal, kw["color"])
        ax.add_patch(Circle(self._p(kw["center"]), kw["r"], fc=self._fill(pal, kw["fill"], kw.get("solid", False)), ec=col,
                            lw=kw["lw"], ls=_LS.get(kw["style"], kw["style"]), zorder=kw["z"]))

    def _draw_ellipse(self, ax, pal, kw, cen, span):
        ax.add_patch(Ellipse(self._p(kw["center"]), 2 * kw["a"], 2 * kw["b"], angle=kw["angle"], fc=self._fill(pal, kw["fill"]),
                             ec=self._col(pal, kw["color"]), lw=kw["lw"], zorder=kw["z"]))

    def _draw_arc(self, ax, pal, kw, cen, span):
        c = self._p(kw["center"])
        col = self._col(pal, kw["color"])
        ax.add_patch(Arc(c, 2 * kw["r"], 2 * kw["r"], theta1=kw["a0"], theta2=kw["a1"], color=col, lw=kw["lw"],
                         ls=_LS.get(kw["style"], kw["style"]), zorder=kw["z"]))
        if kw["label"]:
            m = np.radians((kw["a0"] + kw["a1"]) / 2)
            ax.text(c[0] + 1.22 * kw["r"] * np.cos(m), c[1] + 1.22 * kw["r"] * np.sin(m), kw["label"], fontsize=12,
                    color=pal.ink, ha="center", va="center", zorder=8)

    def _draw_angle(self, ax, pal, kw, cen, span):
        v = self._p(kw["vertex"])
        angle_marker(ax, v, self._p(kw["p1"]) - v, self._p(kw["p2"]) - v, kw["radius"], pal, text=kw["label"],
                     color=self._col(pal, kw["color"]), right_angle=kw["right_angle"], ccw=kw["ccw"])

    def _draw_dim(self, ax, pal, kw, cen, span):
        dimension_line(ax, self._p(kw["a"]), self._p(kw["b"]), kw["text"], pal, offset=kw["offset"], side=kw["side"])

    def _draw_text(self, ax, pal, kw, cen, span):
        ax.text(*self._p(kw["pos"]), kw["s"], fontsize=kw["fs"], color=self._col(pal, kw["color"]), ha=kw["ha"], va=kw["va"],
                rotation=kw["rotation"], fontweight=kw["weight"], zorder=kw["z"],
                bbox=dict(boxstyle="square,pad=0.15", fc=pal.bg, ec="none") if kw["bg"] else None)

    def _draw_rect(self, ax, pal, kw, cen, span):
        c = self._p(kw["corner"])
        col = self._col(pal, kw["color"])
        if kw["round"]:
            patch = FancyBboxPatch(c, kw["w"], kw["h"], boxstyle=f"round,pad=0,rounding_size={kw['round']}",
                                   fc=self._fill(pal, kw["fill"]), ec=col, lw=kw["lw"], zorder=kw["z"])
        else:
            patch = Rectangle(c, kw["w"], kw["h"], fc=self._fill(pal, kw["fill"]), ec=col, lw=kw["lw"], zorder=kw["z"])
        ax.add_patch(patch)
        if kw["text"]:
            ax.text(c[0] + kw["w"] / 2, c[1] + kw["h"] / 2, kw["text"], fontsize=kw["fs"], color=pal.ink, ha="center",
                    va="center", zorder=kw["z"] + 1)

    def _draw_spring(self, ax, pal, kw, cen, span):
        spring(ax, self._p(kw["a"]), self._p(kw["b"]), self._col(pal, kw["color"]), n=kw["n"], w=kw["w"], lw=kw["lw"])

    def _draw_wave(self, ax, pal, kw, cen, span):
        wavy(ax, self._p(kw["a"]), self._p(kw["b"]), self._col(pal, kw["color"]), amp=kw["amp"], wl=kw["wl"], lw=kw["lw"], lead=0.2)

    def _draw_coil(self, ax, pal, kw, cen, span):
        coil(ax, self._p(kw["a"]), self._p(kw["b"]), self._col(pal, kw["color"]), r=kw["r"], wl=kw["wl"], lw=kw["lw"])

    def _draw_ground(self, ax, pal, kw, cen, span):
        ground(ax, kw["x0"], kw["x1"], kw["y"], pal.tone(0.6), depth=kw["depth"])

    def _draw_wall(self, ax, pal, kw, cen, span):
        wall(ax, kw["x"], kw["y0"], kw["y1"], pal.tone(0.6), depth=kw["depth"], side=kw["side"])

    def _draw_axes(self, ax, pal, kw, cen, span):
        o = np.asarray(kw["origin"], float); L = kw["length"]
        col = self._col(pal, kw["color"])
        arrow(ax, o, o + [L[0], 0], col, lw=1.3, ms=10, z=1)
        arrow(ax, o, o + [0, L[1]], col, lw=1.3, ms=10, z=1)
        ax.text(o[0] + L[0], o[1] - 0.05 * span, kw["labels"][0], fontsize=11, color=col, ha="right", va="top")
        ax.text(o[0] + 0.04 * span, o[1] + L[1], kw["labels"][1], fontsize=11, color=col, ha="left", va="top")

    # ---- own figure ------------------------------------------------
    def draw(self, **kw):
        """Draw the scene in a new figure (equivalent to ``fg.sketch(self, **kw)``)."""
        return sketch(self, **kw)


@figure
def sketch(scene, pad=0.12, title=None, ax=None, figsize=(5.5, 4.5), save=None, style=None):
    """Draw a ``Sketch`` in a new figure with hidden axes and a 1:1 aspect ratio."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    scene(ax, pal)
    lo, hi = scene.bounds()
    p = pad * max(*(hi - lo), 1e-9)
    ax.set_xlim(lo[0] - p, hi[0] + p)
    ax.set_ylim(lo[1] - p, hi[1] + p)
    finish(fig, created, save)
    return fig, ax
