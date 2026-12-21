"""
Professional music staff: ``staff``.

Notes (each element of ``notes``):

* ``"C4"`` quarter · ``"F#3:h"`` half · ``"Bb4:e"`` eighth (the duration is *sticky*: the following
  notes inherit it) · ``"G4:q."`` dotted · ``"r:q"`` rest · ``"C4~"`` tied to the next one
* chord: ``["C4", "E4", "G4"]`` or ``"C4+E4+G4:h"``
* ``"|"`` forces a bar line
* ``dict`` for everything else:
  ``{"pitch": "A4", "dur": "q", "dyn": "mf", "chord": "Am7", "lyric": "la", "accent": True,
  "staccato": True, "fermata": True, "tie": True, "color": "secondary", "text": "dolce"}``

Durations: ``w`` whole, ``h`` half, ``q`` quarter, ``e`` eighth, ``s`` sixteenth (``.`` = dot).

>>> staff(["C4:q", "D4", "E4", "F4", "G4:h", "G4"], key="G", time="4/4", tempo="♩ = 96")
>>> staff(staves=[dict(clef="treble", notes=[["C5", "E5", "G5"], "r"]),
...               dict(clef="bass", notes=["C3:h", "G2:h"])], time="4/4")       # piano system
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import Polygon, Circle, Ellipse, Rectangle, PathPatch
from matplotlib.path import Path
import matplotlib.pyplot as plt

from ._core import figure, get_palette, finish, apply_rc
from .sketch import _spline

__all__ = ["staff"]

_DUR = {"w": 4.0, "h": 2.0, "q": 1.0, "e": 0.5, "s": 0.25, "1": 4.0, "2": 2.0, "4": 1.0, "8": 0.5, "16": 0.25}
_LET = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
_KEYS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7, "F": -1, "Bb": -2, "Eb": -3,
         "Ab": -4, "Db": -5, "Gb": -6, "Cb": -7, "Am": 0, "Em": 1, "Bm": 2, "F#m": 3, "C#m": 4, "G#m": 5,
         "D#m": 6, "Dm": -1, "Gm": -2, "Cm": -3, "Fm": -4, "Bbm": -5, "Ebm": -6}
_REF = {"treble": 4 * 7 + _LET["E"], "bass": 2 * 7 + _LET["G"]}
_SHARP_POS = [8, 5, 9, 6, 3, 7, 4]       # F C G D A E B (in half-spaces from the bottom line, treble clef)
_FLAT_POS = [4, 7, 3, 6, 2, 5, 1]        # B E A D G C F

TREBLE = [(0.03, 1.02, 0.035), (-0.20, 1.28, 0.06), (-0.58, 1.08, 0.10), (-0.74, 0.45, 0.13), (-0.45, -0.18, 0.145),
          (0.22, -0.34, 0.155), (0.84, 0.22, 0.155), (0.93, 1.02, 0.135), (0.62, 1.80, 0.11), (0.05, 2.42, 0.08),
          (-0.48, 3.10, 0.07), (-0.62, 3.85, 0.085), (-0.38, 4.65, 0.105), (0.00, 5.35, 0.10), (0.30, 5.62, 0.06),
          (0.52, 5.25, 0.09), (0.50, 4.45, 0.125), (0.20, 3.70, 0.125), (0.07, 2.85, 0.105), (0.13, 1.80, 0.10),
          (0.19, 0.60, 0.10), (0.20, -0.55, 0.11), (0.12, -1.25, 0.125), (-0.14, -1.62, 0.14), (-0.46, -1.45, 0.14),
          (-0.47, -1.10, 0.10)]
BASS = [(-0.28, 3.12, 0.22), (0.0, 3.62, 0.19), (0.55, 3.88, 0.15), (1.10, 3.62, 0.125), (1.32, 2.95, 0.115),
        (1.22, 2.1, 0.10), (0.88, 1.3, 0.08), (0.40, 0.70, 0.06), (-0.10, 0.28, 0.04), (-0.55, 0.02, 0.02)]


# ---------------------------------------------------------------------------
def _stroke(ctrl, widths, n=26):
    C = _spline(np.asarray(ctrl, float), n)
    idx = np.linspace(0, len(ctrl) - 1, len(C))
    W = np.interp(idx, np.arange(len(ctrl)), widths)
    d = np.gradient(C, axis=0)
    d /= (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-12)
    nrm = np.c_[-d[:, 1], d[:, 0]]
    return np.vstack([C + nrm * W[:, None], (C - nrm * W[:, None])[::-1]])


def _diatonic(note):
    m = re.fullmatch(r"([A-Ga-g])(##|bb|[#b♯♭n♮]?)(-?\d+)", note.strip())
    if not m:
        raise ValueError(f"Invalid note: {note!r} (e.g. 'C4', 'F#3', 'Bb5')")
    acc = {"": None, "#": "♯", "♯": "♯", "b": "♭", "♭": "♭", "n": "♮", "♮": "♮", "##": "♯♯", "bb": "♭♭"}[m.group(2)]
    return int(m.group(3)) * 7 + _LET[m.group(1).upper()], acc


class _Ev:
    def __init__(self):
        self.kind = "note"; self.pitches = []; self.dn = []; self.acc = []; self.beats = 1.0; self.dot = 0
        self.t = 0.0; self.tie = False; self.opts = {}; self.bar = False
        self.dur = "q"


def _parse(notes, last="q"):
    evs = []
    for it in notes:
        if it == "|":
            evs.append("|")
            continue
        e = _Ev()
        opts = {}
        if isinstance(it, dict):
            opts = dict(it)
            pitch = opts.pop("pitch", None)
            dur = opts.pop("dur", None)
            e.tie = bool(opts.pop("tie", False))
            it = pitch if pitch is not None else "r"
            tail = f":{dur}" if dur else ""
        else:
            tail = ""
        if isinstance(it, (list, tuple)):
            parts = []
            for p in it:
                if ":" in str(p):
                    p, d = str(p).split(":", 1)
                    tail = tail or f":{d}"
                parts.append(str(p))
            body = "+".join(parts)
        else:
            body = str(it)
        if ":" in body:
            body, d = body.split(":", 1)
            tail = f":{d}"
        if body.endswith("~"):
            e.tie = True
            body = body[:-1]
        if tail.endswith("~"):
            e.tie = True
            tail = tail[:-1]
        d = tail[1:] if tail else last
        dots = len(d) - len(d.rstrip("."))
        code = d.rstrip(".")
        if code not in _DUR:
            raise ValueError(f"Invalid duration: {d!r} (w, h, q, e, s; '.' = dot)")
        last = code + "." * dots if False else code
        e.dur, e.dot = code, dots
        e.beats = _DUR[code] * (1.5 if dots == 1 else 1.75 if dots == 2 else 1.0)
        if body.lower() in ("r", "rest", ""):
            e.kind = "rest"
        else:
            for p in body.split("+"):
                dn, acc = _diatonic(p)
                e.pitches.append(p); e.dn.append(dn); e.acc.append(acc)
        e.opts = opts
        evs.append(e)
    return evs


def _col(pal, c):
    if c is None or pal.outline:
        return pal.ink
    return {"ink": pal.ink, "primary": pal.deep(pal.primary, .2), "secondary": pal.secondary, "muted": pal.muted}.get(c, c)


# ---------------------------------------------------------------------------
@figure
def staff(notes=None, clef="treble", key=0, time=None, staves=None, tempo=None, slurs=None, size=0.2,
          beam_group=None, title=None, ax=None, figsize=None, save=None, style=None):
    """
    Music staff (see the module documentation for the ``notes`` syntax).

    clef   : "treble" | "bass"           key : accidentals (+3 = 3 sharps) or "D", "Bb", "Em"...
    time   : "4/4", "3/4", "6/8"...      tempo : text above the first bar, e.g. "♩ = 96"
    staves : list of ``dict(clef=..., notes=[...])`` for several staves (brace and joined bar lines)
    slurs  : list of ``(i, j)`` with event indices (0-based) to join with a slur
    size   : size of one staff space in inches (scales the whole score)
    """
    pal = get_palette(style)
    apply_rc()
    ink = pal.ink
    if staves is None:
        staves = [dict(clef=clef, notes=notes or [])]
    if isinstance(key, str):
        key = _KEYS[key]
    num, den = (4, 4) if not time or time == "C" else map(int, time.split("/"))
    mlen = num * 4.0 / den
    bg_ = beam_group or (1.5 if (den == 8 and num % 3 == 0) else 1.0)

    # ---- parsing and timing --------------------------------------------------
    S = []
    for st in staves:
        evs = _parse(st["notes"])
        t = 0.0
        out = []
        for e in evs:
            if e == "|":
                t = np.ceil(t / mlen - 1e-9) * mlen
                continue
            e.t = t
            t += e.beats
            out.append(e)
        S.append(dict(clef=st.get("clef", "treble"), evs=out, total=t))
    total_t = max(s["total"] for s in S)
    onsets = sorted({round(e.t, 6) for s in S for e in s["evs"]})
    if not onsets:
        raise ValueError("There are no notes to draw.")
    # ---- header ----------------------------------------------------------------
    nk = abs(key)
    x_clef = 0.4
    x_key = 4.1 if any(st.get("clef", clef) == "bass" for st in staves) else 3.3
    x_time = x_key + (nk * 1.05 + 0.5 if nk else 0.0)
    x0 = x_time + (2.3 if time else 0.4) + 0.9
    # ---- x positions -------------------------------------------------------------
    def has_acc(t):
        return any(abs(e.t - t) < 1e-6 and any(a for a in e.acc) for s in S for e in s["evs"])

    xs = {}
    x = x0
    for i, tt in enumerate(onsets):
        xs[tt] = x
        dt = (onsets[i + 1] - tt) if i + 1 < len(onsets) else min(max(e.beats for s in S for e in s["evs"] if abs(e.t - tt) < 1e-6), 2.0)
        gap = 1.35 + 1.25 * dt ** 0.55
        if i + 1 < len(onsets):
            nxt = onsets[i + 1]
            if has_acc(nxt):
                gap += 0.9
            if abs((nxt / mlen) - round(nxt / mlen)) < 1e-6:
                gap += 0.9
        x += gap
    x_end = x + 0.2
    # bar lines
    bars = []
    m = 1
    while m * mlen < total_t - 1e-6:
        tt = m * mlen
        nxt = min((o for o in onsets if o >= tt - 1e-6), default=None)
        if nxt is not None:
            bars.append(xs[nxt] - 1.1)
        m += 1
    # ---- canvas ------------------------------------------------------------------
    ystep = 10.5
    y_offs = [-ystep * k for k in range(len(S))]
    ytop = 9.2 if (tempo or any(e.opts.get("chord") or e.opts.get("text") for s in S for e in s["evs"])) else 8.4
    has_lyr = any(e.opts.get("lyric") for s in S for e in s["evs"])
    ybot = y_offs[-1] - (6.2 if has_lyr else 4.4)
    brace = len(S) > 1
    xl = -1.8 if brace else -0.4
    W, H = x_end - xl + 0.8, ytop - ybot
    if ax is None:
        fig = plt.figure(figsize=figsize or (W * size, H * size), dpi=200)
        ax = fig.add_axes([0, 0, 1, 1])
        created = True
    else:
        fig, created = ax.get_figure(), False
    fig.patch.set_facecolor(pal.bg); ax.set_facecolor(pal.bg); ax.set_axis_off()
    ax.set_xlim(xl - 0.2, x_end + 0.6); ax.set_ylim(ybot, ytop); ax.set_aspect("equal")
    ax.apply_aspect()
    sp = abs(ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]) * 72 / fig.dpi     # points per space
    lw_line = max(0.6, 0.09 * sp)

    def poly(P, color=None, z=4, fc=None):
        ax.add_patch(Polygon(P, closed=True, fc=fc or color or ink, ec="none", zorder=z))

    def stem_rect(x, y0, y1, color, z=3, w=0.11):
        poly([[x - w / 2, y0], [x + w / 2, y0], [x + w / 2, y1], [x - w / 2, y1]], color, z)

    # ---- staves ----------------------------------------------------------------
    for si, s in enumerate(S):
        yo = y_offs[si]
        for k in range(5):
            ax.plot([0, x_end], [yo + k, yo + k], color=ink, lw=lw_line, zorder=1, solid_capstyle="butt")
        ax.plot([0, 0], [yo, yo + 4], color=ink, lw=lw_line * 1.6, zorder=1)
        # clef
        if s["clef"] == "treble":
            P = np.array(TREBLE)
            poly(_stroke(P[:, :2], P[:, 2]) * 1.0 + [x_clef + 0.8, yo], z=5)
            ax.add_patch(Circle((-0.47 + x_clef + 0.8, yo - 1.08), 0.16, fc=ink, ec="none", zorder=5))
        elif s["clef"] == "bass":
            P = np.array(BASS)
            poly(_stroke(P[:, :2], P[:, 2]) + [x_clef + 0.9, yo], z=5)
            ax.add_patch(Circle((-0.33 + x_clef + 0.9, yo + 3.0), 0.29, fc=ink, ec="none", zorder=5))
            for yy in (3.5, 2.5):
                ax.add_patch(Circle((1.75 + x_clef + 0.9, yo + yy), 0.17, fc=ink, ec="none", zorder=5))
        else:
            raise ValueError("clef: 'treble' o 'bass'")
        # key signature
        if nk:
            pos = (_SHARP_POS if key > 0 else _FLAT_POS)[:nk]
            shift = 0 if s["clef"] == "treble" else -2
            for i, p_ in enumerate(pos):
                ax.text(x_key + i * 1.05, yo + (p_ + shift) * 0.5 + (0.0 if key > 0 else 0.25), "♯" if key > 0 else "♭",
                        fontsize=3.5 * sp, ha="center", va="center", color=ink, zorder=5)
        if time:
            xt = x_time + 1.1
            if time == "C":
                ax.text(xt, yo + 2, "C", fontsize=4.6 * sp, fontweight="bold", ha="center", va="center", color=ink, zorder=5)
            else:
                for txt, yy in ((str(num), 3.0), (str(den), 1.0)):
                    ax.text(xt, yo + yy, txt, fontsize=2.55 * sp, fontweight="bold", ha="center", va="center", color=ink, zorder=5)
    # bar lines and final bar
    for xb in bars:
        for si in range(len(S)):
            pass
        ax.plot([xb, xb], [y_offs[-1], 4], color=ink, lw=lw_line * 1.2, zorder=1) if not brace else \
            ax.plot([xb, xb], [y_offs[-1], 4], color=ink, lw=lw_line * 1.2, zorder=1)
    ax.plot([x_end - 0.45, x_end - 0.45], [y_offs[-1], 4], color=ink, lw=lw_line * 1.2, zorder=1)
    poly([[x_end - 0.22, y_offs[-1]], [x_end - 0.02, y_offs[-1]], [x_end - 0.02, 4], [x_end - 0.22, 4]], z=2)
    if brace:
        ax.plot([0, 0], [y_offs[-1], 4], color=ink, lw=lw_line * 1.6, zorder=1)
        h0, h1 = 4.0, y_offs[-1]
        u = np.array([0.0, 0.05, 0.14, 0.26, 0.38, 0.46, 0.5])
        xo = np.array([0.55, 0.15, -0.30, -0.52, -0.46, -0.52, -1.10])
        wd = np.array([0.05, 0.12, 0.2, 0.24, 0.18, 0.1, 0.03])
        Ct = np.c_[xo, h0 + (h1 - h0) * u]
        Cb = np.c_[xo[::-1][1:], h0 + (h1 - h0) * (1 - u[::-1][1:])]
        C = np.vstack([Ct, Cb]); Wd = np.r_[wd, wd[::-1][1:]]
        poly(_stroke(C, Wd, 20) + [-0.55, 0], z=5)

    # ---- notes ------------------------------------------------------------------------
    HW = 0.66          # half the width of a notehead
    for si, s in enumerate(S):
        yo = y_offs[si]
        ref = _REF[s["clef"]]
        evs = s["evs"]
        for e in evs:
            e.x = xs[round(e.t, 6)]
            e.y = [(dn - ref) * 0.5 + yo for dn in e.dn]
            col = _col(pal, e.opts.get("color"))
            e.col = col
            if e.kind == "note":
                ys = [v - yo for v in e.y]
                ext_lo, ext_hi = min(ys), max(ys)
                e.up = (2 - ext_lo) > (ext_hi - 2) if e.opts.get("stem") is None else e.opts["stem"] == "up"
        # group beamed eighths
        groups, cur = [], []
        for e in evs:
            ok = e.kind == "note" and e.dur in ("e", "s") and e.dot == 0
            if ok and cur and int(e.t / bg_ + 1e-9) == int(cur[0].t / bg_ + 1e-9) and abs(e.t - (cur[-1].t + cur[-1].beats)) < 1e-6:
                cur.append(e)
            else:
                if len(cur) > 1:
                    groups.append(cur)
                cur = [e] if ok else []
        if len(cur) > 1:
            groups.append(cur)
        beamed = {id(e) for g in groups for e in g}
        for g in groups:
            mean = np.mean([(np.mean(e.y) - yo) for e in g])
            up = mean < 2.0
            for e in g:
                e.up = up
        # heads, stems, etc.
        for e in evs:
            col = e.col
            x = e.x
            if e.kind == "rest":
                _rest(ax, e, x, yo, col, poly)
                continue
            order = np.argsort(e.y)
            offs = {}
            last = None
            seq = order if e.up else order[::-1]
            for k in seq:
                offs[k] = 0.0
                if last is not None and abs(e.y[k] - e.y[last]) < 0.75 and offs[last] == 0.0:
                    offs[k] = (2 * HW - 0.14) * (1 if e.up else -1)
                last = k
            e.hx = x
            for k in range(len(e.y)):
                xh, yh = x + offs[k], e.y[k]
                _head(ax, xh, yh, e.dur, col, pal)
                # ledger lines
                rel = yh - yo
                if rel > 4.01:
                    for ly in range(5, int(np.floor(rel + 0.01)) + 1):
                        ax.plot([xh - 1.0, xh + 1.0], [yo + ly, yo + ly], color=ink, lw=lw_line * 1.3, zorder=2, solid_capstyle="butt")
                if rel < -0.01:
                    for ly in range(-1, int(np.ceil(rel - 0.01)) - 1, -1):
                        ax.plot([xh - 1.0, xh + 1.0], [yo + ly, yo + ly], color=ink, lw=lw_line * 1.3, zorder=2, solid_capstyle="butt")
                # dots
                for d_ in range(e.dot):
                    yd = yh + (0.5 if abs((rel) - round(rel)) < 0.01 and 0 <= round(rel) <= 4 and round(rel) == rel else 0)
                    ax.add_patch(Circle((xh + HW + 0.55 + 0.45 * d_, yd), 0.17, fc=col, ec="none", zorder=4))
            # accidentals
            accs = sorted([(e.y[k], e.acc[k]) for k in range(len(e.y)) if e.acc[k]], reverse=True)
            cols_used = []
            for yy, sym in accs:
                c_ = 0
                while any(abs(yy - py) < 1.6 and cc == c_ for py, cc in cols_used):
                    c_ += 1
                cols_used.append((yy, c_))
                ax.text(x - HW - 0.55 - 0.95 * c_ - (0.3 if offs and e.up is False and any(abs(v) > 0 for v in offs.values()) else 0.0), yy + (0.12 if "♭" in sym else 0.0),
                        sym, fontsize=3.5 * sp, ha="center", va="center", color=col, zorder=5)
            # stem
            if e.dur != "w":
                ylo, yhi = min(e.y), max(e.y)
                L = 3.5
                if e.up:
                    xs_ = x + HW - 0.05
                    end = max(yhi + L, yo + 2.0)
                    e.stem = (xs_, ylo, end)
                else:
                    xs_ = x - HW + 0.05
                    end = min(ylo - L, yo + 2.0)
                    e.stem = (xs_, yhi, end)
            # articulations
            if e.opts.get("staccato") or e.opts.get("accent"):
                side = -1 if e.up else 1
                ypos = (min(e.y) - 0.9) if e.up else (max(e.y) + 0.9)
                if e.opts.get("staccato"):
                    ax.add_patch(Circle((x, ypos), 0.15, fc=col, ec="none", zorder=4))
                if e.opts.get("accent"):
                    ax.text(x, ypos + (-0.25 if e.opts.get("staccato") and e.up else 0.25 if e.opts.get("staccato") else 0), ">", fontsize=2.6 * sp, ha="center", va="center", color=col, zorder=4)
            if e.opts.get("fermata"):
                xa = np.linspace(-0.9, 0.9, 30)
                ax.plot(x + xa, yo + 5.4 + 0.75 * np.sqrt(np.maximum(1 - (xa / 0.9) ** 2, 0)), color=col, lw=lw_line * 1.8, zorder=4)
                ax.add_patch(Circle((x, yo + 5.5), 0.17, fc=col, ec="none", zorder=4))
        # beams / flags
        for g in groups:
            up = g[0].up
            xsl = [e.stem[0] for e in g]
            ends = [(max(e.y) + 3.4) if up else (min(e.y) - 3.4) for e in g]
            m = np.polyfit(xsl, ends, 1)[0] if len(g) > 1 else 0
            m = float(np.clip(m, -0.22, 0.22))
            b0 = np.mean(ends) - m * np.mean(xsl)
            line = lambda xx: b0 + m * xx
            # minimum stem length
            need = max((max(e.y) + 2.7 - line(e.stem[0])) if up else (line(e.stem[0]) - (min(e.y) - 2.7)) for e in g)
            if need > 0:
                b0 += need if up else -need
            th = 0.52
            for e in g:
                xs_, y0_, _ = e.stem
                e.stem = (xs_, y0_, line(xs_))
            xa, xb = xsl[0] - 0.055, xsl[-1] + 0.055
            sgn = -1 if up else 1
            poly([[xa, line(xa)], [xb, line(xb)], [xb, line(xb) + sgn * th], [xa, line(xa) + sgn * th]], g[0].col, 3)
            # second beam (sixteenths)
            i = 0
            while i < len(g):
                if g[i].dur == "s":
                    j = i
                    while j + 1 < len(g) and g[j + 1].dur == "s":
                        j += 1
                    if j > i:
                        xa2, xb2 = xsl[i] - 0.055, xsl[j] + 0.055
                    else:
                        xa2, xb2 = (xsl[i] - 0.9, xsl[i] + 0.055) if i == len(g) - 1 else (xsl[i] - 0.055, xsl[i] + 0.9)
                    off = sgn * 0.84
                    poly([[xa2, line(xa2) + off], [xb2, line(xb2) + off], [xb2, line(xb2) + off + sgn * 0.4], [xa2, line(xa2) + off + sgn * 0.4]], g[0].col, 3)
                    i = j + 1
                else:
                    i += 1
        for e in evs:
            if e.kind != "note" or e.dur == "w":
                continue
            xs_, y0_, y1_ = e.stem
            if e.dur in ("w",):
                continue
            stem_rect(xs_, y0_, y1_, e.col)
            if e.dur in ("e", "s") and id(e) not in beamed:
                for k in range(1 if e.dur == "e" else 2):
                    _flag(ax, xs_, y1_ + (-1 if e.up else 1) * 0.0 + (-1 if e.up else 1) * (-0.0) + (-k * 0.85 if e.up else k * 0.85), e.up, e.col, poly)
        # ties
        for i, e in enumerate(evs[:-1]):
            if e.tie and e.kind == "note":
                nx = evs[i + 1]
                for k, p in enumerate(e.pitches):
                    if p in nx.pitches:
                        k2 = nx.pitches.index(p)
                        _tie(ax, e.x + HW * 0.9, nx.x - HW * 0.9, e.y[k], not e.up, e.col, 0.5)
        # slurs
        for (i, j) in (slurs or []):
            if 0 <= i < len(evs) and 0 <= j < len(evs):
                a, b = evs[i], evs[j]
                if a.kind == b.kind == "note":
                    up_ = not a.up
                    ya = (min(a.y) - 1.0) if not up_ else (max(a.y) + 1.0)
                    yb = (min(b.y) - 1.0) if not up_ else (max(b.y) + 1.0)
                    _slur(ax, a.x, b.x, ya, yb, up_, ink)
        # texts
        for e in evs:
            if e.opts.get("dyn"):
                ax.text(e.x, yo - 3.0, e.opts["dyn"], fontsize=3.0 * sp, fontstyle="italic", fontweight="bold",
                        family="DejaVu Serif", ha="center", va="center", color=ink, zorder=5)
            if e.opts.get("chord"):
                ax.text(e.x, yo + 7.0, e.opts["chord"], fontsize=2.6 * sp, ha="center", va="center", color=ink, zorder=5, fontweight="bold")
            if e.opts.get("text"):
                ax.text(e.x, yo + 6.2, e.opts["text"], fontsize=2.4 * sp, fontstyle="italic", ha="center", va="center", color=ink, zorder=5)
            if e.opts.get("lyric"):
                ax.text(e.x, yo - (5.2 if any(x_.opts.get("dyn") for x_ in evs) else 4.2), e.opts["lyric"], fontsize=2.6 * sp,
                        ha="center", va="center", color=ink, zorder=5)
    if tempo:
        ax.text(x0 - 0.5, y_offs[0] + 7.9, tempo, fontsize=2.5 * sp, fontweight="bold", ha="left", va="center", color=ink, zorder=5)
    if title and not pal.outline:
        ax.text(0, ytop - 0.4, title, fontsize=4 * sp, fontweight="bold", ha="left", va="top", color=ink)
    finish(fig, created, save, tight=False)
    return fig, ax


# ---------------------------------------------------------------------------
def _head(ax, x, y, dur, col, pal):
    ang = 20
    if dur == "w":
        ax.add_patch(Ellipse((x, y), 1.78, 1.0, fc=col, ec="none", zorder=4))
        ax.add_patch(Ellipse((x, y), 0.72, 0.98, angle=-50, fc=pal.bg, ec="none", zorder=5))
    elif dur == "h":
        ax.add_patch(Ellipse((x, y), 1.38, 0.96, angle=ang, fc=col, ec="none", zorder=4))
        ax.add_patch(Ellipse((x, y), 1.05, 0.46, angle=ang + 28, fc=pal.bg, ec="none", zorder=5))
    else:
        ax.add_patch(Ellipse((x, y), 1.38, 0.96, angle=ang, fc=col, ec="none", zorder=4))


def _flag(ax, x, y, up, col, poly):
    v = np.array([[0, 0], [0.16, -0.55], [0.95, -0.9], [1.0, -2.35], [0.92, -2.7], [0.80, -1.5],
                  [0.45, -1.0], [0.0, -0.95]])
    path = Path([(0, 0), (0.55, -0.25), (1.55, -1.05), (0.98, -2.55), (1.05, -1.55), (0.62, -0.9), (0.0, -0.95), (0, 0)],
                [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY])
    verts = path.vertices.copy()
    verts[:, 1] *= 1 if up else -1
    verts[:, 0] += x - 0.055
    verts[:, 1] += y
    ax.add_patch(PathPatch(Path(verts, path.codes), fc=col, ec="none", zorder=3))


def _rest(ax, e, x, yo, col, poly):
    d = e.dur
    if d == "w":
        poly([[x - 0.7, yo + 3.0], [x + 0.7, yo + 3.0], [x + 0.7, yo + 2.5], [x - 0.7, yo + 2.5]], col)
    elif d == "h":
        poly([[x - 0.7, yo + 2.0], [x + 0.7, yo + 2.0], [x + 0.7, yo + 2.5], [x - 0.7, yo + 2.5]], col)
    elif d == "q":
        ctrl = [(0.28, 3.25), (-0.22, 2.7), (0.30, 2.05), (-0.22, 1.45), (0.12, 1.12), (0.34, 0.80), (0.02, 0.55)]
        wd = [0.07, 0.17, 0.20, 0.17, 0.12, 0.09, 0.06]
        poly(_stroke(ctrl, wd, 18) + [x, yo], col)
    else:
        n = 1 if d == "e" else 2
        for k in range(n):
            by = 2.75 - k * 1.0
            ax.add_patch(Circle((x - 0.25 + k * 0.17, yo + by), 0.2, fc=col, ec="none", zorder=4))
        ctrl = [(x + 0.30, yo + 3.0), (x + 0.0, yo + 2.7), (x - 0.30 + (n - 1) * 0.17, yo + 2.0 - (n - 1) * 1.0 + 1.0 - 0.8)]
        ax.plot([x + 0.32, x - 0.30 + 0.17 * (n - 1) * 0 - 0.1 * (n - 1)], [yo + 3.0, yo + 1.0 - (n - 1) * 1.0], color=col, lw=2.0, zorder=4, solid_capstyle="round")
    for d_ in range(e.dot):
        ax.add_patch(Circle((x + 0.9 + 0.45 * d_, yo + 2.5), 0.16, fc=col, ec="none", zorder=4))


def _lens(ax, x0, x1, y0, y1, up, col, h, z=4):
    t = np.linspace(0, 1, 40)
    sgn = 1 if up else -1
    xx = x0 + (x1 - x0) * t
    base = y0 + (y1 - y0) * t
    top = base + sgn * h * 4 * t * (1 - t)
    bot = base + sgn * (h * 0.38) * 4 * t * (1 - t)
    P = np.vstack([np.c_[xx, top], np.c_[xx[::-1], bot[::-1]]])
    ax.add_patch(Polygon(P, closed=True, fc=col, ec="none", zorder=z))


def _tie(ax, x0, x1, y, up, col, h):
    _lens(ax, x0, x1, y + (0.55 if up else -0.55), y + (0.55 if up else -0.55), up, col, h)


def _slur(ax, x0, x1, y0, y1, up, col):
    _lens(ax, x0, x1, y0, y1, up, col, 0.9 + 0.05 * (x1 - x0))
