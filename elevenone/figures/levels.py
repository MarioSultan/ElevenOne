"""
Energy-level and orbital diagrams:
``energy_levels``, ``hydrogen_levels``, ``orbitals`` (+ ``electron_configuration``).
"""
from __future__ import annotations

import re

import numpy as np
from matplotlib.patches import Rectangle

from ._core import figure, get_palette, new_canvas, set_extent, finish, arrow, mix, text_of

__all__ = ["energy_levels", "hydrogen_levels", "orbitals", "electron_configuration"]


# ============================================================================
# ENERGY LEVELS
# ============================================================================
@figure
def energy_levels(levels, transitions=None, unit="eV", values=True, ylabel="E", color=None,
                  digits=4, title=None, ax=None, figsize=(5.5, 5), save=None, style=None):
    """
    Energy levels and transitions.

    levels      : dict ``{"1s": -13.6, "2s": -3.4}`` or a list of energies. Each value may be a dict with
                  its own style: ``{"E": -3.4, "color": "secondary", "label": "2p", "deg": 3, "electrons": "ud"}``
    transitions : list of ``(source, target)`` or ``(source, target, "label")``.
                  Absorption (up) in the primary colour, emission (down) in the secondary.
    >>> energy_levels({"n=1": -13.6, "n=2": -3.4, "n=3": -1.51},
    ...               [("n=1", "n=3", "hν"), ("n=3", "n=2")])
    """
    pal = get_palette(style)
    color = color or pal.ink
    if not isinstance(levels, dict):
        levels = {f"{i + 1}": v for i, v in enumerate(levels)}
    names = list(levels)
    opts = {k: (v if isinstance(v, dict) else {}) for k, v in levels.items()}
    E = {k: float(np.asarray(getattr(v["E"] if isinstance(v, dict) else v, "value", v["E"] if isinstance(v, dict) else v)))
         for k, v in levels.items()}
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    emin, emax = min(E.values()), max(E.values())
    span = (emax - emin) or 1.0
    wlev = 1.0
    h_in = fig.get_size_inches()[1] * (ax.get_position().height if not created else 0.8)
    min_gap = 15 / 72 / max(h_in, 1e-6) * span * 1.15        # minimum spacing between labels
    last = None
    for k in sorted(names, key=lambda k: E[k]):
        o = opts[k]
        lc = {"primary": pal.primary, "secondary": pal.secondary}.get(o.get("color"), o.get("color")) if (o.get("color") and not pal.outline) else color
        deg = int(o.get("deg", 1))
        if deg > 1:
            wseg = wlev / (deg * 1.5 - 0.5)
            for q_ in range(deg):
                ax.plot([q_ * wseg * 1.5, q_ * wseg * 1.5 + wseg], [E[k]] * 2, color=lc, lw=o.get("lw", 2.6), solid_capstyle="round", zorder=3)
        else:
            ax.plot([0, wlev], [E[k], E[k]], color=lc, lw=o.get("lw", 2.6), solid_capstyle="round", zorder=3)
        for q_, ch in enumerate(o.get("electrons", "")):
            xe = (q_ + 0.5) * wlev / max(len(o["electrons"]), 1)
            arrow(ax, (xe, E[k] - 0.035 * span if ch == "u" else E[k] + 0.035 * span), (xe, E[k] + 0.035 * span if ch == "u" else E[k] - 0.035 * span), pal.deep(pal.secondary, .1), lw=1.8, ms=10, z=5)
        if last is None or E[k] - last >= min_gap:
            ax.text(-0.08, E[k], o.get("label", k), fontsize=11.5, ha="right", va="center", color=pal.ink, zorder=4)
            if values:
                ax.text(wlev + 0.08, E[k], f"{E[k]:.{digits}g} {unit}", fontsize=10, ha="left",
                        va="center", color=pal.muted, zorder=4)
            last = E[k]
    arrow(ax, (-0.95, emin - 0.06 * span), (-0.95, emax + 0.12 * span), pal.hairline, lw=1.3, ms=10, z=1)
    ax.text(-0.95, emax + 0.15 * span, ylabel, fontsize=11, ha="center", va="bottom", color=pal.muted)
    if transitions:
        n = len(transitions)
        xs = np.linspace(0.18, wlev - 0.18, n) if n > 1 else [wlev / 2]
        for x, t in zip(xs, transitions):
            a, b = t[0], t[1]
            lab = t[2] if len(t) > 2 else None
            up = E[b] > E[a]
            col = pal.primary if up else pal.secondary
            arrow(ax, (x, E[a]), (x, E[b]), col, lw=2.4, ms=14, z=6)
            if lab:
                crowded = n > 2
                ax.text(x + (0.075 if crowded else 0.04), (E[a] + E[b]) / 2, lab,
                        fontsize=10 if crowded else 11, ha="center" if crowded else "left",
                        va="center", rotation=90 if crowded else 0,
                        color=pal.deep(col, 0.35), zorder=7,
                        bbox=dict(boxstyle="square,pad=0.12", fc=pal.bg, ec="none"))
    ax.set_xlim(-1.5, wlev + 1.2)
    ax.set_ylim(emin - 0.08 * span, emax + 0.24 * span)
    finish(fig, created, save)
    return fig, ax


@figure
def hydrogen_levels(n_max=6, transitions=None, Z=1, series=False, values=True, title=None, ax=None,
                    figsize=(5.5, 6), save=None, style=None):
    """
    Levels of a hydrogen-like atom, E_n = -13.6 Z² / n² eV.

    transitions : list of ``(n_i, n_f)`` pairs; labelled with the wavelength (nm).
    series      : True draws the Lyman, Balmer and Paschen series towards n=1,2,3.
    >>> hydrogen_levels(5, [(3, 2), (4, 2), (5, 2)])      # Balmer series
    """
    R = 13.605693
    E = lambda n: -R * Z ** 2 / n ** 2
    levels = {f"n={n}": E(n) for n in range(1, n_max + 1)}
    tr = list(transitions or [])
    if series:
        tr = [(n, f) for f in (1, 2, 3) for n in range(f + 1, min(n_max, f + 3) + 1)]
    out = []
    for ni, nf in tr:
        dE = abs(E(ni) - E(nf))
        lam = 1239.84198 / dE
        out.append((f"n={ni}", f"n={nf}", f"{lam:.4g} nm"))
    return energy_levels(levels, out, values=values, digits=4, title=title, ax=ax, figsize=figsize,
                         save=save, style=style)


# ============================================================================
# ELECTRON CONFIGURATION / ORBITAL DIAGRAM
# ============================================================================
_SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se "
            "Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy "
            "Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf "
            "Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og").split()
_ORDER = [(1, "s"), (2, "s"), (2, "p"), (3, "s"), (3, "p"), (4, "s"), (3, "d"), (4, "p"), (5, "s"), (4, "d"),
          (5, "p"), (6, "s"), (4, "f"), (5, "d"), (6, "p"), (7, "s"), (5, "f"), (6, "d"), (7, "p")]
_CAP = {"s": 2, "p": 6, "d": 10, "f": 14}
_EXC = {"Cr": {"4s": 1, "3d": 5}, "Cu": {"4s": 1, "3d": 10}, "Nb": {"5s": 1, "4d": 4}, "Mo": {"5s": 1, "4d": 5},
        "Ru": {"5s": 1, "4d": 7}, "Rh": {"5s": 1, "4d": 8}, "Pd": {"5s": 0, "4d": 10}, "Ag": {"5s": 1, "4d": 10},
        "Pt": {"6s": 1, "5d": 9}, "Au": {"6s": 1, "5d": 10}, "La": {"6s": 2, "5d": 1, "4f": 0},
        "Gd": {"6s": 2, "4f": 7, "5d": 1}}


def _config_dict(spec) -> dict:
    """Z, symbol or string '1s2 2s2 2p4' -> {(n, l): electrons} in energy order."""
    if isinstance(spec, str) and re.search(r"\d[spdf]\d", spec):
        cfg = {}
        for n, l, e in re.findall(r"(\d)([spdf])(\d+)", spec):
            cfg[(int(n), l)] = int(e)
        for (n, l), e in cfg.items():
            if e > _CAP[l]:
                raise ValueError(f"{n}{l} holds at most {_CAP[l]} electrons.")
        return dict(sorted(cfg.items(), key=lambda kv: _ORDER.index(kv[0])))
    if isinstance(spec, str):
        if spec not in _SYMBOLS:
            raise ValueError(f"Elemento desconocido: {spec!r}")
        Z = _SYMBOLS.index(spec) + 1
        sym = spec
    else:
        Z = int(spec)
        sym = _SYMBOLS[Z - 1]
    left, cfg = Z, {}
    for nl in _ORDER:
        if left <= 0:
            break
        e = min(_CAP[nl[1]], left)
        cfg[nl] = e
        left -= e
    for key, e in _EXC.get(sym, {}).items():
        cfg[(int(key[0]), key[1])] = e
    return {k: v for k, v in cfg.items() if v > 0}


def electron_configuration(spec) -> str:
    """Electron configuration: ``electron_configuration("Fe") -> '1s² 2s² ... 3d⁶'``."""
    sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    return " ".join(f"{n}{l}{str(e).translate(sup)}" for (n, l), e in _config_dict(spec).items())


@figure
def orbitals(spec, valence_only=False, title=None, ax=None, figsize=None, save=None, style=None):
    """
    Orbital diagram (boxes with spin arrows, Hund's rule).

    spec : atomic number, symbol ("O", "Fe") or configuration ("1s2 2s2 2p4"); or EXPLICIT, a
           dict ``{"1s": ["ud"], "2s": ["ud"], "2p": ["ud", "u", "u"]}`` with one string per box
           ("u" = ↑, "d" = ↓, "ud" = ↑↓, "" = empty)
    valence_only : valence shell only (highest n + incomplete d/f subshells)

    >>> orbitals("N");  orbitals("1s2 2s2 2p6 3s1")
    """
    pal = get_palette(style)
    if isinstance(spec, (dict, list, tuple)):
        items = list(spec.items()) if isinstance(spec, dict) else list(spec)
        rows = []
        for label, boxes in items:
            boxes = list(boxes)
            rows.append((label, [1 if ("u" in str(b).lower() or "↑" in str(b)) else 0 for b in boxes],
                         [1 if ("d" in str(b).lower() or "↓" in str(b)) else 0 for b in boxes]))
    else:
        cfg = _config_dict(spec)
        if valence_only:
            nmax = max(n for n, _ in cfg)
            cfg = {k: v for k, v in cfg.items() if k[0] == nmax or (k[1] in "df" and v < _CAP[k[1]])}
        rows = []
        for (n, l), e in cfg.items():
            nb = _CAP[l] // 2
            rows.append((f"{n}{l}", [1 if i < min(e, nb) else 0 for i in range(nb)],
                         [1 if i < max(0, e - nb) else 0 for i in range(nb)]))
    maxbox = max(len(r[1]) for r in rows)
    bw, bh, gap = 0.62, 0.62, 0.06
    width = maxbox * (bw + gap) + 1.2
    height = len(rows) * 1.0 + 0.5
    if figsize is None:
        figsize = (max(3.2, width * 0.9), max(2.2, height * 0.85))
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    for r, (label, ups, downs) in enumerate(rows):
        y = r * 1.0
        nb = len(ups)
        e = sum(ups) + sum(downs)
        ax.text(-0.15, y + bh / 2, label, fontsize=13, fontweight="bold", color=pal.ink, ha="right", va="center")
        for i in range(nb):
            x = i * (bw + gap)
            ax.add_patch(Rectangle((x, y), bw, bh, fc=pal.soft(pal.primary, 0.08), ec=pal.primary,
                                   lw=1.8, joinstyle="round", zorder=2))
            for j, (present, up) in enumerate(((ups[i], True), (downs[i], False))):
                if not present:
                    continue
                xx = x + bw * (0.34 if up else 0.66)
                y0, y1 = (y + 0.12, y + bh - 0.12) if up else (y + bh - 0.12, y + 0.12)
                arrow(ax, (xx, y0), (xx, y1), pal.secondary if up else pal.deep(pal.secondary, 0.25),
                      lw=2.0, ms=11, z=5)
        ax.text(nb * (bw + gap) + 0.05, y + bh / 2, f"{e}" if e else "", fontsize=10, color=pal.muted,
                ha="left", va="center")
    arrow(ax, (-0.95, -0.05), (-0.95, len(rows) - 0.25), pal.hairline, lw=1.3, ms=10, z=1)
    ax.text(-0.95, len(rows) - 0.15, "E", fontsize=11, color=pal.muted, ha="center", va="bottom")
    ax.set_xlim(-1.3, maxbox * (bw + gap) + 0.55)
    ax.set_ylim(-0.25, len(rows) + 0.3)
    ax.set_aspect("equal")
    finish(fig, created, save, tight=False)
    return fig, ax
