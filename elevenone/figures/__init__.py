"""
elevenone.figures
=================

Minimalist figures for scientific reports. Every figure type is a command and all of them
follow the active colour scheme (``Data.set_style``).

All return ``(fig, ax)`` and accept ``title``, ``ax``, ``figsize``, ``save`` and ``style``.
They also accept the universal arguments ``outline``, ``colors``, ``fontscale``, ``lwscale``
and ``extra`` (outline mode can also be enabled globally with ``set_outline(True)``).

2D geometry .......... polygon, triangle, rectangle, circle, ellipse, sketch
3D geometry .......... cube, box, prism, pyramid, cylinder, cone, sphere, platonic, polyhedron
Mechanics ............ vectors, free_body, pendulum, spring_mass, projectile, atwood, collision,
                       orbit, doppler, lorentz_force, phase_portrait, lissajous
Waves and optics ..... wave, standing_wave, snell, lens, mirror, prism_dispersion, diffraction,
                       spectrum, blackbody
Thermodynamics and ... pv_diagram, heat_engine, maxwell_boltzmann, quantum_statistics,
statistical mechanics  fermi_dirac, boltzmann_levels, ising, random_walk, phase_diagram
Electromagnetism ..... field_lines, magnetic_field, circuit, phasors, em_wave
Quantum .............. particle_in_box, schrodinger, tunneling, wavepacket, hydrogen_orbital,
                       bloch_sphere, bohr_atom, energy_levels, hydrogen_levels, orbitals
Solid state .......... lattice2d, crystal, brillouin_zone, band_structure, band_diagram,
                       pn_junction, dos, phonons, bragg
Particles / nuclear .. feynman, spacetime, radioactive_decay, binding_energy
Chemistry ............ molecule (+ Molecule), electron_configuration
Diagrams ............. flowchart
Music ................ piano, guitar_chord, fretboard, staff, circle_of_fifths

Example::

    from elevenone import figures as fg
    fg.set_style("dark")                         # changes the style of the WHOLE library
    fg.molecule("aspirin", formula=True)
    fg.piano(pressed="C4 E4 G4")                 # exact keys
    fg.tunneling(E=2, V0=4, width=1.5, outline=True)
    fg.gallery("gallery")                        # one example of every figure
"""
from ._core import get_palette, use_style as set_style, set_outline, Palette
from .shapes import polygon, triangle, rectangle, circle, ellipse, vectors, free_body
from .solids import cube, box, prism, pyramid, cylinder, cone, sphere, platonic, polyhedron
from .flowchart import flowchart
from .molecule import molecule, Molecule, list_molecules
from .piano import piano, note_to_midi, chord_notes, scale_notes
from .levels import energy_levels, hydrogen_levels, orbitals, electron_configuration
from .music import guitar_chord, fretboard, circle_of_fifths, TUNINGS
from .staff import staff
from .sketch import Sketch, sketch
from .mechanics import (pendulum, spring_mass, projectile, atwood, collision, orbit, doppler,
                        lorentz_force, phase_portrait, lissajous)
from .optics import wave, standing_wave, snell, lens, mirror, prism_dispersion, diffraction, spectrum, blackbody
from .thermo import (pv_diagram, heat_engine, maxwell_boltzmann, quantum_statistics, fermi_dirac,
                     boltzmann_levels, ising, random_walk, phase_diagram)
from .em import field_lines, magnetic_field, circuit, phasors, em_wave
from .quantum import particle_in_box, schrodinger, tunneling, wavepacket, hydrogen_orbital, bloch_sphere, bohr_atom
from .solid import (lattice2d, crystal, brillouin_zone, band_structure, band_diagram, pn_junction,
                    dos, phonons, bragg)
from .modern import feynman, spacetime, radioactive_decay, binding_energy
from .gallery import gallery, EXAMPLES

__all__ = [n for n in dir() if not n.startswith("_") and n not in ("annotations",)]
