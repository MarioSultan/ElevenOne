"""
Mini flowcharts: ``flowchart``.

Each step is a ``str``, a ``(text, kind)`` tuple or a ``dict``. Kinds: ``process`` (default),
``start``/``end`` (terminators), ``decision`` (diamond) and ``io`` (input/output).
A decision can branch with ``no=``:

* ``no="Show error"``            -> side node
* ``no=("Show error", "end")``   -> side node with a kind
* ``no=2``                       -> loop: goes back to step no. 2 (0-based index)

>>> flowchart(["Read data", "Filter noise",
...            {"text": "Converged?", "kind": "decision", "no": 1},
...            "Save results"])
"""
from __future__ import annotations

import textwrap

import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon

from ._core import figure, get_palette, inch_canvas, finish, arrow, mix

__all__ = ["flowchart"]

_KIND_ALIAS = {"terminal": "start", "input": "io", "output": "io", "data": "io", "if": "decision"}


def _norm(step, i, n, terminals):
    if isinstance(step, str):
        d = {"text": step}
    elif isinstance(step, (tuple, list)):
        d = {"text": step[0], **({"kind": step[1]} if len(step) > 1 else {})}
    else:
        d = dict(step)
    kind = d.get("kind")
    if kind is None:
        kind = "start" if (terminals and i == 0) else "end" if (terminals and i == n - 1) else "process"
    d["kind"] = _KIND_ALIAS.get(kind, kind)
    if d["kind"] not in ("start", "end", "process", "decision", "io"):
        raise ValueError(f"Unknown node kind: {kind!r}")
    return d


class _Node:
    def __init__(self, d, fs, wrap):
        self.d, self.kind = d, d["kind"]
        self.text = textwrap.fill(str(d["text"]), wrap) if "\n" not in str(d["text"]) else str(d["text"])
        lines = self.text.split("\n")
        tw = max(len(l) for l in lines) * fs * 0.58 / 72
        th = len(lines) * fs * 1.28 / 72
        if self.kind == "decision":
            self.w, self.h = max(1.9, 2 * tw + 0.35), max(1.1, 2 * th + 0.3)
        elif self.kind in ("start", "end"):
            self.w, self.h = max(1.4, tw + 0.75), max(0.52, th + 0.34)
        elif self.kind == "io":
            self.w, self.h = max(1.6, tw + 1.0), max(0.58, th + 0.36)
        else:
            self.w, self.h = max(1.5, tw + 0.5), max(0.58, th + 0.36)
        self.x = self.y = 0.0


@figure
def flowchart(steps=None, direction="down", terminals=True, wrap=20, fontsize=10.5, gap=0.55,
              labels=("Yes", "No"), nodes=None, edges=None, title=None, ax=None, figsize=None, save=None,
              style=None):
    """
    Vertical (``direction="down"``) or horizontal (``"right"``) flowchart.

    With your own ``ax`` or ``figsize`` the diagram is rescaled to fit.

    **Graph mode** (everything explicit): ``nodes`` and ``edges`` instead of ``steps``::

        flowchart(nodes={"start": ("Start", "start", (0, 0)),
                         "measure": ("Measure T", "process", (0, 1)),
                         "stable":  ("T stable?", "decision", (0, 2)),
                         "wait": ("Wait 5 min", "process", (1, 2)),
                         "stop": ("Save", "io", (0, 3))},
                  edges=[("start", "measure"), ("measure", "stable"), ("stable", "stop", "Yes"),
                         ("stable", "wait", "No"), dict(a="wait", b="measure", via=[(1, 1)], style="dashed")])

    Node: ``text`` | ``(text, kind, (column, row))`` | ``dict(text, kind, pos, color)``.
    Edge: ``(a, b)`` | ``(a, b, label)`` | ``dict(a, b, label, via=[(col, row), ...], style, color)``.
    """
    if nodes is not None:
        return _graph(nodes, edges or [], wrap, fontsize, title, ax, figsize, save, style)
    if direction not in ("down", "right"):
        raise ValueError("direction debe ser 'down' o 'right'.")
    pal = get_palette(style)
    n = len(steps)
    nodes = [_Node(_norm(s, i, n, terminals), fontsize, wrap) for i, s in enumerate(steps)]
    down = direction == "down"

    # ---- main flow positions
    cur = 0.0
    for nd in nodes:
        size = nd.h if down else nd.w
        cur_c = cur - size / 2 if down else cur + size / 2
        if down:
            nd.x, nd.y = 0.0, cur_c
            cur -= size + gap
        else:
            nd.x, nd.y = cur_c, 0.0
            cur += size + gap

    # ---- branches
    side, loops = {}, []
    for i, nd in enumerate(nodes):
        no = nd.d.get("no")
        if no is None:
            continue
        if isinstance(no, int):
            loops.append((i, no))
        else:
            sd = _norm(no if not isinstance(no, str) else (no, "process"), 1, 3, False)
            sn = _Node(sd, fontsize, wrap)
            gs = 0.85
            if down:
                sn.x, sn.y = nd.x + nd.w / 2 + gs + sn.w / 2, nd.y
            else:
                sn.x, sn.y = nd.x, nd.y - nd.h / 2 - gs - sn.h / 2
            side[i] = sn

    allnodes = nodes + list(side.values())
    xmin = min(n_.x - n_.w / 2 for n_ in allnodes); xmax = max(n_.x + n_.w / 2 for n_ in allnodes)
    ymin = min(n_.y - n_.h / 2 for n_ in allnodes); ymax = max(n_.y + n_.h / 2 for n_ in allnodes)
    loop_off = 0.55
    for k, (i, j) in enumerate(loops):
        if down:
            xmax += loop_off
        else:
            ymin -= loop_off
    # side labels: leave room
    xmax += 0.1

    fig, ax, k, created = inch_canvas(ax, pal, xmin, xmax, ymin, ymax, title=title, figsize=figsize)
    fs = fontsize * k
    lw = 1.8 * max(k, 0.5)
    line_col = pal.tone(0.72)

    # ---- edges (below the nodes)
    def conn(a, b):
        if down:
            return (a.x, a.y - a.h / 2), (b.x, b.y + b.h / 2)
        return (a.x + a.w / 2, a.y), (b.x - b.w / 2, b.y)

    for a, b in zip(nodes[:-1], nodes[1:]):
        if a.kind == "end":
            continue
        p0, p1 = conn(a, b)
        arrow(ax, p0, p1, line_col, lw=lw, ms=12 * k, z=1)
        if a.kind == "decision" and (a.d.get("no") is not None):
            off = np.array([0.14, 0.0]) if down else np.array([0.0, 0.16])
            pos = np.array(p0) + (np.array([0.0, -0.18]) if down else np.array([0.2, 0.0])) + off * (1 if down else 1)
            ax.text(*pos, labels[0], fontsize=fs * 0.9, color=pal.muted, ha="left" if down else "center",
                    va="center", zorder=5)

    for i, sn in side.items():
        a = nodes[i]
        if down:
            p0, p1 = (a.x + a.w / 2, a.y), (sn.x - sn.w / 2, sn.y)
            lp, ha, va = (p0[0] + 0.12, p0[1] + 0.12), "left", "bottom"
        else:
            p0, p1 = (a.x, a.y - a.h / 2), (sn.x, sn.y + sn.h / 2)
            lp, ha, va = (p0[0] + 0.1, p0[1] - 0.14), "left", "center"
        arrow(ax, p0, p1, line_col, lw=lw, ms=12 * k, z=1)
        ax.text(*lp, labels[1], fontsize=fs * 0.9, color=pal.muted, ha=ha, va=va, zorder=5)

    right_edge = max(n_.x + n_.w / 2 for n_ in allnodes)
    bottom_edge = min(n_.y - n_.h / 2 for n_ in allnodes)
    for slot, (i, j) in enumerate(loops):
        a, b = nodes[i], nodes[j]
        if down:
            xr = max(n_.x + n_.w / 2 for n_ in nodes) + 0.4 + slot * loop_off
            pts = [(a.x + a.w / 2, a.y), (xr, a.y), (xr, b.y), (b.x + b.w / 2, b.y)]
            lp = (a.x + a.w / 2 + 0.12, a.y + 0.12); ha, va = "left", "bottom"
        else:
            yb = bottom_edge - 0.4 - slot * loop_off
            pts = [(a.x, a.y - a.h / 2), (a.x, yb), (b.x, yb), (b.x, b.y - b.h / 2)]
            lp = (a.x + 0.1, a.y - a.h / 2 - 0.16); ha, va = "left", "center"
        P = np.array(pts)
        ax.plot(P[:-1, 0], P[:-1, 1], color=line_col, lw=lw, solid_joinstyle="round", zorder=1)
        arrow(ax, pts[-2], pts[-1], line_col, lw=lw, ms=12 * k, z=1)
        ax.text(*lp, labels[1], fontsize=fs * 0.9, color=pal.muted, ha=ha, va=va, zorder=5)

    # ---- nodes
    def draw(nd, over=None):
        col = over or nd.d.get("color")
        if nd.kind in ("start", "end"):
            c = col or pal.primary
            patch = FancyBboxPatch((nd.x - nd.w / 2, nd.y - nd.h / 2), nd.w, nd.h,
                                   boxstyle=f"round,pad=0,rounding_size={nd.h / 2}",
                                   fc=pal.strong(c), ec=c, lw=lw, zorder=3)
            tcol = pal.on(pal.strong(c))
        elif nd.kind == "decision":
            c = col or pal.secondary
            patch = Polygon([(nd.x, nd.y + nd.h / 2), (nd.x + nd.w / 2, nd.y), (nd.x, nd.y - nd.h / 2),
                             (nd.x - nd.w / 2, nd.y)], closed=True, fc=pal.soft(c, 0.12), ec=c, lw=lw,
                            joinstyle="round", zorder=3)
            tcol = pal.ink
        elif nd.kind == "io":
            c = col or pal.accent_mid
            sk = 0.22
            patch = Polygon([(nd.x - nd.w / 2 + sk, nd.y + nd.h / 2), (nd.x + nd.w / 2, nd.y + nd.h / 2),
                             (nd.x + nd.w / 2 - sk, nd.y - nd.h / 2), (nd.x - nd.w / 2, nd.y - nd.h / 2)],
                            closed=True, fc=pal.soft(c, 0.12), ec=c, lw=lw, joinstyle="round", zorder=3)
            tcol = pal.ink
        else:
            c = col or pal.primary
            patch = FancyBboxPatch((nd.x - nd.w / 2, nd.y - nd.h / 2), nd.w, nd.h,
                                   boxstyle="round,pad=0,rounding_size=0.09", fc=pal.soft(c, 0.12),
                                   ec=c, lw=lw, zorder=3)
            tcol = pal.ink
        ax.add_patch(patch)
        ax.text(nd.x, nd.y, nd.text, fontsize=fs, color=tcol, ha="center", va="center",
                linespacing=1.25, zorder=5)

    for nd in allnodes:
        draw(nd)
    finish(fig, created, save, tight=False)
    return fig, ax


def _draw_node(ax, pal, nd, lw, fs):
    col = nd.d.get("color")
    if col is not None and not pal.outline:
        col = {"primary": pal.primary, "secondary": pal.secondary}.get(col, col)
    if nd.kind in ("start", "end"):
        c = col or pal.primary
        patch = FancyBboxPatch((nd.x - nd.w / 2, nd.y - nd.h / 2), nd.w, nd.h,
                               boxstyle=f"round,pad=0,rounding_size={nd.h / 2}", fc=pal.strong(c), ec=c, lw=lw, zorder=3)
        tcol = pal.on(pal.strong(c))
    elif nd.kind == "decision":
        c = col or pal.secondary
        patch = Polygon([(nd.x, nd.y + nd.h / 2), (nd.x + nd.w / 2, nd.y), (nd.x, nd.y - nd.h / 2), (nd.x - nd.w / 2, nd.y)],
                        closed=True, fc=pal.soft(c, 0.12), ec=c, lw=lw, joinstyle="round", zorder=3)
        tcol = pal.ink
    elif nd.kind == "io":
        c = col or pal.accent_mid
        sk = 0.22
        patch = Polygon([(nd.x - nd.w / 2 + sk, nd.y + nd.h / 2), (nd.x + nd.w / 2, nd.y + nd.h / 2),
                         (nd.x + nd.w / 2 - sk, nd.y - nd.h / 2), (nd.x - nd.w / 2, nd.y - nd.h / 2)],
                        closed=True, fc=pal.soft(c, 0.12), ec=c, lw=lw, joinstyle="round", zorder=3)
        tcol = pal.ink
    else:
        c = col or pal.primary
        patch = FancyBboxPatch((nd.x - nd.w / 2, nd.y - nd.h / 2), nd.w, nd.h, boxstyle="round,pad=0,rounding_size=0.09",
                               fc=pal.soft(c, 0.12), ec=c, lw=lw, zorder=3)
        tcol = pal.ink
    ax.add_patch(patch)
    ax.text(nd.x, nd.y, nd.text, fontsize=fs, color=tcol, ha="center", va="center", linespacing=1.25, zorder=5)


def _graph(nodes, edges, wrap, fontsize, title, ax, figsize, save, style):
    pal = get_palette(style)
    N = {}
    auto_row = 0
    for key, spec in nodes.items():
        if isinstance(spec, str):
            d = {"text": spec, "pos": (0, auto_row)}
        elif isinstance(spec, dict):
            d = dict(spec)
            d.setdefault("pos", (0, auto_row))
        else:
            d = {"text": spec[0], "kind": spec[1] if len(spec) > 1 else "process",
                 "pos": spec[2] if len(spec) > 2 else (0, auto_row)}
        d["kind"] = _KIND_ALIAS.get(d.get("kind", "process"), d.get("kind", "process"))
        N[key] = (d, _Node(d, fontsize, wrap))
        auto_row += 1
    colw = max(n.w for _, n in N.values()) + 1.0
    rowh = max(n.h for _, n in N.values()) + 0.75
    for d, n in N.values():
        n.x, n.y = d["pos"][0] * colw, -d["pos"][1] * rowh
    nodes_ = [n for _, n in N.values()]
    pts = [(n.x - n.w / 2, n.y - n.h / 2) for n in nodes_] + [(n.x + n.w / 2, n.y + n.h / 2) for n in nodes_]
    routes = []
    for e in edges:
        if isinstance(e, dict):
            e = dict(e)
        else:
            e = dict(a=e[0], b=e[1], label=e[2] if len(e) > 2 else None)
        a, b = N[e["a"]][1], N[e["b"]][1]
        via = [(v[0] * colw, -v[1] * rowh) for v in e.get("via", [])]

        def side(n, target):
            dx, dy = target[0] - n.x, target[1] - n.y
            if abs(dx) * n.h >= abs(dy) * n.w:
                return (n.x + np.sign(dx) * n.w / 2, n.y), (np.sign(dx), 0)
            return (n.x, n.y + np.sign(dy) * n.h / 2), (0, np.sign(dy))

        if via:
            p0, _ = side(a, via[0]); p1, _ = side(b, via[-1])
            path = [p0] + via + [p1]
            # align the ends with the first/last waypoint
            if abs(via[0][0] - a.x) > abs(via[0][1] - a.y):
                path[0] = (path[0][0], via[0][1])
            else:
                path[0] = (via[0][0], path[0][1])
            if abs(via[-1][0] - b.x) > abs(via[-1][1] - b.y):
                path[-1] = (path[-1][0], via[-1][1])
            else:
                path[-1] = (via[-1][0], path[-1][1])
        else:
            p0, d0 = side(a, (b.x, b.y)); p1, d1 = side(b, (a.x, a.y))
            if abs(a.x - b.x) < 1e-6 or abs(a.y - b.y) < 1e-6:
                path = [p0, p1]
            elif d0[0] != 0:
                xm = (p0[0] + p1[0]) / 2
                path = [p0, (xm, p0[1]), (xm, p1[1]), p1]
            else:
                ym = (p0[1] + p1[1]) / 2
                path = [p0, (p0[0], ym), (p1[0], ym), p1]
        pts += path
        routes.append((e, path))
    P = np.array(pts)
    fig, ax, k, created = inch_canvas(ax, pal, P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(),
                                      title=title, figsize=figsize)
    fs, lw = fontsize * k, 1.8 * max(k, 0.5)
    line_col = pal.tone(0.72)
    for e, path in routes:
        col = e.get("color")
        col = line_col if col is None or pal.outline else {"primary": pal.primary, "secondary": pal.secondary}.get(col, col)
        ls = {"dashed": (0, (5, 3)), "dotted": (0, (1.5, 2.5))}.get(e.get("style"), "-")
        Q = np.array(path)
        ax.plot(Q[:-1, 0], Q[:-1, 1], color=col, lw=lw, ls=ls, solid_joinstyle="round", zorder=1)
        arrow(ax, path[-2], path[-1], col, lw=lw, ms=12 * k, z=1, ls=ls)
        if e.get("label"):
            d = Q[1] - Q[0]
            n_ = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
            m = Q[0] + d / (np.hypot(*d) or 1) * 0.22 + (n_ if n_[1] > 0 or abs(n_[0]) > 0.5 else -n_) * 0.16
            ax.text(*m, e["label"], fontsize=fs * 0.9, color=pal.muted, ha="center", va="center", zorder=5)
    for _, n in N.values():
        _draw_node(ax, pal, n, lw, fs)
    finish(fig, created, save, tight=False)
    return fig, ax
