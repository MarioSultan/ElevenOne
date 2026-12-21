"""
``gallery()``: generates an example image of EVERY figure (useful as a catalogue and as a test).

>>> from elevenone.figures import gallery
>>> gallery("gallery")                    # PNGs with the active style
>>> gallery("gallery_outline", outline=True)  # outline only (black on white)
"""
from __future__ import annotations

import os

import matplotlib.pyplot as plt

import importlib

from . import shapes, solids, levels, music, mechanics, optics, thermo, em, quantum, solid, modern

# these modules share their name with their main function (exported by __init__): import them by path
_fc = importlib.import_module(".flowchart", __package__)
_mol = importlib.import_module(".molecule", __package__)
_pi = importlib.import_module(".piano", __package__)
_st = importlib.import_module(".staff", __package__)
_sk = importlib.import_module(".sketch", __package__)

EXAMPLES = {
    # --- 2D geometry
    "polygon": lambda **k: shapes.polygon(6, side=2, labels=True, angles=True, sides=True, **k),
    "triangle": lambda **k: shapes.triangle(a=3, b=4, c=5, **k),
    "rectangle": lambda **k: shapes.rectangle(4, 2.5, diagonal=True, **k),
    "circle": lambda **k: shapes.circle(2, sector=(20, 100), **k),
    "ellipse": lambda **k: shapes.ellipse(3, 1.6, eccentricity=True, **k),
    "vectors": lambda **k: shapes.vectors({"F_1": (3, 1), "F_2": (1, 2.5)}, resultant=True, components=True, **k),
    "free_body": lambda **k: shapes.free_body(incline=30, friction=True, components=True, **k),
    # --- 3D
    "cube": lambda **k: solids.cube(2, labels=True, **k),
    "box": lambda **k: solids.box(3, 2, 1.5, labels=True, **k),
    "prism": lambda **k: solids.prism(6, 1, 2, labels=True, **k),
    "pyramid": lambda **k: solids.pyramid(4, 1.5, 2, labels=True, **k),
    "cylinder": lambda **k: solids.cylinder(1, 2.2, labels=True, **k),
    "cone": lambda **k: solids.cone(1, 2.2, labels=True, **k),
    "sphere": lambda **k: solids.sphere(1, labels=True, **k),
    "platonic": lambda **k: solids.platonic("dodecahedron", **k),
    # --- diagrams, chemistry, music
    "flowchart": lambda **k: _fc.flowchart(["Start", "Measure", {"text": "Stable?", "kind": "decision", "no": 1}, "End"], **k),
    "molecule": lambda **k: _mol.molecule("aspirin", formula=True, **k),
    "piano": lambda **k: _pi.piano(pressed="C4 E4 G4 Bb4", **k),
    "guitar_chord": lambda **k: music.guitar_chord("x32010", fingers="x32010", name="C", **k),
    "fretboard": lambda **k: music.fretboard(scale="A minor pentatonic", **k),
    "staff": lambda **k: _st.staff(["G4:e", "A4", "B4", "C5", "D5:q", {"pitch": "B4", "dyn": "mf", "chord": "G"}, "G4:h~", "G4:q", "r:q",
                                    ["G4", "B4", "D5"]], key="G", time="4/4", tempo="♩ = 96", **k),
    "staff_grand": lambda **k: _st.staff(staves=[dict(clef="treble", notes=[["C5", "E5", "G5"], ["D5", "F5", "A5"], "E5:h"]),
                                                dict(clef="bass", notes=["C3:h", "G2:h"])], time="4/4", key=-2, **k),
    "circle_of_fifths": lambda **k: music.circle_of_fifths("D", **k),
    "energy_levels": lambda **k: levels.energy_levels({"n=1": -13.6, "n=2": -3.4, "n=3": -1.51}, [("n=1", "n=3", "hν")], **k),
    "hydrogen_levels": lambda **k: levels.hydrogen_levels(5, [(3, 2), (4, 2), (5, 2)], **k),
    "orbitals": lambda **k: levels.orbitals("O", **k),
    # --- mechanics
    "pendulum": lambda **k: mechanics.pendulum(30, forces=True, **k),
    "spring_mass": lambda **k: mechanics.spring_mass(0.6, damper=True, **k),
    "projectile": lambda **k: mechanics.projectile(20, 50, **k),
    "atwood": lambda **k: mechanics.atwood(3, 1, **k),
    "collision": lambda **k: mechanics.collision(2, 3, 1, -1, e=0.8, **k),
    "orbit": lambda **k: mechanics.orbit(0.6, **k),
    "doppler": lambda **k: mechanics.doppler(0.5, **k),
    "lorentz_force": lambda **k: mechanics.lorentz_force(**k),
    "phase_portrait": lambda **k: mechanics.phase_portrait("pendulum", damping=0.1, **k),
    "lissajous": lambda **k: mechanics.lissajous(3, 2, **k),
    # --- optics and waves
    "wave": lambda **k: optics.wave(**k),
    "standing_wave": lambda **k: optics.standing_wave(**k),
    "snell": lambda **k: optics.snell(1.0, 1.5, 40, **k),
    "lens": lambda **k: optics.lens(2, 5, **k),
    "mirror": lambda **k: optics.mirror(2, 5, **k),
    "prism_dispersion": lambda **k: optics.prism_dispersion(**k),
    "diffraction": lambda **k: optics.diffraction(4, 2, **k),
    "spectrum": lambda **k: optics.spectrum("H", **k),
    "blackbody": lambda **k: optics.blackbody(**k),
    # --- thermodynamics and statistics
    "pv_diagram": lambda **k: thermo.pv_diagram("carnot", **k),
    "heat_engine": lambda **k: thermo.heat_engine(**k),
    "maxwell_boltzmann": lambda **k: thermo.maxwell_boltzmann(**k),
    "quantum_statistics": lambda **k: thermo.quantum_statistics(**k),
    "fermi_dirac": lambda **k: thermo.fermi_dirac(**k),
    "boltzmann_levels": lambda **k: thermo.boltzmann_levels([0, 1, 2, 3, 4], T=1.5, degeneracy=[1, 3, 5, 3, 1], **k),
    "ising": lambda **k: thermo.ising(T=2.27, **k),
    "random_walk": lambda **k: thermo.random_walk(**k),
    "phase_diagram": lambda **k: thermo.phase_diagram("water", **k),
    # --- electromagnetism
    "field_lines": lambda **k: em.field_lines([(2, -1.2, 0), (-1, 1.2, 0)], equipotentials=True, **k),
    "magnetic_field": lambda **k: em.magnetic_field(kind="helmholtz", **k),
    "circuit": lambda **k: em.circuit(["V=12 V", "S", "R1=100 Ω", ("parallel", [["C=10 µF"], ["L=1 mH", "R2=47 Ω"]])], **k),
    "phasors": lambda **k: em.phasors(**k),
    "em_wave": lambda **k: em.em_wave(**k),
    # --- quantum
    "particle_in_box": lambda **k: quantum.particle_in_box(**k),
    "schrodinger": lambda **k: quantum.schrodinger("double", **k),
    "tunneling": lambda **k: quantum.tunneling(**k),
    "wavepacket": lambda **k: quantum.wavepacket(**k),
    "hydrogen_orbital": lambda **k: quantum.hydrogen_orbital(3, 2, 0, **k),
    "bloch_sphere": lambda **k: quantum.bloch_sphere(**k),
    "bohr_atom": lambda **k: quantum.bohr_atom(**k),
    # --- solid state
    "lattice2d": lambda **k: solid.lattice2d("honeycomb", **k),
    "crystal": lambda **k: solid.crystal("diamond", **k),
    "brillouin_zone": lambda **k: solid.brillouin_zone("fcc", **k),
    "band_structure": lambda **k: solid.band_structure("graphene", **k),
    "band_diagram": lambda **k: solid.band_diagram(**k),
    "pn_junction": lambda **k: solid.pn_junction(0.3, **k),
    "dos": lambda **k: solid.dos(fermi=0.5, **k),
    "phonons": lambda **k: solid.phonons(**k),
    "bragg": lambda **k: solid.bragg(**k),
    # --- particles, relativity, nuclear
    "feynman": lambda **k: modern.feynman("annihilation", **k),
    "spacetime": lambda **k: modern.spacetime(0.5, events={"A": (0, 0), "B": (1.5, 2.5)}, **k),
    "radioactive_decay": lambda **k: modern.radioactive_decay(**k),
    "binding_energy": lambda **k: modern.binding_energy(**k),
}


def gallery(folder="gallery", outline=False, only=None, fmt="png", dpi=200):
    """Save an example of every figure in ``folder``. Returns the list of files created."""
    os.makedirs(folder, exist_ok=True)
    out = []
    for name, fn in EXAMPLES.items():
        if only and name not in only:
            continue
        path = os.path.join(folder, f"{name}.{fmt}")
        fig, _ = fn(outline=True) if outline else fn()
        fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        out.append(path)
    return out


# ---- explicit / custom modes ----
def _sketch_demo(**k):
    sk = _sk.Sketch()
    sk.point("A", 0, 0, label=True).point("B", 4, 0, label=True).point("C", 1.5, 3, label=True)
    sk.polygon(["A", "B", "C"], fill="primary").angle("A", "B", "C", label=r"$\alpha$", radius=0.5)
    sk.dim("A", "B", "c = 4 cm", offset=-0.7).arrow((1.8, 1.0), (1.8, -0.2), label=r"$\vec F$", color="secondary")
    sk.spring((5.5, 0), (5.5, 2.2)).ground(5, 6, 0).wave((6.5, 1), (9, 1)).box((8, 0.5), 1.4, 0.7, text="m")
    return _sk.sketch(sk, **k)


EXAMPLES.update({
    "sketch": _sketch_demo,
    "molecule_explicit": lambda **k: _mol.molecule(
        atoms={"c1": ("C", 0, 0), "c2": ("C", 0.87, 0.5), "c3": ("C", 1.73, 0),
               "o": ("O", 0.87, 1.5, {"label": "OH", "color": "secondary", "lone": 2}),
               "n": ("N", 2.6, 0.5, {"color": "primary", "label": r"NH$_3^+$"}), "cl": ("Cl", -0.87, 0.5, {"lone": 3})},
        bonds=[("c1", "c2"), ("c2", "c3"), ("c2", "o", 1, "wedge"), ("c3", "n", 1, "dash"), ("c1", "cl", 1, "wavy")], **k),
    "feynman_custom": lambda **k: modern.feynman(
        vertices={"a": (0, 1.4), "b": (1.6, 0), "c": (3.2, 1.4), "d": (1.6, -1.6)},
        lines=[("a", "b", "fermion", r"$e^-$"), ("b", "c", "photon", r"$\gamma$"), ("b", "d", "antifermion", r"$e^+$"),
               dict(a="c", b=(4.6, 2.4), t="fermion", label="q", bend=0.25, momentum="p"), dict(a="c", b=(4.6, 0.3), t="gluon", label="g")],
        loops=[dict(t="photon", center=(0.4, -1.0), r=0.4)], blobs=[dict(pos=(-0.5, -0.2), r=0.45, label="p")], **k),
    "flowchart_graph": lambda **k: _fc.flowchart(
        nodes={"start": ("Start", "start", (0, 0)), "measure": ("Measure T", "process", (0, 1)), "stable": ("T stable?", "decision", (0, 2)),
               "wait": ("Wait 5 min", "process", (1.4, 2)), "log": ("Log", "io", (0, 3)), "stop": ("End", "end", (0, 4))},
        edges=[("start", "measure"), ("measure", "stable"), ("stable", "log", "Yes"), ("stable", "wait", "No"),
               dict(a="wait", b="measure", via=[(1.4, 1)], style="dashed"), ("log", "stop")], **k),
    "circuit_free": lambda **k: em.circuit(
        parts=[("V", (0, 0), (0, 3), "V=9 V"), ("R", (0, 3), (3, 3), "R1=1 kΩ"), ("C", (3, 3), (3, 0), "C=1 µF"),
               dict(kind="D", a=(3, 3), b=(6, 3), label="D1"), ("lamp", (6, 3), (6, 0), "")],
        wires=[[(0, 0), (6, 0)]], nodes=[(3, 3), (3, 0)], **k),
    "crystal_custom": lambda **k: solid.crystal(
        atoms=[("Ti", (0, 0, 0)), ("Ti", (.5, .5, .5)), ("O", (.3, .3, 0)), ("O", (.7, .7, 0)), ("O", (.8, .2, .5)), ("O", (.2, .8, .5))],
        cell=(4.59, 4.59, 2.96), radii={"Ti": 1.3, "O": 0.8}, bonds=[("Ti", "O", 2.1)], **k),
    "lattice2d_custom": lambda **k: solid.lattice2d(a1=(1, 0), a2=(0.3, 1.1), basis=[("Na", (0, 0)), ("Cl", (0.5, 0.5))], bonds=0.8, **k),
    "polyhedron": lambda **k: solids.polyhedron([(0, 0, 0), (2, 0, 0), (1, 2, 0), (1, 0.7, 1.8)],
                                                [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]], vertex_labels=True, **k),
    "orbitals_explicit": lambda **k: levels.orbitals({"1s": ["ud"], "2s": ["ud"], "2p": ["ud", "u", "u"], "3d": ["u", "u", "", "", ""]}, **k),
    "piano_custom": lambda **k: _pi.piano(pressed="C4 E4 G4", key_colors={"C4": "secondary"}, key_labels={"C4": "1", "E4": "3", "G4": "5"}, **k),
    "fretboard_dots": lambda **k: music.fretboard(dots=[(6, 3, "1", "secondary"), (5, 2, "3"), (4, 0, "5"), (3, 0), (2, 1), (1, 0)], frets=5, **k),
    "pv_custom": lambda **k: thermo.pv_diagram(states=[(1, 4), (2, 4), (3, 1.33), (1.2, 0.8)],
                                                processes=["isobar", "adiabat", "isotherm", "adiabat"], **k),
    # ---- universal arguments (used by the documentation)
    "universal_colors": lambda **k: shapes.triangle(a=3, b=4, c=5, colors={"primary": "#e63946", "secondary": "#1d3557"}, **k),
    "universal_scale": lambda **k: shapes.polygon(5, side=2, labels=True, angles=True, fontscale=1.4, lwscale=1.6, **k),
    "universal_extra": lambda **k: solids.cylinder(1, 2.2, labels=True, extra=lambda ax: ax.text2D(0.05, 0.92, "extra=f(ax)", transform=ax.transAxes, fontsize=13), **k),
})
