"""
Music: ``guitar_chord``, ``fretboard`` and ``circle_of_fifths``
(the keyboard is in ``piano``, the score in ``staff``).

Available tunings: "guitar", "dropd", "bass", "bass5", "ukulele", "mandolin",
"violin", "cello", "banjo" or a list of notes (from the lowest to the highest string):
``tuning=["D2", "A2", "D3", "G3", "A3", "D4"]``.
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import Circle, Rectangle, Wedge, FancyBboxPatch, Ellipse, PathPatch
from matplotlib.path import Path

from ._core import figure, get_palette, new_canvas, finish, mix
from .piano import note_to_midi, chord_notes, scale_notes, _resolve, _pc, _SHARP, _FLAT

__all__ = ["guitar_chord", "fretboard", "circle_of_fifths", "TUNINGS"]

TUNINGS = {
    "guitar": ["E2", "A2", "D3", "G3", "B3", "E4"], "dropd": ["D2", "A2", "D3", "G3", "B3", "E4"],
    "bass": ["E1", "A1", "D2", "G2"], "bass5": ["B0", "E1", "A1", "D2", "G2"],
    "ukulele": ["G4", "C4", "E4", "A4"], "mandolin": ["G3", "D4", "A4", "E5"],
    "violin": ["G3", "D4", "A4", "E5"], "cello": ["C2", "G2", "D3", "A3"],
    "banjo": ["G4", "D3", "G3", "B3", "D4"],
}


def _tuning(t):
    t = TUNINGS[t] if isinstance(t, str) else list(t)
    return [note_to_midi(x) for x in t]


# ============================================================================
# GUITAR CHORD
# ============================================================================
def _parse_frets(frets):
    if isinstance(frets, str):
        toks = re.split(r"[-, ]", frets) if re.search(r"[-, ]", frets) else list(frets)
        frets = toks
    out = []
    for f in frets:
        out.append(None if (f is None or str(f).lower() == "x" or (isinstance(f, int) and f < 0)) else int(f))
    return out


@figure
def guitar_chord(frets, fingers=None, barre=None, name=None, tuning="guitar", n_frets=5,
                 show_notes=False, flats=False, title=None, ax=None, figsize=None, save=None, style=None):
    """
    Chord diagram (lowest string on the left).

    frets   : "x32010" or a list (``None``/"x" = muted string, 0 = open; if any fret is ≥10 use a list)
    fingers : e.g. "x32010" -> fingers 1-4 on each string (optional)
    barre   : ``(fret, first_string, last_string)`` with strings numbered from 1 (the lowest)
    name    : chord name, above the diagram
    show_notes : write the sounding note of each string underneath
    >>> guitar_chord("x32010", fingers="x32010", name="C")
    >>> guitar_chord("133211", barre=(1, 1, 6), name="F")
    """
    pal = get_palette(style)
    tun = _tuning(tuning)
    fr = _parse_frets(frets)
    ns = len(tun)
    if len(fr) != ns:
        raise ValueError(f"There are {ns} strings ({tuning}), but {len(fr)} frets were given.")
    fing = _parse_frets(fingers) if fingers is not None else [None] * ns
    pressed = [f for f in fr if f]
    base = 1
    if pressed and max(pressed) > n_frets:
        base = min(pressed)
    elif barre:
        base = 1
    n_frets = max(n_frets, (max(pressed) - base + 1) if pressed else n_frets)
    figsize = figsize or (0.55 * ns + 1.0, 0.5 * n_frets + 1.6)
    fig, ax, created = new_canvas(ax, figsize, pal, None)
    w = ns - 1
    lw = 1.6
    for i in range(ns):
        ax.plot([i, i], [0, -n_frets], color=pal.ink if pal.outline else pal.tone(0.7), lw=lw, zorder=2)
    for j in range(n_frets + 1):
        thick = (j == 0 and base == 1)
        ax.plot([0, w], [-j, -j], color=pal.ink, lw=5 if thick else lw, zorder=2,
                solid_capstyle="butt" if thick else "round")
    if base > 1:
        ax.text(w + 0.35, -0.5, f"{base}", fontsize=13, color=pal.ink, ha="left", va="center")
    r = 0.30
    for i, f in enumerate(fr):
        if f is None:
            ax.plot([i - .16, i + .16], [.42 - .16, .42 + .16], color=pal.ink, lw=1.8)
            ax.plot([i - .16, i + .16], [.42 + .16, .42 - .16], color=pal.ink, lw=1.8)
        elif f == 0:
            ax.add_patch(Circle((i, 0.42), 0.15, fc="none", ec=pal.ink, lw=1.6, zorder=3))
    if barre:
        bf, s0, s1 = barre
        y = -(bf - base + 0.5)
        ax.add_patch(FancyBboxPatch((s0 - 1 - r, y - r), (s1 - s0) + 2 * r, 2 * r,
                                    boxstyle="round,pad=0,rounding_size=0.3", fc=pal.strong(pal.primary) if not pal.outline else pal.ink,
                                    ec=pal.ink if pal.outline else pal.primary, lw=1.4, zorder=4))
    for i, f in enumerate(fr):
        if f:
            y = -(f - base + 0.5)
            inb = barre and f == barre[0] and barre[1] - 1 <= i <= barre[2] - 1
            if not inb:
                fc = pal.ink if pal.outline else pal.primary
                ax.add_patch(Circle((i, y), r, fc=fc, ec=fc, zorder=5))
            if fing[i]:
                ax.text(i, y, str(fing[i]), fontsize=11, fontweight="bold", ha="center", va="center", zorder=7,
                        color=("#ffffff" if pal.outline else pal.on(pal.primary)))
    if show_notes:
        names = _FLAT if flats else _SHARP
        for i, f in enumerate(fr):
            if f is not None:
                ax.text(i, -n_frets - 0.45, names[(tun[i] + f) % 12], fontsize=11, ha="center", va="center", color=pal.muted)
    if name and not pal.outline:
        ax.text(w / 2, 1.05, name, fontsize=17, fontweight="bold", ha="center", va="bottom", color=pal.ink)
    ax.set_xlim(-0.7, w + 0.9)
    ax.set_ylim(-n_frets - (0.9 if show_notes else 0.3), 1.0 + (0.7 if name and not pal.outline else 0))
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
# FRETBOARD
# ============================================================================
def _spec_pcs(spec, root=None):
    if spec is None:
        return set(), root
    s = _resolve(spec, 24, 107, 4)
    pcs = {n % 12 for n in s}
    if root is None and isinstance(spec, str):
        m = re.match(r"([A-G][#b♯♭]?)", spec.strip())
        if m:
            root = _pc(m.group(1))
    return pcs, root


_DEG = {0: "1", 1: "♭2", 2: "2", 3: "♭3", 4: "3", 5: "4", 6: "♭5", 7: "5", 8: "♭6", 9: "6", 10: "♭7", 11: "7"}


@figure
def fretboard(notes=None, chord=None, scale=None, root=None, tuning="guitar", frets=12, labels="note",
              flats=False, left_handed=False, dots=None, title=None, ax=None, figsize=None, save=None, style=None):
    """
    Fretboard showing the notes of a scale, a chord or a list of notes.

    notes  : "C E G", ["C", "Eb"] (pitch classes: all over the neck) or ["E2", "A3"] (exact)
    chord  : "Am7", scale: "A minor pentatonic"  (the root is highlighted)
    labels : "note" | "degree" (degrees relative to the root) | None
    >>> fretboard(scale="A minor pentatonic")
    >>> fretboard(chord="G7", tuning="ukulele", frets=7)

    **Explicit dots**: ``dots=[(string, fret, label, colour), ...]`` with the string numbered as on the
    guitar (1 = highest-pitched). Fret 0 = open string. Can be combined with scales/chords::

        fretboard(dots=[(6, 3, "1", "secondary"), (5, 2, "3"), (4, 0, "5"), (3, 0), (2, 1), (1, 0)])
    """
    pal = get_palette(style)
    tun = _tuning(tuning)
    ns = len(tun)
    exact = None
    pcs, rt = set(), None
    if notes is not None:
        lst = notes.split() if isinstance(notes, str) else list(notes)
        if all(isinstance(x, (int, np.integer)) or re.fullmatch(r"[A-Ga-g][#b♯♭]?-?\d+", str(x)) for x in lst):
            exact = {note_to_midi(x) for x in lst}
        else:
            pcs |= {_pc(x) for x in lst}
    if chord is not None:
        ns_ = chord_notes(chord, 4)
        pcs |= {n % 12 for n in ns_}
        rt = ns_[0] % 12
    if scale is not None:
        r_, mode_ = scale.split(None, 1)
        pcs |= {n % 12 for n in scale_notes(scale, 48, 83)}
        rt = _pc(r_) if rt is None else rt
    if root is not None:
        rt = _pc(root) if isinstance(root, str) else int(root) % 12
    names = _FLAT if flats else _SHARP
    sx, sy = 0.62, 0.5
    figsize = figsize or (sx * frets + 1.2, sy * ns + 0.9)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    W = frets
    ys = {i: (i if not left_handed else ns - 1 - i) for i in range(ns)}      # 0 = lowest string (bottom)
    for i in range(ns):
        ax.plot([0, W], [ys[i], ys[i]], color=pal.ink if pal.outline else pal.tone(0.65), lw=1.0 + 0.35 * (ns - 1 - i) / max(ns - 1, 1) * 2.2, zorder=1)
    for j in range(frets + 1):
        ax.plot([j, j], [0, ns - 1], color=pal.ink, lw=4.5 if j == 0 else 1.3, zorder=1,
                solid_capstyle="butt" if j == 0 else "round")
    mid = (ns - 1) / 2
    for j in (3, 5, 7, 9, 15, 17, 19, 21):
        if j <= frets:
            ax.scatter(j - 0.5, -0.75, s=28, color=pal.muted, zorder=1)
    if 12 <= frets:
        for dy in (-0.2, 0.2):
            ax.scatter(11.5 + 0 * dy, -0.75 + dy * 0, s=0)
        ax.scatter([11.5 - 0.17, 11.5 + 0.17], [-0.75, -0.75], s=28, color=pal.muted, zorder=1)
    for j in range(1, frets + 1):
        ax.text(j - 0.5, -1.35, str(j) if j in (1, 3, 5, 7, 9, 12, 15, 17, 19, 21, 24) else "", fontsize=9,
                color=pal.muted, ha="center", va="center")
    rad = 0.21
    for i, m in enumerate(tun):
        for f in range(0, frets + 1):
            n = m + f
            hit = (n in exact) if exact is not None and not pcs else \
                  ((n % 12 in pcs) or (exact is not None and n in exact))
            if not hit:
                continue
            isroot = rt is not None and n % 12 == rt
            x = f - 0.5 if f > 0 else -0.42
            col = pal.secondary if isroot else pal.primary
            fc = pal.ink if (pal.outline and isroot) else pal.strong(col)
            ax.add_patch(Circle((x, ys[i]), rad, fc=fc, ec=pal.ink if pal.outline else col, lw=1.4, zorder=4))
            if labels:
                if labels == "degree" and rt is not None:
                    t = _DEG[(n - rt) % 12]
                else:
                    t = names[n % 12]
                ax.text(x, ys[i], t, fontsize=8.5, ha="center", va="center_baseline", zorder=6,
                        color=("#ffffff" if (pal.outline and isroot) else pal.ink if pal.outline else pal.on(col)),
                        fontweight="bold")
    for d_ in (dots or []):
        st_, fr_ = int(d_[0]), int(d_[1])
        lab_ = d_[2] if len(d_) > 2 else None
        col_ = d_[3] if len(d_) > 3 else "primary"
        col_ = {"primary": pal.primary, "secondary": pal.secondary, "ink": pal.ink}.get(col_, col_)
        i_ = ns - st_
        if not 0 <= i_ < ns:
            raise ValueError(f"String {st_} out of range (1..{ns}).")
        x_ = fr_ - 0.5 if fr_ > 0 else -0.42
        fc_ = pal.strong(col_)
        ax.add_patch(Circle((x_, ys[i_]), rad, fc=fc_ if not pal.outline else pal.ink, ec=pal.ink if pal.outline else col_, lw=1.4, zorder=5))
        if lab_ is not None:
            ax.text(x_, ys[i_], str(lab_), fontsize=8.5, ha="center", va="center_baseline", zorder=6, fontweight="bold",
                    color="#ffffff" if pal.outline else pal.on(col_))
    ax.set_xlim(-0.95, W + 0.4)
    ax.set_ylim(-1.7, ns - 0.1)
    ax.set_aspect("equal")
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
# CIRCLE OF FIFTHS
# ============================================================================
_MAJ = ["C", "G", "D", "A", "E", "B", "F♯", "D♭", "A♭", "E♭", "B♭", "F"]
_MIN = ["Am", "Em", "Bm", "F♯m", "C♯m", "G♯m", "D♯m", "B♭m", "Fm", "Cm", "Gm", "Dm"]
_SIG = ["0", "1♯", "2♯", "3♯", "4♯", "5♯", "6♯/6♭", "5♭", "4♭", "3♭", "2♭", "1♭"]


@figure
def circle_of_fifths(key="C", signatures=True, title=None, ax=None, figsize=(5.5, 5.5), save=None, style=None):
    """
    Circle of fifths. ``key`` (major, e.g. "D", "Bb") is highlighted together with its
    relative minor; its neighbours (V and IV) are marked with a softer tone.
    """
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    k = key.replace("b", "♭").replace("#", "♯")
    if k not in _MAJ:
        alt = {"G♭": "F♯", "C♯": "D♭", "G♯": "A♭", "D♯": "E♭", "A♯": "B♭"}
        k = alt.get(k, k)
    if k not in _MAJ:
        raise ValueError(f"Key not found: {key!r}")
    ik = _MAJ.index(k)
    for i in range(12):
        a0 = 90 - 30 * i - 15
        for r0, r1, lab, fs in ((2.0, 3.0, _MAJ[i], 15), (1.2, 2.0, _MIN[i], 12)):
            d = (i - ik) % 12
            main = d == 0
            nb = d in (1, 11)
            fc = (pal.strong(pal.primary) if main else pal.soft(pal.secondary, 0.35) if nb else pal.bg)
            if pal.outline:
                fc = pal.bg
            ax.add_patch(Wedge((0, 0), r1, a0, a0 + 30, width=r1 - r0, fc=fc, ec=pal.ink if pal.outline else pal.tone(0.5),
                               lw=1.3, zorder=2, hatch="////" if (pal.outline and main) else ("..." if pal.outline and nb else None)))
            t = np.radians(a0 + 15)
            rm = (r0 + r1) / 2
            ax.text(rm * np.cos(t), rm * np.sin(t), lab, fontsize=fs, ha="center", va="center", zorder=5,
                    color=pal.on(fc) if not pal.outline else pal.ink, fontweight="bold" if main else "normal",
                    bbox=dict(boxstyle="round,pad=0.15", fc=pal.bg, ec="none") if pal.outline and (main or nb) else None)
        if signatures:
            t = np.radians(90 - 30 * i)
            ax.text(1.0 * np.cos(t), 1.0 * np.sin(t), _SIG[i], fontsize=9, ha="center", va="center", color=pal.muted)
    ax.set_xlim(-3.2, 3.2)
    ax.set_ylim(-3.2, 3.2)
    finish(fig, created, save)
    return fig, ax
