"""Shared drawing primitives for the physics figures."""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle


def _frame(p0, p1):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.hypot(*d)
    u = d / L if L > 0 else np.array([1.0, 0.0])
    return p0, p1, L, u, np.array([-u[1], u[0]])


def wavy(ax, p0, p1, color, amp=0.12, wl=0.35, lw=1.6, z=3, lead=0.0):
    """Wavy line (photon, boson) between two points."""
    p0, p1, L, u, n = _frame(p0, p1)
    s = np.linspace(0, L, max(int(L / wl * 24), 40))
    env = np.clip(np.minimum(s, L - s) / max(lead, 1e-9), 0, 1) if lead else 1.0
    pts = p0 + np.outer(s, u) + np.outer(amp * np.sin(2 * np.pi * s / wl) * env, n)
    ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, zorder=z, solid_capstyle="round")


def coil(ax, p0, p1, color, r=0.11, wl=0.22, lw=1.6, z=3):
    """Spiral line (gluon)."""
    p0, p1, L, u, n = _frame(p0, p1)
    k = max(int(L / wl), 2)
    t = np.linspace(0, 2 * np.pi * k, 60 * k)
    s = t / (2 * np.pi * k) * L
    pts = p0 + np.outer(s - r * 1.6 * np.sin(t), u) + np.outer(r * (1 - np.cos(t)) * 1.0 - r, n)
    ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, zorder=z, solid_capstyle="round")


def spring(ax, p0, p1, color, n=8, w=0.18, lw=1.8, z=3, lead=0.18):
    """Spring (zigzag with straight terminals)."""
    p0, p1, L, u, nrm = _frame(p0, p1)
    a, b = p0 + u * lead, p1 - u * lead
    xs = np.linspace(0, 1, 2 * n + 1)[1:-1]
    pts = [p0, a]
    for i, t in enumerate(xs):
        pts.append(a + (b - a) * t + nrm * w * (1 if i % 2 == 0 else -1))
    pts += [b, p1]
    P = np.array(pts)
    ax.plot(P[:, 0], P[:, 1], color=color, lw=lw, zorder=z, solid_joinstyle="round")


def ground(ax, x0, x1, y, color, depth=0.25, n=None, lw=1.2, z=1):
    """Ground line with hatching below."""
    ax.plot([x0, x1], [y, y], color=color, lw=lw * 1.6, zorder=z + 1)
    n = n or int((x1 - x0) / 0.18)
    for x in np.linspace(x0, x1, n):
        ax.plot([x, x - depth * 0.8], [y, y - depth], color=color, lw=lw * 0.8, zorder=z)


def wall(ax, x, y0, y1, color, depth=0.25, side=-1, lw=1.2, z=1):
    """Vertical wall with hatching (``side=-1``: hatching on the left)."""
    ax.plot([x, x], [y0, y1], color=color, lw=lw * 1.6, zorder=z + 1)
    for y in np.linspace(y0, y1, int(abs(y1 - y0) / 0.18)):
        ax.plot([x, x + side * depth], [y, y - depth * 0.8], color=color, lw=lw * 0.8, zorder=z)


def arc_text(ax, c, r, a0, a1, text, color, fs=10.5, lw=1.4, rt=1.45, z=4):
    """Angle arc (degrees) with a label."""
    from matplotlib.patches import Arc
    ax.add_patch(Arc(c, 2 * r, 2 * r, theta1=a0, theta2=a1, color=color, lw=lw, zorder=z))
    m = np.radians((a0 + a1) / 2)
    if text:
        ax.text(c[0] + rt * r * np.cos(m), c[1] + rt * r * np.sin(m), text, fontsize=fs, color=color,
                ha="center", va="center", zorder=z + 1)


def box_label(ax, xy, text, pal, fs=11, color=None, ha="center", va="center", z=8, bg=True, **kw):
    ax.text(*xy, text, fontsize=fs, color=color or pal.ink, ha=ha, va=va, zorder=z,
            bbox=dict(boxstyle="square,pad=0.12", fc=pal.bg, ec="none") if bg else None, **kw)


def hline_axes(ax, pal, x0, x1, y, label=None, fs=10.5):
    from ._core import arrow
    arrow(ax, (x0, y), (x1, y), pal.tone(0.55), lw=1.2, ms=9, z=1)
    if label:
        ax.text(x1, y - 0.12, label, fontsize=fs, color=pal.muted, ha="right", va="top")


def wavelength_to_rgb(wl):
    """Approximate spectral colour (nm -> RGB)."""
    wl = float(wl)
    if 380 <= wl < 440:
        r, g, b = -(wl - 440) / 60, 0.0, 1.0
    elif wl < 490:
        r, g, b = 0.0, (wl - 440) / 50, 1.0
    elif wl < 510:
        r, g, b = 0.0, 1.0, -(wl - 510) / 20
    elif wl < 580:
        r, g, b = (wl - 510) / 70, 1.0, 0.0
    elif wl < 645:
        r, g, b = 1.0, -(wl - 645) / 65, 0.0
    elif wl <= 780:
        r, g, b = 1.0, 0.0, 0.0
    else:
        return (0.35, 0.0, 0.0)
    f = 0.3 + 0.7 * (wl - 380) / 40 if wl < 420 else 0.3 + 0.7 * (780 - wl) / 80 if wl > 700 else 1.0
    return tuple(np.clip((c * f) ** 0.8, 0, 1) for c in (r, g, b))
