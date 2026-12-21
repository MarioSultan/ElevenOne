"""
Piano keyboard: ``piano``.

>>> piano("C4", octaves=2, chord="Cmaj7")
>>> piano("A3", "A5", scale="A minor")
>>> piano(notes={"Root": ["C4"], "Third": ["E4"], "Fifth": ["G4"]})
>>> piano(notes=["C4", "E4", "G4"], labels="highlighted")
>>> piano(pressed="C4 E4 G4 Bb4")          # EXACT keys (automatic range)
>>> piano(key_numbers=[40, 44, 47])        # 88-key numbering (A0 = 1)
>>> piano("C4", octaves=2, chord="Cmaj7", outline=True)   # outline only

``notes`` / ``chord`` / ``scale`` accept: notes with octave ("C4", "F#3"), notes without
octave ("C", "Bb": on every octave), MIDI numbers, chords ("Dm7", "G7", "Csus4")
and scales ("D dorian", "C major", "A minor pentatonic").
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

from ._core import figure, get_palette, inch_canvas, finish, mix, luminance

__all__ = ["piano", "note_to_midi", "chord_notes", "scale_notes"]

_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_SHARP = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
_FLAT = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
_WHITE_PCS = [0, 2, 4, 5, 7, 9, 11]

_CHORDS = {
    "": [0, 4, 7], "maj": [0, 4, 7], "M": [0, 4, 7], "m": [0, 3, 7], "min": [0, 3, 7], "-": [0, 3, 7],
    "dim": [0, 3, 6], "aug": [0, 4, 8], "+": [0, 4, 8], "5": [0, 7],
    "sus2": [0, 2, 7], "sus4": [0, 5, 7], "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9],
    "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "M7": [0, 4, 7, 11], "m7": [0, 3, 7, 10],
    "min7": [0, 3, 7, 10], "dim7": [0, 3, 6, 9], "m7b5": [0, 3, 6, 10], "mmaj7": [0, 3, 7, 11],
    "9": [0, 4, 7, 10, 14], "maj9": [0, 4, 7, 11, 14], "m9": [0, 3, 7, 10, 14], "add9": [0, 4, 7, 14],
    "7sus4": [0, 5, 7, 10],
}
_SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11], "ionian": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10], "natural minor": [0, 2, 3, 5, 7, 8, 10], "aeolian": [0, 2, 3, 5, 7, 8, 10],
    "harmonic minor": [0, 2, 3, 5, 7, 8, 11], "melodic minor": [0, 2, 3, 5, 7, 9, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10], "phrygian": [0, 1, 3, 5, 7, 8, 10], "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10], "locrian": [0, 1, 3, 5, 6, 8, 10],
    "major pentatonic": [0, 2, 4, 7, 9], "pentatonic": [0, 2, 4, 7, 9], "minor pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10], "whole tone": [0, 2, 4, 6, 8, 10], "chromatic": list(range(12)),
}
_ES = {}   # (English names only)


def _pc(name: str) -> int:
    m = re.fullmatch(r"([A-Ga-g])([#b♯♭]?)", name.strip())
    if not m:
        raise ValueError(f"Invalid note: {name!r}")
    v = _PC[m.group(1).upper()]
    return (v + (1 if m.group(2) in ("#", "♯") else -1 if m.group(2) in ("b", "♭") else 0)) % 12


def note_to_midi(note) -> int:
    """'C4' -> 60 (middle C). Accepts sharps/flats and MIDI integers."""
    if isinstance(note, (int, np.integer)):
        return int(note)
    m = re.fullmatch(r"([A-Ga-g][#b♯♭]?)(-?\d+)", note.strip())
    if not m:
        raise ValueError(f"Invalid note: {note!r} (e.g. 'C4', 'F#3')")
    root = m.group(1)
    v = _PC[root[0].upper()] + (1 if root[1:] in ("#", "♯") else -1 if root[1:] in ("b", "♭") else 0)
    return 12 * (int(m.group(2)) + 1) + v


def chord_notes(name: str, octave: int = 4) -> list:
    """MIDI notes of a chord ('Cmaj7', 'F#m', 'Bb7') with the root in ``octave``."""
    m = re.fullmatch(r"([A-G][#b♯♭]?)(.*)", name.strip())
    if not m or m.group(2) not in _CHORDS:
        raise ValueError(f"Unrecognised chord: {name!r}. Qualities: {sorted(set(_CHORDS))}")
    root = 12 * (octave + 1) + _pc(m.group(1))
    return [root + i for i in _CHORDS[m.group(2)]]


def scale_notes(name: str, lo: int, hi: int) -> list:
    """MIDI notes of a scale ('D dorian') within [lo, hi]."""
    parts = name.strip().split(None, 1)
    if len(parts) != 2:
        raise ValueError("Scale: '<tonic> <mode>', e.g. 'C major'.")
    mode = parts[1].lower()
    mode = " ".join(_ES.get(w, w) for w in mode.split())
    if mode not in _SCALES:
        raise ValueError(f"Unknown scale: {parts[1]!r}. Available: {sorted(_SCALES)}")
    root = _pc(parts[0])
    pcs = {(root + i) % 12 for i in _SCALES[mode]}
    return [n for n in range(lo, hi + 1) if n % 12 in pcs]


def _resolve(spec, lo, hi, default_oct):
    """spec -> set of MIDI notes within the range."""
    out = set()
    if spec is None:
        return out
    if isinstance(spec, (int, np.integer)):
        return {int(spec)}
    if isinstance(spec, str):
        s = spec.strip()
        if " " in s and not re.fullmatch(r"[A-G][#b♯♭]?\d+", s):
            return set(scale_notes(s, lo, hi))
        if re.fullmatch(r"[A-Ga-g][#b♯♭]?-?\d+", s):
            return {note_to_midi(s)}
        if re.fullmatch(r"[A-G][#b♯♭]?", s):
            pc = _pc(s)
            return {n for n in range(lo, hi + 1) if n % 12 == pc}
        ns = chord_notes(s, default_oct)
        while min(ns) < lo:
            ns = [n + 12 for n in ns]
        while min(ns) - 12 >= lo:
            ns = [n - 12 for n in ns]
        return set(ns)
    for item in spec:
        out |= _resolve(item, lo, hi, default_oct)
    return out


def _key_patch(x, y, w, h, r, fc, ec, lw, z, hatch=None):
    """Key with rounded bottom corners."""
    k = 0.5522847 * r
    verts = [(x, y + h), (x, y + r), (x, y + r - k), (x + r - k, y), (x + r, y),
             (x + w - r, y), (x + w - r + k, y), (x + w, y + r - k), (x + w, y + r),
             (x + w, y + h), (x, y + h)]
    codes = [Path.MOVETO, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), fc=fc, ec=ec, lw=lw, zorder=z, joinstyle="round", hatch=hatch)


def _exact(spec) -> list:
    """Exact keys: 'C4 E4 G4', ['C4', 60], 64 ..."""
    if spec is None:
        return []
    if isinstance(spec, (int, np.integer)):
        return [int(spec)]
    if isinstance(spec, str):
        return [note_to_midi(t) for t in spec.replace(",", " ").split()]
    out = []
    for it in spec:
        out += _exact(it)
    return out


@figure
def piano(start=None, end=None, octaves=2, notes=None, chord=None, scale=None, pressed=None,
          key_numbers=None, labels="auto", flats=False, key_width=0.38, legend=True, key_colors=None, key_labels=None,
          title=None, ax=None, figsize=None, save=None, style=None):
    """
    Piano keyboard.

    start, end : first and last note (``end`` defaults to ``start`` + ``octaves`` octaves).
                 If ``start`` is omitted and ``pressed``/``key_numbers`` is given, the range fits itself.
    pressed    : EXACT keys to press: ``"C4 E4 G4"``, ``["C4", "Eb4", 67]`` (MIDI) or a
                 dict ``{"left hand": "C3 G3", "right hand": "E4 C5"}`` (one colour per group).
    key_numbers: same, using 88-key numbering (1 = A0, 40 = middle C).
    notes      : list/dict of notes; without octave ("C") they are marked on EVERY octave.
    chord      : chord to highlight ("Cmaj7"); ``scale``: scale to highlight ("D dorian").
    key_colors : dict ``{"C4": "secondary", "E4": "#e63946"}`` custom colour per key (also highlights it)
    key_labels : dict ``{"C4": "1", "E4": "3", 67: "5"}`` custom text per key (e.g. fingering)
    labels     : "auto" | None | "c" (only C) | "white" | "all" | "highlighted"
    flats      : use flats (E♭) instead of sharps (D♯)
    outline    : (all figures) outline only; pressed keys are hatched.
    """
    pal = get_palette(style)
    ex = {}
    if isinstance(pressed, dict):
        ex = {g: set(_exact(v)) for g, v in pressed.items()}
    elif pressed is not None:
        ex = {"": set(_exact(pressed))}
    if key_numbers is not None:
        kn = {int(k) + 20 for k in np.atleast_1d(key_numbers)}
        ex[""] = ex.get("", set()) | kn
    allex = set().union(*ex.values()) if ex else set()

    if start is None:
        if allex:
            lo, hi = (min(allex) // 12) * 12, (max(allex) // 12) * 12 + 11
        else:
            lo, hi = 60, 60 + 12 * octaves
    else:
        lo = note_to_midi(start)
        hi = note_to_midi(end) if end is not None else lo + 12 * octaves
    if hi <= lo:
        raise ValueError("'end' debe ser posterior a 'start'.")
    for n in allex:
        if not lo <= n <= hi:
            raise ValueError(f"Key {n} (MIDI) is outside the drawn range [{lo}, {hi}].")
    d_oct = lo // 12 - 1

    groups = {}
    if isinstance(notes, dict):
        for g, spec in notes.items():
            groups[g] = _resolve(spec, lo, hi, d_oct)
    else:
        sel = _resolve(notes, lo, hi, d_oct) | (set(chord_notes(chord, d_oct)) if chord else set()) \
            | (set(scale_notes(scale, lo, hi)) if scale else set())
        if chord and not (notes or scale):
            ns = chord_notes(chord, d_oct)
            while min(ns) < lo:
                ns = [n + 12 for n in ns]
            while min(ns) - 12 >= lo:
                ns = [n - 12 for n in ns]
            sel = set(ns)
        if sel:
            groups[chord or scale or ("Notes" if notes else "")] = sel
    for g, v in ex.items():
        groups[g] = groups.get(g, set()) | v
    cols = pal.series(max(len(groups), 1))
    key_group = {}
    for (g, v), c in zip(groups.items(), cols):
        for n in v:
            key_group.setdefault(n, (g, c))

    custom_col = {}
    for kk, cc in (key_colors or {}).items():
        mm = note_to_midi(kk)
        custom_col[mm] = {"primary": pal.primary, "secondary": pal.secondary, "ink": pal.ink}.get(cc, cc)
        if mm not in key_group:
            key_group[mm] = ("", custom_col[mm])
        else:
            key_group[mm] = (key_group[mm][0], custom_col[mm])
    klabels = {note_to_midi(kk): v for kk, v in (key_labels or {}).items()}
    if labels == "auto":
        labels = "highlighted" if (key_group or klabels) else "c"

    ww, wh = key_width, key_width * 4.6
    bw, bh = ww * 0.60, wh * 0.62
    white = [n for n in range(lo, hi + 1) if n % 12 in _WHITE_PCS]
    black = [n for n in range(lo, hi + 1) if n % 12 not in _WHITE_PCS]
    xw = {n: i * ww for i, n in enumerate(white)}
    names = _FLAT if flats else _SHARP

    legend_items = [(g, c) for (g, _), c in zip(groups.items(), cols) if g] \
        if (legend and groups and not pal.outline) else []
    foot = 0.42 if legend_items else 0.0
    total_w = len(white) * ww
    fig, ax, k, created = inch_canvas(ax, pal, 0, total_w, -foot - (0.0 if pal.outline else 0.32), wh + 0.02,
                                      title=title, figsize=figsize, min_size=(2.0, 1.0))
    lw = 1.1 * k
    fs = max(6.5, 0.30 * ww * 72) * k
    matplotlib_hatch = __import__("matplotlib").rcParams
    matplotlib_hatch["hatch.linewidth"] = 0.9

    def label_for(n, black_key):
        if n in klabels:
            return str(klabels[n])
        if labels is None:
            return None
        nm = names[n % 12]
        octv = n // 12 - 1
        if labels == "c":
            return f"C{octv}" if n % 12 == 0 else None
        if labels == "white":
            return (f"{nm}" + (str(octv) if n % 12 == 0 else "")) if not black_key else None
        if labels == "all":
            return nm + (str(octv) if n % 12 == 0 else "")
        if labels == "highlighted":
            return nm if n in key_group else None
        raise ValueError("labels: 'auto', None, 'c', 'white', 'all' o 'highlighted'.")

    gap = 0.012
    dark = luminance(pal.bg) < 0.5
    white_fc = mix(pal.bg, pal.ink, 0.88) if dark else pal.bg
    black_fc = pal.ink if pal.outline else (mix(pal.bg, "#000000", 0.6) if dark else mix(pal.ink, pal.bg, 0.06))
    hatch = "////" if pal.outline else None
    for n in white:
        x = xw[n]
        g = key_group.get(n)
        fc = mix(pal.bg, g[1], 0.82) if (g and not pal.outline) else white_fc
        ec = pal.ink if pal.outline else (pal.deep(g[1], 0.2) if g else pal.tone(0.30))
        ax.add_patch(_key_patch(x + gap, 0, ww - 2 * gap, wh, 0.045 * ww / 0.34, fc, ec,
                                lw * (1.5 if (g and pal.outline) else 1), 2, hatch if g else None))
        t = label_for(n, False)
        if t:
            ax.text(x + ww / 2, 0.10 * wh, t, fontsize=fs, ha="center", va="center",
                    color=(pal.ink if pal.outline else pal.on(fc) if g else pal.muted), zorder=6,
                    fontweight="bold" if g else "normal",
                    bbox=dict(boxstyle="square,pad=0.1", fc=pal.bg, ec="none") if (g and pal.outline) else None)
    for n in black:
        left = n - 1
        while left % 12 not in _WHITE_PCS:
            left -= 1
        if left not in xw:
            continue
        cx = xw[left] + ww
        g = key_group.get(n)
        if pal.outline:
            fc = pal.bg if g else black_fc
            ec = pal.ink
        else:
            fc = g[1] if g else black_fc
            ec = pal.deep(g[1], 0.35) if g else mix(pal.bg, pal.ink, 0.30) if not dark else black_fc
        ax.add_patch(_key_patch(cx - bw / 2, wh - bh, bw, bh, 0.04 * ww / 0.34, fc, ec,
                                lw * (1.5 if (g and pal.outline) else 1), 4, hatch if g else None))
        t = label_for(n, True)
        if t:
            ax.text(cx, wh - bh + 0.14 * bh, t, fontsize=fs * 0.85, ha="center", va="center",
                    color=pal.on(fc) if not pal.outline else pal.ink, zorder=7,
                    fontweight="bold" if g else "normal",
                    bbox=dict(boxstyle="square,pad=0.1", fc=pal.bg, ec="none") if (g and pal.outline) else None)
    if legend_items:
        x, y = 0.0, -0.30
        for g, c in legend_items:
            ax.add_patch(Rectangle((x, y - 0.075), 0.15, 0.15, fc=c, ec="none", zorder=3))
            ax.text(x + 0.22, y, g, fontsize=fs * 1.15, va="center", ha="left", color=pal.ink, zorder=5)
            x += 0.22 + 0.095 * len(g) * (fs * 1.15 / 10) + 0.35
    finish(fig, created, save, tight=False)
    return fig, ax
