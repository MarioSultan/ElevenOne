"""
2D molecules: ``molecule`` (+ the ``Molecule`` class and ``list_molecules``).

Three ways to describe a molecule:

1. Name / formula from the built-in library (no dependencies)::

       molecule("benzene");  molecule("H2O");  molecule("aspirin")

2. SMILES (requires ``pip install rdkit``)::

       molecule("CC(=O)Oc1ccccc1C(=O)O")

3. Your own builder, for anything else::

       m = Molecule("ethanol")
       c = m.chain(["C", "C", "O"])
       m.attach(c[1], "O", order=2)         # automatic angle
       molecule(m)

Two drawing modes: ``mode="skeletal"`` (lines, atoms coloured with the active scheme)
and ``mode="ball"`` (ball-and-stick).
"""
from __future__ import annotations

import re
import unicodedata
from collections import deque

import numpy as np
from matplotlib.patches import Circle, Polygon

from ._core import figure, get_palette, inch_canvas, finish

__all__ = ["molecule", "Molecule", "list_molecules"]

_VALENCE = {"H": 1, "B": 3, "C": 4, "N": 3, "O": 2, "F": 1, "Si": 4, "P": 3, "S": 2,
            "Cl": 1, "Br": 1, "I": 1, "Se": 2}
_VAL_PLUS_CHARGE = {"N", "P", "O", "S", "Se", "F", "Cl", "Br", "I"}      # valence = base + charge
_BALL_R = {"H": 0.19, "C": 0.28}


# ============================================================================
# MODEL
# ============================================================================
class Molecule:
    """Molecular graph with 2D coordinates (bond length = 1)."""

    def __init__(self, name: str = None, formula: str = None):
        self.name = name
        self.formula_text = formula      # formula to display (otherwise computed in Hill order)
        self.atoms: list[dict] = []
        self.bonds: list[list] = []

    # ---- construction -------------------------------------------------
    def add(self, symbol, x=0.0, y=0.0, charge=0, h=None, show=False, bond_to=None, order=1,
            label=None, color=None, lone=0):
        """Add an atom. ``label`` replaces the symbol (mathtext allowed), ``color`` forces its colour
        ("primary", "secondary", "ink", "muted" or any colour), ``lone`` draws lone electron pairs."""
        self.atoms.append({"sym": symbol, "x": float(x), "y": float(y), "charge": int(charge),
                           "h": h, "show": show, "label": label, "color": color, "lone": int(lone)})
        i = len(self.atoms) - 1
        if bond_to is not None:
            self.bond(bond_to, i, order)
        return i

    def bond(self, i, j, order=1, style=None, color=None):
        """Bond i–j. ``style``: None | "wedge" (towards viewer) | "dash" (away) | "wavy" | "bold"."""
        self.bonds.append([i, j, order, style, color])
        return self

    def neighbors(self, i):
        return [(b[1] if b[0] == i else b[0], b[2]) for b in self.bonds if i in b[:2]]

    def _pos(self, i):
        a = self.atoms[i]
        return np.array([a["x"], a["y"]])

    def _bond_angles(self, i):
        p = self._pos(i)
        return [np.degrees(np.arctan2(*(self._pos(j) - p)[::-1])) % 360 for j, _ in self.neighbors(i)]

    def free_angle(self, i):
        """Most open direction (degrees) around atom ``i``."""
        angs = sorted(self._bond_angles(i))
        if not angs:
            return 0.0
        if len(angs) == 1:
            return (angs[0] + 120) % 360
        gaps = [((angs[(k + 1) % len(angs)] - angs[k]) % 360 or 360, angs[k]) for k in range(len(angs))]
        g, a0 = max(gaps)
        return (a0 + g / 2) % 360

    def attach(self, i, symbol, angle=None, order=1, charge=0, length=1.0, h=None, show=False):
        """Add an atom bonded to ``i`` (automatic angle if not given)."""
        ang = np.radians(self.free_angle(i) if angle is None else angle)
        p = self._pos(i) + length * np.array([np.cos(ang), np.sin(ang)])
        return self.add(symbol, p[0], p[1], charge=charge, h=h, show=show, bond_to=i, order=order)

    def chain(self, symbols, orders=None, start=(0.0, 0.0), first_angle=30.0, length=1.0):
        """Zigzag chain (120° angles). Returns the indices."""
        orders = orders or [1] * (len(symbols) - 1)
        idx, p = [], np.array(start, float)
        for k, s in enumerate(symbols):
            idx.append(self.add(s, p[0], p[1], bond_to=idx[-1] if idx else None,
                                order=orders[k - 1] if k else 1))
            a = np.radians(first_angle if k % 2 == 0 else -first_angle)
            p = p + length * np.array([np.cos(a), np.sin(a)])
        return idx

    def ring(self, n, symbols=None, orders=None, center=(0.0, 0.0), start_angle=90.0, length=1.0):
        """Regular ring of ``n`` atoms. Returns the indices."""
        symbols = symbols or ["C"] * n
        orders = orders or [1] * n
        R = length / (2 * np.sin(np.pi / n))
        idx = []
        for k in range(n):
            t = np.radians(start_angle + 360.0 * k / n)
            idx.append(self.add(symbols[k], center[0] + R * np.cos(t), center[1] + R * np.sin(t)))
        for k in range(n):
            self.bond(idx[k], idx[(k + 1) % n], orders[k])
        return idx

    # ---- queries ----------------------------------------------------
    def implicit_h(self, i) -> int:
        a = self.atoms[i]
        if a["h"] is not None:
            return int(a["h"])
        base = _VALENCE.get(a["sym"])
        if base is None:
            return 0
        if a["sym"] in _VAL_PLUS_CHARGE:
            val = base + a["charge"]
        elif a["sym"] == "C":
            val = base - abs(a["charge"])
        else:
            val = base
        used = sum(o for _, o in self.neighbors(i))
        return max(0, int(round(val - used)))

    def formula(self, mathtext=True) -> str:
        if self.formula_text:
            return self.formula_text
        cnt = {}
        for i, a in enumerate(self.atoms):
            cnt[a["sym"]] = cnt.get(a["sym"], 0) + 1
            cnt["H"] = cnt.get("H", 0) + self.implicit_h(i)
        cnt = {k: v for k, v in cnt.items() if v}
        if "C" in cnt:
            order = ["C"] + (["H"] if "H" in cnt else []) + sorted(k for k in cnt if k not in ("C", "H"))
        else:
            order = sorted(cnt)
        out = ""
        for k in order:
            v = cnt[k]
            out += k + ("" if v == 1 else (f"$_{{{v}}}$" if mathtext else str(v)))
        q = sum(a["charge"] for a in self.atoms)
        if q:
            mag = "" if abs(q) == 1 else str(abs(q))
            out += (f"$^{{{mag}{'+' if q > 0 else '−'}}}$" if mathtext else f"({mag}{'+' if q > 0 else '-'})")
        return out

    def with_hydrogens(self, length=0.78):
        """Copy with implicit hydrogens converted into explicit atoms."""
        m = Molecule(self.name)
        m.atoms = [dict(a) for a in self.atoms]
        m.bonds = [list(b) for b in self.bonds]
        for i in range(len(self.atoms)):
            n = self.implicit_h(i)
            m.atoms[i]["h"] = 0
            for _ in range(n):
                if m.atoms[i]["sym"] == "H":
                    break
                m.attach(i, "H", length=length, h=0)
        return m

    # ---- alternative constructors -----------------------------------
    @classmethod
    def from_smiles(cls, smiles: str, name: str = None):
        try:
            from rdkit import Chem
            from rdkit.Chem import rdDepictor
        except ImportError as e:
            raise ImportError("To use SMILES install RDKit:  pip install rdkit\n"
                              "(or use a name from the library / the Molecule builder)") from e
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Invalid SMILES: {smiles!r}")
        try:
            rdDepictor.SetPreferCoordGen(True)
        except Exception:
            pass
        rdDepictor.Compute2DCoords(mol)
        Chem.Kekulize(mol, clearAromaticFlags=True)
        conf = mol.GetConformer()
        pos = np.array([[conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y] for i in range(mol.GetNumAtoms())])
        bl = [np.hypot(*(pos[b.GetBeginAtomIdx()] - pos[b.GetEndAtomIdx()])) for b in mol.GetBonds()]
        s = 1.0 / (np.mean(bl) if bl else 1.0)
        m = cls(name or smiles)
        for a in mol.GetAtoms():
            p = pos[a.GetIdx()] * s
            m.add(a.GetSymbol(), p[0], p[1], charge=a.GetFormalCharge(), h=a.GetTotalNumHs())
        for b in mol.GetBonds():
            m.bond(b.GetBeginAtomIdx(), b.GetEndAtomIdx(), b.GetBondTypeAsDouble())
        return m

    @classmethod
    def from_explicit(cls, atoms, bonds=(), name=None):
        """
        Hand-written molecule (coordinates in bond-length units; y pointing up).

        atoms : list ``[("C", 0, 0), ("O", 1, 0.5, {"label": "OH", "color": "secondary", "lone": 2})]``
                or a dict with identifiers ``{"c1": ("C", 0, 0), "o1": ("O", 1, 0.5)}``
        bonds : ``[(0, 1), (0, 2, 2), ("c1", "o1", 1, "wedge")]`` (order and style optional; the
                ends may be indices or identifiers)
        Atom options: label, color, charge, h (number of implicit H), show, lone.
        """
        m = cls(name)
        ids = {}
        items = list(atoms.items()) if isinstance(atoms, dict) else list(enumerate(atoms))
        for key, a in items:
            if isinstance(a, dict):
                a = dict(a)
                sym = a.pop("sym"); x = a.pop("x", 0); y = a.pop("y", 0)
                opts = a
            else:
                sym, x, y = a[0], a[1], a[2]
                opts = dict(a[3]) if len(a) > 3 else {}
            ids[key] = m.add(sym, x, y, **opts)
        for b in bonds:
            if isinstance(b, dict):
                b = dict(b)
                i, j = b.pop("a"), b.pop("b")
                m.bond(ids.get(i, i), ids.get(j, j), b.get("order", 1), b.get("style"), b.get("color"))
            else:
                i, j = ids.get(b[0], b[0]), ids.get(b[1], b[1])
                m.bond(i, j, b[2] if len(b) > 2 else 1, b[3] if len(b) > 3 else None, b[4] if len(b) > 4 else None)
        return m

    @classmethod
    def from_dict(cls, d: dict):
        """``{"atoms": [("C", x, y), ...], "bonds": [(i, j, order), ...]}``"""
        m = cls(d.get("name"))
        for a in d["atoms"]:
            m.add(*a) if not isinstance(a, dict) else m.add(a["sym"], a.get("x", 0), a.get("y", 0),
                                                           a.get("charge", 0))
        for b in d["bonds"]:
            m.bond(b[0], b[1], b[2] if len(b) > 2 else 1)
        return m

    def __repr__(self):
        return f"Molecule({self.name!r}, {len(self.atoms)} atoms, {len(self.bonds)} bonds)"


# ============================================================================
# BUILT-IN LIBRARY
# ============================================================================
_LIB: dict = {}


def _reg(*names):
    def deco(fn):
        for n in names:
            _LIB[_norm(n)] = fn
        return fn
    return deco


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s if c.isalnum())


def _bent(m, center, sym="H", half=52.25, down=True, length=1.0, order=1):
    base = -90 if down else 90
    for sgn in (-1, 1):
        m.attach(center, sym, angle=base + sgn * half, length=length, order=order)


@_reg("water", "h2o")
def _water():
    m = Molecule("water"); o = m.add("O", show=True)
    _bent(m, o, "H", 52.25, length=0.95); return m


@_reg("hydrogen sulfide", "h2s")
def _h2s():
    m = Molecule("H2S"); s = m.add("S"); _bent(m, s, "H", 46.0, length=1.2); return m


@_reg("carbon dioxide", "co2")
def _co2():
    m = Molecule("CO2"); c = m.add("C", 0, 0)
    m.attach(c, "O", 0, order=2, length=1.16); m.attach(c, "O", 180, order=2, length=1.16); return m


@_reg("carbon monoxide", "co")
def _co():
    m = Molecule("CO", "CO"); c = m.add("C", show=True); m.attach(c, "O", 0, order=3, length=1.1); return m


@_reg("sulfur dioxide", "so2")
def _so2():
    m = Molecule("SO2"); s = m.add("S"); _bent(m, s, "O", 59.5, down=True, length=1.2, order=2); return m


@_reg("ozone", "o3")
def _o3():
    m = Molecule("O3"); c = m.add("O", 0, 0, charge=1)
    m.attach(c, "O", -30, order=2, length=1.1); m.attach(c, "O", -150, order=1, charge=-1, length=1.1); return m


@_reg("ammonia", "nh3")
def _nh3():
    m = Molecule("NH3"); n = m.add("N")
    for a in (90, 210, 330):
        m.attach(n, "H", a, length=0.95)
    return m


@_reg("methane", "ch4")
def _ch4():
    m = Molecule("methane"); c = m.add("C")
    for a in (0, 90, 180, 270):
        m.attach(c, "H", a, length=0.9)
    return m


@_reg("hydrogen", "h2")
def _h2():
    m = Molecule("H2"); a = m.add("H"); m.attach(a, "H", 0, length=0.8); return m


@_reg("oxygen", "o2")
def _o2():
    m = Molecule("O2"); a = m.add("O"); m.attach(a, "O", 0, order=2, length=1.1); return m


@_reg("nitrogen", "n2")
def _n2():
    m = Molecule("N2"); a = m.add("N"); m.attach(a, "N", 0, order=3, length=1.1); return m


@_reg("hydrogen chloride", "hcl")
def _hcl():
    m = Molecule("HCl", "HCl"); a = m.add("H"); m.attach(a, "Cl", 0, length=1.2); return m


@_reg("hydrogen peroxide", "h2o2")
def _h2o2():
    m = Molecule("H2O2"); m.chain(["H", "O", "O", "H"]); return m


@_reg("hydrogen cyanide", "hcn")
def _hcn():
    m = Molecule("HCN", "HCN"); h = m.add("H"); c = m.attach(h, "C", 0, length=1.06)
    m.attach(c, "N", 0, order=3, length=1.16); return m


@_reg("sodium chloride", "nacl")
def _nacl():
    m = Molecule("NaCl", "NaCl"); m.add("Na", 0, 0, charge=1); m.add("Cl", 1.7, 0, charge=-1); return m


@_reg("ethane", "c2h6")
def _ethane():
    m = Molecule("ethane"); c = m.chain(["C", "C"], first_angle=0)
    for i in c:
        m.atoms[i]["show"] = True
    return m


@_reg("ethylene", "ethene", "c2h4")
def _ethene():
    m = Molecule("ethylene"); c = m.chain(["C", "C"], orders=[2], first_angle=0)
    for i in c:
        m.atoms[i]["show"] = True
    return m


@_reg("acetylene", "ethyne", "c2h2")
def _ethyne():
    m = Molecule("acetylene"); a = m.add("C", 0, 0, show=True); b = m.attach(a, "C", 0, order=3, length=1.2)
    m.atoms[b]["show"] = True; return m


@_reg("propane", "c3h8")
def _propane():
    m = Molecule("propane"); m.chain(["C", "C", "C"]); return m


@_reg("butane", "c4h10")
def _butane():
    m = Molecule("butane"); m.chain(["C"] * 4); return m


@_reg("methanol", "ch3oh")
def _methanol():
    m = Molecule("methanol"); c = m.add("C", show=True); m.attach(c, "O", 0); return m


@_reg("ethanol", "c2h5oh")
def _ethanol():
    m = Molecule("ethanol"); m.chain(["C", "C", "O"]); return m


@_reg("formaldehyde", "ch2o")
def _formaldehyde():
    m = Molecule("formaldehyde"); c = m.add("C", show=True); m.attach(c, "O", 0, order=2); return m


@_reg("acetic acid", "ch3cooh")
def _acetic():
    m = Molecule("acetic acid"); c = m.chain(["C", "C", "O"]); m.attach(c[1], "O", order=2); return m


@_reg("acetone", "propanone", "c3h6o")
def _acetone():
    m = Molecule("acetone"); c = m.chain(["C", "C", "C"]); m.attach(c[1], "O", order=2); return m


@_reg("urea", "ch4n2o")
def _urea():
    m = Molecule("urea"); c = m.add("C"); m.attach(c, "O", 90, order=2)
    m.attach(c, "N", 210); m.attach(c, "N", 330); return m


@_reg("glycine", "c2h5no2")
def _glycine():
    m = Molecule("glycine"); c = m.chain(["N", "C", "C", "O"]); m.attach(c[2], "O", order=2); return m


@_reg("benzene", "c6h6")
def _benzene():
    m = Molecule("benzene"); m.ring(6, orders=[2, 1, 2, 1, 2, 1]); return m


@_reg("cyclohexane", "c6h12")
def _cyclohexane():
    m = Molecule("cyclohexane"); m.ring(6); return m


@_reg("pyridine", "c5h5n")
def _pyridine():
    m = Molecule("pyridine"); m.ring(6, symbols=["N"] + ["C"] * 5, orders=[2, 1, 2, 1, 2, 1]); return m


@_reg("toluene", "c7h8")
def _toluene():
    m = Molecule("toluene"); r = m.ring(6, orders=[2, 1, 2, 1, 2, 1]); m.attach(r[0], "C"); return m


@_reg("phenol", "c6h5oh")
def _phenol():
    m = Molecule("phenol"); r = m.ring(6, orders=[2, 1, 2, 1, 2, 1]); m.attach(r[0], "O"); return m


@_reg("aniline", "c6h5nh2")
def _aniline():
    m = Molecule("aniline"); r = m.ring(6, orders=[2, 1, 2, 1, 2, 1]); m.attach(r[0], "N"); return m


@_reg("benzoic acid", "c7h6o2")
def _benzoic():
    m = Molecule("benzoic acid"); r = m.ring(6, orders=[2, 1, 2, 1, 2, 1])
    c = m.attach(r[0], "C"); m.attach(c, "O", order=2); m.attach(c, "O"); return m


@_reg("aspirin", "acetylsalicylic acid", "c9h8o4")
def _aspirin():
    m = Molecule("aspirin"); r = m.ring(6, orders=[2, 1, 2, 1, 2, 1])
    c = m.attach(r[0], "C"); m.attach(c, "O", order=2); m.attach(c, "O")
    o = m.attach(r[1], "O"); a = m.attach(o, "C", angle=210)
    m.attach(a, "O", order=2); m.attach(a, "C"); return m


@_reg("glucose", "c6h12o6")
def _glucose():
    m = Molecule("glucose"); r = m.ring(6, symbols=["C"] * 5 + ["O"], start_angle=90)
    for i in r[:4]:
        m.attach(i, "O")
    c = m.attach(r[4], "C"); m.attach(c, "O"); return m


def list_molecules() -> list:
    """Names available in the built-in library (normalised)."""
    return sorted(_LIB)


def _as_molecule(spec) -> Molecule:
    if isinstance(spec, Molecule):
        return spec
    if isinstance(spec, dict):
        return Molecule.from_dict(spec)
    if isinstance(spec, str):
        key = _norm(spec)
        if key in _LIB:
            return _LIB[key]()
        try:
            return Molecule.from_smiles(spec)
        except ImportError:
            raise ValueError(f"'{spec}' is not in the built-in library. See list_molecules(), "
                             "use the Molecule builder or install rdkit for SMILES.") from None
    raise TypeError("spec must be a name, a SMILES string, a dict or a Molecule.")


# ============================================================================
# DRAWING
# ============================================================================
def element_color(sym, pal):
    if sym == "C":
        return pal.ink
    if sym == "H":
        return pal.muted
    if sym == "N":
        return pal.primary
    if sym == "O":
        return pal.secondary
    if sym in ("S", "P", "Se"):
        return pal.accent_mid
    if sym in ("F", "Cl", "Br", "I"):
        return pal.deep(pal.primary, 0.5)
    return pal.deep(pal.secondary, 0.5)


def _ring_center(mol, i, j, max_size=9):
    """Centre of the smallest ring containing bond i-j (or None)."""
    prev, dq = {i: None}, deque([i])
    while dq:
        u = dq.popleft()
        for v, _ in mol.neighbors(u):
            if (u, v) in ((i, j),) or (u == j and v == i):
                continue
            if v not in prev:
                prev[v] = u
                dq.append(v)
    if j not in prev:
        return None
    path, u = [], j
    while u is not None:
        path.append(u)
        u = prev[u]
    if len(path) > max_size:
        return None
    return np.mean([mol._pos(k) for k in path], axis=0)


def _is_labelled(mol, i, show_carbons):
    a = mol.atoms[i]
    if a["sym"] != "C" or a.get("label") is not None:
        return True
    if show_carbons or a.get("show") or a["charge"]:
        return True
    nb = mol.neighbors(i)
    if not nb:
        return True
    if any(mol.atoms[j]["sym"] == "H" for j, _ in nb):
        return True
    if len(nb) == 2:
        angs = mol._bond_angles(i)
        d = abs((angs[0] - angs[1] + 180) % 360 - 180)
        if d > 170:
            return True
    return False


@figure
def molecule(spec=None, mode="skeletal", hydrogens=False, show_carbons=False, rotate=0.0, flip=False,
             bond_length=0.8, formula=False, atoms=None, bonds=None, title=None, ax=None, figsize=None,
             save=None, style=None):
    """
    Draw a molecule.

    spec     : library name/formula, SMILES (with rdkit), dict or ``Molecule``
    mode     : "skeletal" (lines) | "ball" (ball-and-stick)
    hydrogens: draw all hydrogens explicitly
    show_carbons : also label the carbons
    rotate / flip : rotation (degrees) and horizontal reflection
    bond_length : bond length in inches (controls the overall size)
    formula  : add the molecular formula underneath
    atoms, bonds : hand-written molecule (see ``Molecule.from_explicit``), e.g.::

        molecule(atoms=[("C", 0, 0), ("C", 1, 0.5), ("O", 2, 0, {"label": "OH", "lone": 2})],
                 bonds=[(0, 1), (1, 2, 1, "wedge")])
    """
    if mode not in ("skeletal", "ball"):
        raise ValueError("mode debe ser 'skeletal' o 'ball'.")
    pal = get_palette(style)
    mol = Molecule.from_explicit(atoms, bonds or []) if atoms is not None else _as_molecule(spec)
    if hydrogens:
        mol = mol.with_hydrogens()
    n = len(mol.atoms)
    X = np.array([[a["x"], a["y"]] for a in mol.atoms]) * bond_length
    if flip:
        X[:, 0] *= -1
    if rotate:
        c, s = np.cos(np.radians(rotate)), np.sin(np.radians(rotate))
        X = (X - X.mean(0)) @ np.array([[c, s], [-s, c]]) + X.mean(0)
    # mol coordinates already transformed (for rings/neighbours)
    mol_t = Molecule(mol.name)
    mol_t.atoms = [dict(a, x=X[i, 0], y=X[i, 1]) for i, a in enumerate(mol.atoms)]
    mol_t.bonds = mol.bonds
    pos = lambda i: X[i]

    ball = mode == "ball"
    fs0 = 0.30 * bond_length * 72
    labelled = [(_is_labelled(mol_t, i, show_carbons) if not ball else
                 (mol.atoms[i]["sym"] != "C" or show_carbons)) for i in range(n)]

    # extent
    pad_x = np.array([0.55 if labelled[i] else 0.15 for i in range(n)])
    pad_y = np.array([0.30 if labelled[i] else 0.15 for i in range(n)])
    if ball:
        pad_x = pad_y = np.full(n, 0.35 * bond_length / 0.8 + 0.1)
    xmin, xmax = (X[:, 0] - pad_x).min(), (X[:, 0] + pad_x).max()
    ymin, ymax = (X[:, 1] - pad_y).min(), (X[:, 1] + pad_y).max()
    cap = 0.0
    formula = formula and not pal.outline
    if formula:
        ymin -= 0.5
        cap = ymin + 0.1
    fig, ax, k, created = inch_canvas(ax, pal, xmin, xmax, ymin, ymax, title=title, figsize=figsize)
    fs = fs0 * k
    lw = 1.9 * (bond_length / 0.8) * k

    # ---- bonds
    def gap_for(i, direction):
        """Distance to trim at atom i to leave room for the label."""
        if ball:
            return _BALL_R.get(mol.atoms[i]["sym"], 0.32) * bond_length
        if not labelled[i]:
            return 0.0
        sym = mol.atoms[i]["sym"]
        hw, hh = 0.34 * len(sym) * fs0 / 72, 0.40 * fs0 / 72
        ux, uy = abs(direction[0]), abs(direction[1])
        r = 1.0 / np.sqrt((ux / hw) ** 2 + (uy / hh) ** 2 + 1e-12)
        return r + 0.05 * bond_length / 0.8

    def tok(c, default):
        if c is None:
            return default
        if pal.outline:
            return pal.ink
        return {"ink": pal.ink, "primary": pal.primary, "secondary": pal.secondary, "muted": pal.muted,
                "accent": pal.accent_mid}.get(c, c)

    for bd in mol.bonds:
        i, j, order = bd[0], bd[1], bd[2]
        bstyle = bd[3] if len(bd) > 3 else None
        bcol = bd[4] if len(bd) > 4 else None
        p, q = pos(i), pos(j)
        d = q - p
        L = np.hypot(*d)
        u = d / L
        nrm = np.array([-u[1], u[0]])
        a = p + u * gap_for(i, u)
        b = q - u * gap_for(j, u)
        segs = []   # (start, end, dashed)
        sep = 0.13 * bond_length / 0.8 * 0.8
        if order in (1, 1.0):
            segs.append((a, b, False))
        elif order in (2, 2.0, 1.5):
            rc = _ring_center(mol_t, i, j)
            if rc is not None:
                s = np.sign(nrm @ (rc - (p + q) / 2)) or 1.0
                segs.append((a, b, False))
                sh = 0.12 * L
                a2, b2 = p + u * max(gap_for(i, u), sh) + nrm * s * sep * 1.1, q - u * max(gap_for(j, u), sh) + nrm * s * sep * 1.1
                segs.append((a2, b2, order == 1.5))
            else:
                segs += [(a + nrm * sep / 2, b + nrm * sep / 2, False), (a - nrm * sep / 2, b - nrm * sep / 2, False)]
        elif order in (3, 3.0):
            segs += [(a, b, False), (a + nrm * sep, b + nrm * sep, False), (a - nrm * sep, b - nrm * sep, False)]
        else:
            segs.append((a, b, False))
        ci = tok(mol.atoms[i].get("color"), element_color(mol.atoms[i]["sym"], pal))
        cj = tok(mol.atoms[j].get("color"), element_color(mol.atoms[j]["sym"], pal))
        if bcol is not None:
            ci = cj = tok(bcol, ci)
        if bstyle in ("wedge", "dash", "wavy", "bold"):
            wdt = 0.085 * bond_length / 0.8
            if bstyle == "wedge":
                ax.add_patch(Polygon([a, b + nrm * wdt, b - nrm * wdt], closed=True, fc=ci, ec=ci, lw=0.6, zorder=2))
            elif bstyle == "dash":
                for t in np.linspace(0.04, 1.0, 7):
                    c_ = a + (b - a) * t
                    ax.plot(*zip(c_ + nrm * wdt * t, c_ - nrm * wdt * t), color=ci, lw=lw * 0.9, solid_capstyle="butt", zorder=2)
            elif bstyle == "wavy":
                tt = np.linspace(0, 1, 80)
                pts = a[None] + np.outer(tt, b - a) + np.outer(0.06 * bond_length / 0.8 * np.sin(2 * np.pi * 3.5 * tt), nrm)
                ax.plot(pts[:, 0], pts[:, 1], color=ci, lw=lw, zorder=2)
            else:
                ax.plot(*zip(a, b), color=ci, lw=lw * 2.4, solid_capstyle="round", zorder=2)
            continue
        for s0, s1, dash in segs:
            kw = dict(lw=lw * (1.5 if ball else 1.0), solid_capstyle="round", zorder=2,
                      ls=(0, (2.2, 2.2)) if dash else "-")
            if ball:
                ax.plot(*zip(s0, s1), color=pal.muted, **kw)
            elif mol.atoms[i]["sym"] == mol.atoms[j]["sym"] or ci == cj:
                ax.plot(*zip(s0, s1), color=ci, **kw)
            else:
                m = (s0 + s1) / 2
                ax.plot(*zip(s0, m), color=ci, **kw)
                ax.plot(*zip(m, s1), color=cj, **kw)

    # ---- atoms
    for i, a in enumerate(mol.atoms):
        sym, p = a["sym"], pos(i)
        col = tok(a.get("color"), element_color(sym, pal))
        nh = mol.implicit_h(i) if a.get("label") is None else 0
        shown = a["label"] if a.get("label") is not None else sym
        if ball:
            r = _BALL_R.get(sym, 0.32) * bond_length
            fill = pal.soft(pal.ink, 0.22) if sym == "C" else pal.soft(pal.ink, 0.08) if sym == "H" else pal.strong(col)
            ax.add_patch(Circle(p, r, fc=fill, ec=pal.deep(fill, 0.25) if sym != "H" else pal.hairline,
                                lw=1.2 * k, zorder=3))
            if labelled[i]:
                ax.text(*p, shown, fontsize=fs * (0.85 if sym == "H" else 0.98), color=pal.on(fill), ha="center",
                        va="center_baseline", fontweight="bold", zorder=5)
            continue
        if not labelled[i]:
            continue
        tcol = pal.ink if (sym == "C" and a.get("color") is None) else pal.deep(col, 0.3)
        ax.text(*p, shown, fontsize=fs, color=tcol, ha="center", va="center_baseline", zorder=5)
        wsym = 0.62 * len(re.sub(r"[$_^{}\\]", "", shown)) * fs0 / 72
        if a.get("lone"):
            angs = sorted(np.degrees(np.arctan2(*(pos(j) - p)[::-1])) % 360 for j, _ in mol_t.neighbors(i))
            for _ in range(int(a["lone"])):
                if not angs:
                    ang = 90.0
                elif len(angs) == 1:
                    ang = (angs[0] + 180) % 360
                else:
                    gaps = [(((angs[(k + 1) % len(angs)] - angs[k]) % 360) or 360, angs[k]) for k in range(len(angs))]
                    g_, a0_ = max(gaps)
                    ang = (a0_ + g_ / 2) % 360
                angs = sorted(angs + [ang])
                t_ = np.radians(ang)
                dvec = np.array([np.cos(t_), np.sin(t_)])
                nv = np.array([-dvec[1], dvec[0]])
                c0 = p + dvec * (0.62 * fs0 / 72 + 0.02)
                for sgn in (-1, 1):
                    ax.scatter(*(c0 + nv * sgn * 0.05 * bond_length / 0.8 * 0.8), s=(3.2 * k) ** 2, color=tcol, zorder=6)
        if nh > 0 and sym != "H":
            nb = mol_t.neighbors(i)
            vec = np.zeros(2)
            for j, _ in nb:
                vec += (pos(j) - p) / (np.hypot(*(pos(j) - p)) + 1e-12)
            wsuf = (0.72 + (0.45 if nh > 1 else 0.0)) * fs0 / 72
            suf = "H" if nh == 1 else f"H$_{{{nh}}}$"
            if abs(vec[0]) > 0.25 or len(nb) <= 1:
                sgn = -1.0 if vec[0] > 0.25 else 1.0
                q = p + np.array([sgn * (0.5 * wsym + 0.5 * wsuf), 0.0])
            else:
                sgn = -1.0 if vec[1] > 0 else 1.0
                q = p + np.array([0.0, sgn * 0.95 * fs0 / 72])
            ax.text(*q, suf, fontsize=fs, color=tcol, ha="center", va="center_baseline", zorder=5)
        if a["charge"] and a.get("label") is None:
            mag = "" if abs(a["charge"]) == 1 else str(abs(a["charge"]))
            ax.text(p[0] + 0.5 * wsym + 0.03, p[1] + 0.42 * fs0 / 72,
                    f"${'^{' + mag + ('+' if a['charge'] > 0 else '−') + '}'}$", fontsize=fs * 0.7,
                    color=tcol, ha="left", va="center", zorder=5)

    if formula:
        cx = X[:, 0].mean()
        ax.text(cx, cap, mol.formula(), fontsize=fs * 0.85, color=pal.muted, ha="center",
                va="center", zorder=5)
    finish(fig, created, save, tight=False)
    return fig, ax
