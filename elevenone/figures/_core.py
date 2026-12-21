"""
Shared core for all ``elevenone.figures`` figures.

* Reads the active colour scheme from ``Data`` (``Data.set_style``) so the figures match the
  rest of the library's plots.
* Provides canvas helpers, arrows, dimension lines and angle arcs.
* Understands ``Quantity``: any length can be given with units.
"""
from __future__ import annotations

import functools
import matplotlib
from dataclasses import dataclass

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb, to_hex
from matplotlib.patches import Arc

__all__ = ["Palette", "get_palette", "use_style", "mix", "set_outline"]

_OUTLINE = False
_COLORS: dict = {}          # colours forced by the figure being drawn (``colors=`` argument)

_FALLBACK = {
    "primary": "#00ccff", "secondary": "#ff2ad4", "facecolor": "#fcfcfc",
    "figure_facecolor": "#ffffff", "grid_color": "#ebebeb",
    "text_color": "#1a1a1a", "error_color": "#888888",
}


# ============================================================================
# COLOUR
# ============================================================================
def mix(c1, c2, t: float) -> str:
    """Linear blend of two colours: ``t=0`` -> c1, ``t=1`` -> c2."""
    a, b = np.array(to_rgb(c1)), np.array(to_rgb(c2))
    return to_hex(np.clip(a * (1 - t) + b * t, 0, 1))


def luminance(c) -> float:
    r, g, b = to_rgb(c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@dataclass(frozen=True)
class Palette:
    """Figure colour scheme (derived from the ``Data`` style)."""
    primary: str
    secondary: str
    facecolor: str
    figure_facecolor: str
    grid_color: str
    text_color: str
    error_color: str
    outline: bool = False        # "outline" mode: black lines on a white background

    @property
    def bg(self) -> str:
        return self.figure_facecolor

    @property
    def ink(self) -> str:
        return self.text_color

    @property
    def muted(self) -> str:
        return self.ink if self.outline else mix(self.bg, self.ink, 0.55)

    @property
    def hairline(self) -> str:
        return self.ink if self.outline else mix(self.bg, self.ink, 0.18)

    @property
    def accent_mid(self) -> str:
        return self.ink if self.outline else mix(self.primary, self.secondary, 0.5)

    def tone(self, t: float) -> str:
        """Grey between background and ink (``t``=0 background, 1 ink). In outline mode: always ink."""
        return self.ink if self.outline else mix(self.bg, self.ink, t)

    def strong(self, color) -> str:
        """'Solid' fill colour (outline mode has no fills: background)."""
        return self.bg if self.outline else color

    def soft(self, color=None, t: float = 0.14) -> str:
        """Very light version of a colour (for fills). In outline mode: no fill."""
        return self.bg if self.outline else mix(self.bg, color or self.primary, t)

    def deep(self, color, t: float = 0.30) -> str:
        """Darker version of a colour (so text stays legible)."""
        return self.ink if self.outline else mix(color, self.ink, t)

    def on(self, color) -> str:
        """Legible text colour on a ``color`` background."""
        if self.outline:
            return self.ink
        return "#ffffff" if luminance(color) < 0.58 else self.ink

    def series(self, n: int) -> list:
        """``n`` distinguishable colours derived from the scheme."""
        if self.outline:
            return [self.ink] * n
        base = [self.primary, self.secondary, self.accent_mid,
                self.deep(self.primary, 0.55), self.deep(self.secondary, 0.55), self.muted]
        out = []
        for i in range(n):
            c = base[i % len(base)]
            out.append(c if i < len(base) else mix(c, self.bg, 0.35))
        return out


def _data_class():
    try:
        from ..data import Data  # lazy import: avoids circular dependencies
        return Data
    except Exception:
        return None


def get_palette(style=None, **overrides) -> Palette:
    """Active palette. ``style`` may be the name of a registered style or a dict."""
    if style == "outline" or (style is None and _OUTLINE):
        return Palette(primary="#000000", secondary="#000000", facecolor="#ffffff",
                       figure_facecolor="#ffffff", grid_color="#000000", text_color="#000000",
                       error_color="#000000", outline=True)
    base = dict(_FALLBACK)
    Data = _data_class()
    catalog = {}
    if Data is not None:
        catalog = getattr(Data, "_styles", {})
        base.update({
            "primary": Data._primary_color, "secondary": Data._secondary_color,
            "facecolor": Data._facecolor, "figure_facecolor": Data._figure_facecolor,
            "grid_color": Data._grid_color, "text_color": Data._text_color,
            "error_color": Data._error_color,
        })
    else:
        try:
            from ..styles import DEFAULT_STYLES
            catalog = DEFAULT_STYLES
            base.update(DEFAULT_STYLES["elevenone"])
        except Exception:
            pass
    if isinstance(style, str):
        if style not in catalog:
            raise ValueError(f"Estilo '{style}' no encontrado. Disponibles: {list(catalog)}")
        base.update(catalog[style])
    elif isinstance(style, dict):
        base.update({k: v for k, v in style.items() if k in base})
    base.update({k: v for k, v in overrides.items() if k in base and v is not None})
    base.update({k: v for k, v in _COLORS.items() if k in base})
    return Palette(**base)


def set_outline(flag: bool = True):
    """Globally enable/disable 'outline' mode (black on white, no title)."""
    global _OUTLINE
    _OUTLINE = bool(flag)


def _scale_artists(ax, fontscale, lwscale):
    from matplotlib.text import Text, Annotation
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.collections import Collection
    axes = list(np.ravel(ax)) if isinstance(ax, (list, tuple, np.ndarray)) else [ax]
    seen = set()
    for a_ in axes:
        for art in a_.findobj():
            if id(art) in seen:
                continue
            seen.add(id(art))
            if fontscale and isinstance(art, Text) and art.get_text():
                art.set_fontsize(art.get_fontsize() * fontscale)
            if lwscale:
                if isinstance(art, Annotation) and art.arrow_patch is not None:
                    art.arrow_patch.set_linewidth(art.arrow_patch.get_linewidth() * lwscale)
                elif isinstance(art, Line2D):
                    art.set_linewidth(art.get_linewidth() * lwscale)
                elif isinstance(art, Patch) and not isinstance(art, matplotlib.patches.FancyArrowPatch):
                    art.set_linewidth(art.get_linewidth() * lwscale)
                elif isinstance(art, Collection) and not hasattr(art, "get_sizes"):
                    pass


def figure(fn):
    """
    Decorator that adds the universal customisation arguments to every figure:

    outline   : True -> outline only (black on white, no title or legends)
    colors    : dict of scheme colours, e.g. ``{"primary": "#e63946", "secondary": "#1d3557"}``
                (keys: primary, secondary, text_color, figure_facecolor, facecolor, grid_color)
    fontscale : factor applied to ALL text in the figure (1.2 = 20 % larger)
    lwscale   : factor applied to the width of ALL lines
    extra     : function ``f(ax)`` (or a ``Sketch``) run at the end to draw on top
    """
    @functools.wraps(fn)
    def wrapper(*args, outline=None, colors=None, fontscale=None, lwscale=None, extra=None, **kwargs):
        if outline:
            kwargs["style"] = "outline"
        old = dict(_COLORS)
        if colors:
            _COLORS.update(colors)
        try:
            res = fn(*args, **kwargs)
            pal = get_palette(kwargs.get("style"))
        finally:
            _COLORS.clear()
            _COLORS.update(old)
        fig, ax = res
        if extra is not None:
            axs = list(np.ravel(ax)) if isinstance(ax, (list, tuple, np.ndarray)) else [ax]
            import inspect
            try:
                nparams = len(inspect.signature(extra).parameters)
            except (TypeError, ValueError):
                nparams = 1
            for a_ in axs[:1]:
                extra(a_) if nparams <= 1 else extra(a_, pal)
        if fontscale or lwscale:
            _scale_artists(ax, fontscale, lwscale)
        return res
    wrapper.__doc__ = (fn.__doc__ or "") + (
        "\n\n    Argumentos universales: outline, colors, fontscale, lwscale, extra (ver ``figure``).\n")
    return wrapper


def use_style(name: str = None, **kwargs):
    """Shortcut for ``Data.set_style``: changes the colour scheme of the WHOLE library."""
    Data = _data_class()
    if Data is None:
        raise RuntimeError("Could not import elevenone.data.Data")
    Data.set_style(name, **kwargs)


def apply_rc():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans", "Liberation Sans"],
        "mathtext.fontset": "dejavusans",
    })


# ============================================================================
# UNITS (optional Quantity)
# ============================================================================
def _is_q(x) -> bool:
    return hasattr(x, "value") and hasattr(x, "unit")


def read_values(*xs):
    """Convert numbers/Quantity to floats (same units). -> (list, unit|None)."""
    unit, out = None, []
    for x in xs:
        if x is None:
            out.append(None)
            continue
        if _is_q(x):
            if unit is None:
                unit = x.unit
            elif x.unit is not unit:
                x = x.convert_to(unit)
            out.append(float(np.asarray(x.value)))
        else:
            out.append(float(x))
    return out, unit


def fmt(v: float, unit=None, digits: int = 4) -> str:
    s = f"{v:.{digits}g}"
    return f"{s} {unit.symbol}" if unit is not None else s


def text_of(x, digits: int = 4) -> str:
    """Text for a label: str as is, number/Quantity formatted."""
    if isinstance(x, str):
        return x
    (v,), u = read_values(x)
    return fmt(v, u, digits)


def letters(n: int, start: int = 0) -> list:
    return [chr(ord("A") + (start + i) % 26) for i in range(n)]


# ============================================================================
# CANVASES
# ============================================================================
def new_canvas(ax, figsize, pal: Palette, title=None, equal=True, off=True, projection=None):
    """Standard canvas (2D or 3D). -> (fig, ax, created)"""
    apply_rc()
    if pal.outline:
        title = None
    created = ax is None
    if created:
        fig = plt.figure(figsize=figsize, dpi=200)
        ax = fig.add_subplot(111, projection=projection)
    else:
        fig = ax.get_figure()
    fig.patch.set_facecolor(pal.bg)
    ax.set_facecolor(pal.bg)
    if off:
        ax.set_axis_off()
    if equal and projection is None:
        ax.set_aspect("equal")
    if title:
        ax.set_title(title, fontsize=13, fontweight="bold", color=pal.ink, pad=15, loc="left")
    return fig, ax, created


def inch_canvas(ax, pal: Palette, xmin, xmax, ymin, ymax, title=None, margin=0.25,
                figsize=None, min_size=(1.6, 1.2)):
    """
    Canvas where 1 data unit = 1 inch (if the figure is our own).
    Returns ``fig, ax, k, created`` with ``k`` = effective scale factor for
    fonts and line widths (``k=1`` for our own figures).
    """
    apply_rc()
    if pal.outline:
        title = None
    w, h = xmax - xmin, ymax - ymin
    if w < min_size[0]:
        c, w = (xmin + xmax) / 2, min_size[0]
        xmin, xmax = c - w / 2, c + w / 2
    if h < min_size[1]:
        c, h = (ymin + ymax) / 2, min_size[1]
        ymin, ymax = c - h / 2, c + h / 2
    extra = 0.45 if title else 0.0
    W, H = w + 2 * margin, h + 2 * margin + extra
    created = ax is None
    if created:
        fig = plt.figure(figsize=figsize or (W, H), dpi=200)
        ax = fig.add_axes([0, 0, 1, 1])
    else:
        fig = ax.get_figure()
    fig.patch.set_facecolor(pal.bg)
    ax.set_facecolor(pal.bg)
    ax.set_axis_off()
    ax.set_xlim(xmin - margin, xmax + margin)
    ax.set_ylim(ymin - margin, ymax + margin + extra)
    ax.set_aspect("equal")
    ax.apply_aspect()
    pos = ax.get_position()
    fw, fh = fig.get_size_inches()
    k = (pos.width * fw) / (ax.get_xlim()[1] - ax.get_xlim()[0])
    k = 1.0 if (created and figsize is None) else k
    if title:
        ax.text(xmin, ymax + 0.12, title, fontsize=13 * k, fontweight="bold", color=pal.ink,
                ha="left", va="bottom")
    return fig, ax, k, created


def set_extent(ax, xs, ys, pad=0.18):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    dx, dy = np.ptp(xs) or 1.0, np.ptp(ys) or 1.0
    p = pad * max(dx, dy)
    ax.set_xlim(xs.min() - p, xs.max() + p)
    ax.set_ylim(ys.min() - p, ys.max() + p)


def finish(fig, created: bool, save=None, tight=True, dpi=300):
    if created and tight:
        fig.tight_layout()
    if save:
        fig.savefig(save, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())


# ============================================================================
# 2D PRIMITIVES
# ============================================================================
def arrow(ax, p0, p1, color, lw=2.0, ms=13, style="-|>", z=4, ls="-", shrink=0.0):
    ax.annotate("", xy=p1, xytext=p0, zorder=z,
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, mutation_scale=ms,
                                shrinkA=shrink, shrinkB=shrink, linestyle=ls,
                                capstyle="round", joinstyle="round"))


def dimension_line(ax, p0, p1, text, pal: Palette, offset=0.35, side=1, fontsize=10.5, z=3):
    """Technical dimension line between ``p0`` and ``p1``, offset ``offset`` towards side ``side`` (±1)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.hypot(*d)
    u = d / L
    n = np.array([-u[1], u[0]]) * side
    a, b = p0 + n * offset, p1 + n * offset
    gap, over = 0.06 * abs(offset) + 0.02, 0.10 * abs(offset)
    for p in (p0, p1):
        ax.plot(*zip(p + n * gap * np.sign(offset), p + n * (offset + over * np.sign(offset))),
                color=pal.muted, lw=0.8, zorder=z)
    arrow(ax, a, b, pal.muted, lw=1.1, ms=9, style="<|-|>", z=z)
    ang = np.degrees(np.arctan2(u[1], u[0]))
    if ang > 90 or ang <= -90:
        ang += 180
    ax.text(*(a + b) / 2, text, fontsize=fontsize, color=pal.ink, ha="center", va="center",
            rotation=ang, rotation_mode="anchor", zorder=z + 1,
            bbox=dict(boxstyle="square,pad=0.18", fc=pal.bg, ec="none"))


def angle_marker(ax, vertex, u1, u2, radius, pal: Palette, text=None, color=None,
                 right_angle=True, fontsize=10, z=3, ccw=True):
    """
    Mark the angle from direction ``u1`` to ``u2`` (counter-clockwise if
    ``ccw``). Draws a small square for a right angle, an arc otherwise.
    """
    v = np.asarray(vertex, float)
    u1, u2 = np.asarray(u1, float), np.asarray(u2, float)
    u1, u2 = u1 / np.hypot(*u1), u2 / np.hypot(*u2)
    a1 = np.degrees(np.arctan2(u1[1], u1[0]))
    a2 = np.degrees(np.arctan2(u2[1], u2[0]))
    if not ccw:
        a1, a2 = a2, a1
    sweep = (a2 - a1) % 360
    color = color or pal.secondary
    if right_angle and abs(sweep - 90) < 0.5:
        s = radius * 0.8
        pts = np.array([v + s * u1, v + s * (u1 + u2), v + s * u2])
        ax.plot(pts[:, 0], pts[:, 1], color=color, lw=1.4, zorder=z)
    else:
        ax.add_patch(Arc(v, 2 * radius, 2 * radius, theta1=a1, theta2=a1 + sweep,
                         color=color, lw=1.5, zorder=z))
    if text:
        mid = np.radians(a1 + sweep / 2)
        r = radius * (1.9 if sweep < 60 else 1.6)
        ax.text(v[0] + r * np.cos(mid), v[1] + r * np.sin(mid), text, fontsize=fontsize,
                color=pal.deep(color, 0.35), ha="center", va="center", zorder=z + 1)
    return sweep


def plot_canvas(ax, figsize, pal: Palette, title=None, xlabel=None, ylabel=None,
                yticks=True, xticks=True, grid=False):
    """Minimal plot axes (only left/bottom spines)."""
    apply_rc()
    if pal.outline:
        title = None
    created = ax is None
    if created:
        fig = plt.figure(figsize=figsize, dpi=200)
        ax = fig.add_subplot(111)
    else:
        fig = ax.get_figure()
    fig.patch.set_facecolor(pal.bg)
    ax.set_facecolor(pal.bg)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(pal.ink if pal.outline else pal.tone(0.45))
        ax.spines[sp].set_linewidth(1.2)
    ax.tick_params(colors=pal.ink if pal.outline else pal.muted, labelsize=10, length=3.5)
    if not yticks:
        ax.set_yticks([])
    if not xticks:
        ax.set_xticks([])
    if grid and not pal.outline:
        ax.grid(True, color=pal.grid_color, lw=0.8)
        ax.set_axisbelow(True)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=11, color=pal.ink)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=11, color=pal.ink)
    if title:
        ax.set_title(title, fontsize=13, fontweight="bold", color=pal.ink, pad=12, loc="left")
    return fig, ax, created
