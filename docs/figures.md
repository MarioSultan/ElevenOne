# `elevenone.figures`

Minimalist, publication-ready scientific figures with a single command each. Everything is drawn with
**matplotlib** (numpy only; `rdkit` is optional for SMILES) and follows the **active colour scheme** of
ElevenOne (`Data.set_style`).

<table align="center"><tr>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/molecule.png" width="230"><br><sub></sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/crystal.png" width="230"><br><sub></sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/tunneling.png" width="230"><br><sub></sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/feynman.png" width="230"><br><sub></sub></td>
</tr></table>

* **80+ figures** for geometry, mechanics, optics, thermodynamics, electromagnetism, quantum physics, solid state,
  particle/nuclear physics, chemistry, flowcharts and music.
* **Minimalist but beautiful**: soft fills, thin dimension lines, dashed hidden edges, consistent typography.
* **Fully customisable**: every figure accepts the *universal arguments* (`outline`, `colors`, `fontscale`, `lwscale`, `extra`)
  and most can be described **explicitly** (atoms and bonds, Feynman vertices, circuit coordinates, crystal cells, notes…).
* **Outline mode** (`outline=True`): black lines on white, no title — ready for black-and-white printing and journals.
* **Units aware**: lengths can be `Quantity` objects.

```python
from elevenone import figures as fg

fg.triangle(a=3, b=4, c=5)                         # one command, one figure
fg.molecule("aspirin", formula=True, save="aspirin.png")
fg.piano(pressed="C4 E4 G4", key_labels={"C4": "1", "E4": "3", "G4": "5"})
fg.tunneling(E=2, V0=4, width=1.5, outline=True)   # black and white
```


## Contents

* [Concepts](#concepts)
* [2D geometry](#2d-geometry)
    * [`polygon`](#polygon), [`triangle`](#triangle), [`rectangle`](#rectangle), [`circle`](#circle), [`ellipse`](#ellipse), [`sketch`](#sketch)
* [3D geometry](#3d-geometry)
    * [`cube`](#cube), [`box`](#box), [`prism`](#prism), [`pyramid`](#pyramid), [`cylinder`](#cylinder), [`cone`](#cone), [`sphere`](#sphere), [`platonic`](#platonic), [`polyhedron`](#polyhedron)
* [Mechanics and dynamics](#mechanics-and-dynamics)
    * [`vectors`](#vectors), [`free_body`](#free_body), [`pendulum`](#pendulum), [`spring_mass`](#spring_mass), [`projectile`](#projectile), [`atwood`](#atwood), [`collision`](#collision), [`orbit`](#orbit), [`doppler`](#doppler), [`lorentz_force`](#lorentz_force), [`phase_portrait`](#phase_portrait), [`lissajous`](#lissajous)
* [Waves and optics](#waves-and-optics)
    * [`wave`](#wave), [`standing_wave`](#standing_wave), [`snell`](#snell), [`lens`](#lens), [`mirror`](#mirror), [`prism_dispersion`](#prism_dispersion), [`diffraction`](#diffraction), [`spectrum`](#spectrum), [`blackbody`](#blackbody)
* [Thermodynamics and statistical mechanics](#thermodynamics-and-statistical-mechanics)
    * [`pv_diagram`](#pv_diagram), [`heat_engine`](#heat_engine), [`maxwell_boltzmann`](#maxwell_boltzmann), [`quantum_statistics`](#quantum_statistics), [`fermi_dirac`](#fermi_dirac), [`boltzmann_levels`](#boltzmann_levels), [`ising`](#ising), [`random_walk`](#random_walk), [`phase_diagram`](#phase_diagram)
* [Electromagnetism](#electromagnetism)
    * [`field_lines`](#field_lines), [`magnetic_field`](#magnetic_field), [`circuit`](#circuit), [`phasors`](#phasors), [`em_wave`](#em_wave)
* [Quantum physics](#quantum-physics)
    * [`particle_in_box`](#particle_in_box), [`schrodinger`](#schrodinger), [`tunneling`](#tunneling), [`wavepacket`](#wavepacket), [`hydrogen_orbital`](#hydrogen_orbital), [`bloch_sphere`](#bloch_sphere), [`bohr_atom`](#bohr_atom), [`energy_levels`](#energy_levels), [`hydrogen_levels`](#hydrogen_levels), [`orbitals`](#orbitals)
* [Solid state](#solid-state)
    * [`lattice2d`](#lattice2d), [`crystal`](#crystal), [`brillouin_zone`](#brillouin_zone), [`band_structure`](#band_structure), [`band_diagram`](#band_diagram), [`pn_junction`](#pn_junction), [`dos`](#dos), [`phonons`](#phonons), [`bragg`](#bragg)
* [Particles, relativity and nuclear](#particles-relativity-and-nuclear)
    * [`feynman`](#feynman), [`spacetime`](#spacetime), [`radioactive_decay`](#radioactive_decay), [`binding_energy`](#binding_energy)
* [Chemistry](#chemistry)
    * [`molecule`](#molecule)
* [Diagrams](#diagrams)
    * [`flowchart`](#flowchart)
* [Music](#music)
    * [`piano`](#piano), [`guitar_chord`](#guitar_chord), [`fretboard`](#fretboard), [`staff`](#staff), [`circle_of_fifths`](#circle_of_fifths)
* [Sketch: explicit 2D scenes](#sketch-explicit-2d-scenes)
* [Explicit molecules](#explicit-molecules)
* [Staff notation syntax](#staff-notation-syntax)
* [Explicit construction at a glance](#explicit-construction-at-a-glance)
* [Helper functions](#helper-functions)
* [Generating the documentation images](#generating-the-documentation-images)
* [FAQ and notes](#faq-and-notes)


## Concepts

### Return value and common arguments

Every figure returns `(fig, ax)` (multi-panel figures such as `band_diagram` and `dos` return `(fig, axes)`),
so you can keep customising with matplotlib.

| Argument | Description |
|---|---|
| `title` | Title (left aligned, bold). Ignored in outline mode. |
| `ax` | Draw on an existing matplotlib axes instead of creating a figure (3D figures need `projection="3d"`). |
| `figsize` | Figure size in inches. Most figures choose a sensible size automatically. |
| `save` | Output path (`.png`, `.pdf`, `.svg`…). Saved at 300 dpi with a tight bounding box. |
| `style` | Name of a registered style, or a dict of colours, for this figure only. |

### Universal arguments

These work on **all** figures (they are added by the `@figure` decorator):

| Argument | Effect |
|---|---|
| `outline=True` | Outline mode: black lines on a white background, no fills, no title or legends. |
| `colors={"primary": "#e63946", ...}` | Override scheme colours for this figure only. Keys: `primary`, `secondary`, `text_color`, `figure_facecolor`, `facecolor`, `grid_color`. |
| `fontscale=1.4` | Multiply the size of **all** text. |
| `lwscale=1.6` | Multiply the width of **all** lines. |
| `extra=f` | Run `f(ax)` (or `f(ax, palette)`) at the end to draw on top. A [`Sketch`](#sketch-explicit-2d-scenes) can be passed directly. |

<table align="center"><tr>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/universal_colors.png" width="260"><br><sub><code>colors={"primary": "#e63946", "secondary": "#1d3557"}</code></sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/universal_scale.png" width="260"><br><sub><code>fontscale=1.4, lwscale=1.6</code></sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/universal_extra.png" width="260"><br><sub><code>extra=lambda ax: ax.text2D(...)</code></sub></td>
</tr></table>

```python
fg.triangle(a=3, b=4, c=5, colors={"primary": "#e63946", "secondary": "#1d3557"})
fg.polygon(5, side=2, labels=True, angles=True, fontscale=1.4, lwscale=1.6)
fg.cylinder(1, 2.2, labels=True, extra=lambda ax: ax.text2D(0.05, 0.92, "extra=f(ax)", transform=ax.transAxes))
```

### Outline mode

`outline=True` (or globally `fg.set_outline(True)`) turns any figure into a clean black-on-white drawing: fills disappear,
colours become black, titles/legends/captions are dropped and highlighted elements use hatching or contour styles
instead of colour.

<table align="center"><tr>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/outline/molecule.png" width="230"><br><sub>molecule</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/outline/crystal.png" width="230"><br><sub>crystal</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/outline/hydrogen_orbital.png" width="230"><br><sub>hydrogen_orbital</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/outline/staff_grand.png" width="230"><br><sub>staff_grand</sub></td>
</tr></table>

```python
fg.crystal("diamond", outline=True)
fg.set_outline(True)      # every figure from now on
fg.set_outline(False)
```

### Colour scheme

Figures read the active ElevenOne style, so a plot made with `Data` and a figure made here always match.
Change the scheme of the whole library with `fg.set_style(name)` (shortcut for `Data.set_style`).

| Palette key | Used for |
|---|---|
| `primary` | main lines and fills (e.g. curves, bodies, rays) |
| `secondary` | highlights (e.g. forces, resultants, second species, emission) |
| `text_color` | text, axes and black ink |
| `figure_facecolor` | page background |
| `facecolor`, `grid_color`, `error_color` | axes background, grid, error bars (used by data plots) |

Derived tones (soft fills, greys, darker text variants, categorical series) are computed by mixing these colours, so
any scheme — including dark ones — keeps a coherent look.

```python
fg.set_style("dark")                                 # global (style names depend on your registered styles)
fg.tunneling(style={"primary": "#4dd2ff"})           # this figure only
pal = fg.get_palette()                               # inspect the active palette
```

### Units

Lengths (and other magnitudes used as sizes) may be given as ElevenOne `Quantity` objects (anything with `.value` and
`.unit.symbol`). Labels then include the unit and mixed units are converted automatically.

```python
fg.rectangle(4 * cm, 2.5 * cm)                # dimension lines read "4 cm" and "2.5 cm"
fg.cylinder(2 * cm, 5 * cm, labels=True)      # labels r = 2 cm, h = 5 cm
```
(`cm` stands for any length unit defined in your ElevenOne installation.)

### Using your own axes and subplots

```python
import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, 3, figsize=(12, 4))
fg.flowchart(["A", "B", {"text": "C?", "kind": "decision", "no": "D"}, "E"], ax=axs[0])
fg.molecule("ethanol", ax=axs[1], formula=True)
fg.vectors({"a": (1, 1), "b": (2, -1)}, resultant=True, ax=axs[2])
```
Figures whose size is specified in inches (flowchart, molecule, piano, staff…) rescale fonts and lines automatically to fit
the axes they are given. For 3D figures create the axes with `fig.add_subplot(projection="3d")`.


## Figure catalogue


| Area | Command | Description |
|---|---|---|
| 2D geometry | [`polygon`](#polygon) | Regular polygon with `n` sides (or any polygon from explicit `vertices`), with optional vertex names, side lengths and interior angles (right angles get a small square). |
| 2D geometry | [`triangle`](#triangle) | Triangle solved from any valid combination of data: three sides (SSS), two sides and the included angle (SAS) or one side and two angles (ASA/AAS). |
| 2D geometry | [`rectangle`](#rectangle) | Rectangle with technical dimension lines, optional diagonal and vertex names. |
| 2D geometry | [`circle`](#circle) | Circle with a dimensioned radius, optional diameter and a highlighted sector with its angle. |
| 2D geometry | [`ellipse`](#ellipse) | Ellipse with semi-axes `a` (horizontal) and `b`, its foci F₁, F₂ and (optionally) the eccentricity. |
| 2D geometry | [`sketch`](#sketch) | Free-form 2D scene builder (`Sketch`). |
| 3D geometry | [`cube`](#cube) | Cube of edge `a` (same options as `box`). |
| 3D geometry | [`box`](#box) | Rectangular prism with edges `a` (x), `b` (y), `c` (z). |
| 3D geometry | [`prism`](#prism) | Regular right prism with an `n`-sided base. |
| 3D geometry | [`pyramid`](#pyramid) | Regular right pyramid with an `n`-sided base. |
| 3D geometry | [`cylinder`](#cylinder) | Right circular cylinder with its radius and height dimensioned. |
| 3D geometry | [`cone`](#cone) | Right circular cone with silhouette generators, hidden base arc and dimensioned radius/height. |
| 3D geometry | [`sphere`](#sphere) | Sphere with silhouette, equator (hidden half dashed), polar axis and a dimensioned radius. |
| 3D geometry | [`platonic`](#platonic) | The five Platonic solids with face shading and hidden edges. |
| 3D geometry | [`polyhedron`](#polyhedron) | Convex polyhedron defined explicitly by its vertices and faces. |
| Mechanics and dynamics | [`vectors`](#vectors) | 2D vector diagram: arrows with names, optional resultant, tip-to-tail chaining, components and angles. |
| Mechanics and dynamics | [`free_body`](#free_body) | Free-body diagram of a block/circle, optionally on an inclined plane. |
| Mechanics and dynamics | [`pendulum`](#pendulum) | Simple pendulum displaced by `angle`, with optional forces (weight, tension, tangential component). |
| Mechanics and dynamics | [`spring_mass`](#spring_mass) | Horizontal mass–spring system with equilibrium line and displacement; supports a damper and coupled masses. |
| Mechanics and dynamics | [`projectile`](#projectile) | Projectile motion: trajectory, velocity vectors, range R, maximum height H and launch angle. |
| Mechanics and dynamics | [`atwood`](#atwood) | Atwood machine with pulley; mass squares scale with m, acceleration and tension arrows are shown. |
| Mechanics and dynamics | [`collision`](#collision) | 1D collision shown before/after, with velocities computed from the coefficient of restitution. |
| Mechanics and dynamics | [`orbit`](#orbit) | Keplerian orbit with both foci, perihelion/aphelion and two equal-area sectors swept in equal times. |
| Mechanics and dynamics | [`doppler`](#doppler) | Wavefronts of a moving source (Doppler effect); for `mach > 1` the Mach cone appears. |
| Mechanics and dynamics | [`lorentz_force`](#lorentz_force) | Charged particle in a uniform magnetic field: circular path, velocity and force. |
| Mechanics and dynamics | [`phase_portrait`](#phase_portrait) | Phase portrait (position, velocity) with direction field and trajectories for built-in or custom systems. |
| Mechanics and dynamics | [`lissajous`](#lissajous) | Lissajous curve x = sin(a·t + δ), y = sin(b·t); several curves can be overlaid. |
| Waves and optics | [`wave`](#wave) | Transverse wave (with wavelength λ, amplitude A and propagation arrow) or longitudinal wave (compressions/rarefactions). |
| Waves and optics | [`standing_wave`](#standing_wave) | Standing waves on a fixed string with nodes and envelopes for several harmonics. |
| Waves and optics | [`snell`](#snell) | Refraction and reflection at an interface (Snell's law). |
| Waves and optics | [`lens`](#lens) | Thin lens ray diagram: the three principal rays, image position (real/virtual) and magnification. |
| Waves and optics | [`mirror`](#mirror) | Spherical mirror ray diagram (concave `f>0`, convex `f<0`). |
| Waves and optics | [`prism_dispersion`](#prism_dispersion) | Dispersion of white light by a prism (rays computed with vector Snell's law). |
| Waves and optics | [`diffraction`](#diffraction) | Intensity pattern of single-slit diffraction, double slit or a grating of N slits, with envelope and fringe strip. |
| Waves and optics | [`spectrum`](#spectrum) | Atomic emission/absorption spectrum with true spectral colours. |
| Waves and optics | [`blackbody`](#blackbody) | Planck curves for several temperatures with the Wien displacement locus and the visible band. |
| Thermodynamics and statistical mechanics | [`pv_diagram`](#pv_diagram) | P–V diagram of an ideal-gas cycle (Carnot, Otto, Diesel, Stirling, Brayton) with numbered states, direction arrows and the shaded work area. |
| Thermodynamics and statistical mechanics | [`heat_engine`](#heat_engine) | Schematic of a heat engine, refrigerator or heat pump with arrows proportional to Q and W. |
| Thermodynamics and statistical mechanics | [`maxwell_boltzmann`](#maxwell_boltzmann) | Maxwell–Boltzmann speed distribution for several temperatures, marking v_p, ⟨v⟩ and v_rms. |
| Thermodynamics and statistical mechanics | [`quantum_statistics`](#quantum_statistics) | Mean occupation versus (E − μ)/k_BT for Fermi–Dirac, Bose–Einstein and Maxwell–Boltzmann statistics. |
| Thermodynamics and statistical mechanics | [`fermi_dirac`](#fermi_dirac) | Fermi–Dirac function f(E) for several temperatures (in units of T_F). |
| Thermodynamics and statistical mechanics | [`boltzmann_levels`](#boltzmann_levels) | Energy levels with population bars p_i ∝ g_i·exp(−E_i/k_BT). |
| Thermodynamics and statistical mechanics | [`ising`](#ising) | Snapshot of the 2D Ising model (Metropolis, checkerboard updates). |
| Thermodynamics and statistical mechanics | [`random_walk`](#random_walk) | Random walks: 2D on a square lattice, or 1D versus time with the ±√n envelope. |
| Thermodynamics and statistical mechanics | [`phase_diagram`](#phase_diagram) | Schematic P–T phase diagram with triple and critical points. |
| Electromagnetism | [`field_lines`](#field_lines) | Electric field lines of point charges (integrated numerically), optionally with equipotentials. |
| Electromagnetism | [`magnetic_field`](#magnetic_field) | Field lines of straight wires perpendicular to the plane (⊙ out, ⊗ in), from presets or explicit wires. |
| Electromagnetism | [`circuit`](#circuit) | Circuit schematic with resistors, capacitors, inductors, sources, switches, lamps, meters and diodes. |
| Electromagnetism | [`phasors`](#phasors) | Phasor diagram of a series RLC circuit (voltages or impedances) with the phase angle φ. |
| Electromagnetism | [`em_wave`](#em_wave) | Plane electromagnetic wave: E (vertical) and B (horizontal) in phase, propagating along x. |
| Quantum physics | [`particle_in_box`](#particle_in_box) | Infinite square well: levels E_n ∝ n² with the wavefunctions (or probability densities) shifted to their energies. |
| Quantum physics | [`schrodinger`](#schrodinger) | Bound states of any 1D potential, computed by finite-difference diagonalisation (ħ = m = 1). |
| Quantum physics | [`tunneling`](#tunneling) | Scattering by a rectangular barrier computed exactly by matching conditions: Re ψ, \|ψ\|² and the transmission coefficient T (ħ = m = 1). |
| Quantum physics | [`wavepacket`](#wavepacket) | Gaussian wave packet: Re ψ, envelope and probability density. |
| Quantum physics | [`hydrogen_orbital`](#hydrogen_orbital) | Real hydrogen orbital ψ_nlm on a plane containing the z axis. |
| Quantum physics | [`bloch_sphere`](#bloch_sphere) | Bloch sphere of a qubit with state vector, projection and angles θ, φ. |
| Quantum physics | [`bohr_atom`](#bohr_atom) | Bohr model with n² orbits and a transition showing the emitted/absorbed photon and its wavelength. |
| Quantum physics | [`energy_levels`](#energy_levels) | Generic energy-level diagram with transitions; each level can carry its own style, degeneracy and electrons. |
| Quantum physics | [`hydrogen_levels`](#hydrogen_levels) | Levels of a hydrogen-like atom (E_n = −13.6 Z²/n² eV); transitions are labelled with their wavelength. |
| Quantum physics | [`orbitals`](#orbitals) | Orbital (box) diagram with spin arrows following Hund's rule. |
| Solid state | [`lattice2d`](#lattice2d) | 2D Bravais lattices (square, rectangular, hexagonal, oblique, honeycomb) with primitive cell, vectors and Wigner–Seitz cell. |
| Solid state | [`crystal`](#crystal) | 3D unit cells: sc, bcc, fcc, diamond, zincblende, NaCl, CsCl, hcp — or any cell (even triclinic) from explicit atoms. |
| Solid state | [`brillouin_zone`](#brillouin_zone) | First Brillouin zone with high-symmetry points and the Γ→…→Γ path (2D: square, hexagonal2d; 3D: sc, fcc, bcc, hcp). |
| Solid state | [`band_structure`](#band_structure) | Band structure of simple models: free / nearly-free electron, tight-binding, Kronig–Penney and graphene — or your own functions E(k). |
| Solid state | [`band_diagram`](#band_diagram) | Schematic band diagrams (VB, CB, E_g, E_F) for metals, semiconductors, insulators and doped semiconductors; several panels at once. |
| Solid state | [`pn_junction`](#pn_junction) | Band bending of an abrupt p–n junction at equilibrium, forward or reverse bias. |
| Solid state | [`dos`](#dos) | Density of states of free-electron gases in 3D, 2D, 1D and 0D, with optional filling up to E_F. |
| Solid state | [`phonons`](#phonons) | Phonon dispersion of a linear chain: acoustic branch (monoatomic) or acoustic + optical with a gap (diatomic). |
| Solid state | [`bragg`](#bragg) | Bragg diffraction from lattice planes with incident/reflected rays, spacing d and the condition 2d sinθ = nλ. |
| Particles, relativity and nuclear | [`feynman`](#feynman) | Feynman diagrams from presets, or fully explicit with named vertices, fermion/photon/boson/gluon/scalar lines (straight or curved), loops, hadron blobs and momentum labels. |
| Particles, relativity and nuclear | [`spacetime`](#spacetime) | Minkowski diagram with the light cone, invariant hyperbolas and the axes of a boosted observer. |
| Particles, relativity and nuclear | [`radioactive_decay`](#radioactive_decay) | Exponential decay law with half-life markers and the mean lifetime τ. |
| Particles, relativity and nuclear | [`binding_energy`](#binding_energy) | Binding energy per nucleon versus mass number (semi-empirical mass formula) with key nuclei and the fusion/fission regions. |
| Chemistry | [`molecule`](#molecule) | 2D molecules from a built-in library (name or formula), from SMILES (needs RDKit) or fully explicit atoms and bonds. |
| Diagrams | [`flowchart`](#flowchart) | Mini flowcharts: a linear list of steps (with decisions, side branches and loops) or an explicit graph with positioned nodes and routed edges. |
| Music | [`piano`](#piano) | Piano keyboard with highlighted notes, chords, scales or exact pressed keys, custom key colours and labels. |
| Music | [`guitar_chord`](#guitar_chord) | Chord box diagram for guitar, bass, ukulele and other fretted instruments. |
| Music | [`fretboard`](#fretboard) | Fretboard showing the notes of a scale, a chord, a list of notes or explicit dots. |
| Music | [`staff`](#staff) | Music staff with treble/bass clefs, key and time signatures, rests, chords, ties, slurs, beams, dynamics, chord symbols, lyrics and multiple staves. |
| Music | [`circle_of_fifths`](#circle_of_fifths) | Circle of fifths with major and relative minor keys, key signatures, and the chosen key with its neighbours highlighted. |


## 2D geometry

Plane figures with automatic labels, angles and dimension lines.


### `polygon`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/polygon.png" alt="polygon" width="440"></p>

Regular polygon with `n` sides (or any polygon from explicit `vertices`), with optional vertex names, side lengths and interior angles (right angles get a small square).

**Example** (produces the image above)

```python
fg.polygon(6, side=2, labels=True, angles=True, sides=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n` | number of sides of a regular polygon (>= 3) |
| `vertices` | list of `(x, y)` for an arbitrary polygon (overrides `n`) |
| `side` | side length of the regular polygon (number or `Quantity`) |
| `rotation` | rotation in degrees (default: base horizontal) |
| `labels` | `True` (A, B, C...) or a list of vertex names |
| `sides` | `True` (computed lengths) or a list of texts |
| `angles` | `True` (computed interior angles) or a list of texts |
| `fill` | fill the interior |
| `digits` | significant digits in the labels |

<details><summary>Full signature</summary>

```python
fg.polygon(
    n=None,
    vertices=None,
    side=1.0,
    rotation=None,
    labels=False,
    sides=False,
    angles=False,
    fill=True,
    dots=True,
    digits=4,
    color=None,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.polygon(vertices=[(0, 0), (4, 0), (5, 2), (2, 3), (-1, 2)], labels=True, angles=True)
```

### `triangle`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/triangle.png" alt="triangle" width="440"></p>

Triangle solved from any valid combination of data: three sides (SSS), two sides and the included angle (SAS) or one side and two angles (ASA/AAS). Side `a` is opposite vertex `A`; right angles are marked with a square.

**Example** (produces the image above)

```python
fg.triangle(a=3, b=4, c=5)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `a, b, c` | side lengths (numbers or `Quantity`) |
| `A, B, C` | angles in degrees |
| `labels` | show vertex names |
| `sides` | `True` or a list of 3 texts (c, a, b) |
| `angles` | `True` or a list of 3 texts (A, B, C) |

<details><summary>Full signature</summary>

```python
fg.triangle(
    a=None,
    b=None,
    c=None,
    A=None,
    B=None,
    C=None,
    labels=True,
    sides=True,
    angles=True,
    digits=4,
    color=None,
    title=None,
    ax=None,
    figsize=(5, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.triangle(b=5, c=7, A=60)      # SAS
fg.triangle(a=6, B=50, C=70)      # ASA
```

### `rectangle`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/rectangle.png" alt="rectangle" width="440"></p>

Rectangle with technical dimension lines, optional diagonal and vertex names.

**Example** (produces the image above)

```python
fg.rectangle(4, 2.5, diagonal=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `width, height` | dimensions (numbers or `Quantity`) |
| `dimensions` | `True` (values), `("b", "h")` (symbols) or `False` |
| `diagonal` | `True` draws and measures the diagonal (or pass a text) |
| `labels` | `True` or list of vertex names |

<details><summary>Full signature</summary>

```python
fg.rectangle(
    width=2.0,
    height=1.0,
    dimensions=True,
    diagonal=False,
    labels=False,
    digits=4,
    color=None,
    title=None,
    ax=None,
    figsize=(5, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.rectangle(4, 2.5, diagonal=True)
# with units (any Quantity): fg.rectangle(4 * cm, 2.5 * cm)
```

### `circle`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/circle.png" alt="circle" width="440"></p>

Circle with a dimensioned radius, optional diameter and a highlighted sector with its angle.

**Example** (produces the image above)

```python
fg.circle(2, sector=(20, 100))
```

**Main parameters**

| Parameter | Description |
|---|---|
| `radius` | radius (number or `Quantity`) |
| `sector` | `(a0, a1)` in degrees: highlights a sector |
| `radius_label` | `True` (value), a string (symbol) or `False` |
| `diameter` | `True` (or text) draws the diameter instead of the radius |
| `arc` | emphasise the arc of the sector |

<details><summary>Full signature</summary>

```python
fg.circle(
    radius=1.0,
    sector=None,
    radius_label=True,
    diameter=False,
    center=True,
    arc=False,
    digits=4,
    color=None,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.circle(2, diameter=True)
```

### `ellipse`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/ellipse.png" alt="ellipse" width="440"></p>

Ellipse with semi-axes `a` (horizontal) and `b`, its foci F₁, F₂ and (optionally) the eccentricity.

**Example** (produces the image above)

```python
fg.ellipse(3, 1.6, eccentricity=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `a, b` | semi-axes |
| `foci` | draw the foci |
| `axes` | `True` or `(text_a, text_b)` for the semi-axis labels |
| `eccentricity` | print e = c/a |

<details><summary>Full signature</summary>

```python
fg.ellipse(
    a=2.0,
    b=1.0,
    foci=True,
    axes=True,
    eccentricity=False,
    digits=4,
    color=None,
    title=None,
    ax=None,
    figsize=(6, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.ellipse(3, 1.6, eccentricity=True)
```

### `sketch`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/sketch.png" alt="sketch" width="440"></p>

Free-form 2D scene builder (`Sketch`). Define named points and add elements that refer to them. See the dedicated [Sketch](#sketch-explicit-2d-scenes) section.

**Example** (produces the image above)

```python
sk = fg.Sketch()
sk.point("A", 0, 0, label=True).point("B", 4, 0, label=True).point("C", 1.5, 3, label=True)
sk.polygon(["A", "B", "C"], fill="primary").angle("A", "B", "C", label=r"$\alpha$", radius=0.5)
sk.dim("A", "B", "c = 4 cm", offset=-0.7).arrow((1.8, 1.0), (1.8, -0.2), label=r"$\vec F$", color="secondary")
sk.spring((5.5, 0), (5.5, 2.2)).ground(5, 6, 0).wave((6.5, 1), (9, 1)).box((8, 0.5), 1.4, 0.7, text="m")
fg.sketch(sk)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `scene` | a `Sketch` instance |
| `pad` | margin around the scene (fraction of its size) |

<details><summary>Full signature</summary>

```python
fg.sketch(
    scene, pad=0.12, title=None, ax=None, figsize=(5.5, 4.5), save=None, style=None
)
```

</details>


## 3D geometry

Solids in technical-drawing style: orthographic projection, shaded visible faces and dashed hidden edges.


### `cube`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/cube.png" alt="cube" width="440"></p>

Cube of edge `a` (same options as `box`).

**Example** (produces the image above)

```python
fg.cube(2, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `a` | edge length |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |

<details><summary>Full signature</summary>

```python
fg.cube(a=1.0, **kw)
```

</details>

**More examples**

```python
fg.cube(2, labels=True)
```

### `box`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/box.png" alt="box" width="440"></p>

Rectangular prism with edges `a` (x), `b` (y), `c` (z). Hidden edges are dashed; the visible edge of each direction is labelled.

**Example** (produces the image above)

```python
fg.box(3, 2, 1.5, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `a, b, c` | edge lengths |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.box(
    a=2.0,
    b=1.4,
    c=1.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.box(3, 2, 1.5, labels={"a": "3 cm", "b": "2 cm", "c": "1.5 cm"})
```

### `prism`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/prism.png" alt="prism" width="440"></p>

Regular right prism with an `n`-sided base.

**Example** (produces the image above)

```python
fg.prism(6, 1, 2, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n` | sides of the base |
| `side` | side of the base |
| `height` | prism height |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.prism(
    n=6,
    side=1.0,
    height=2.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.prism(n=3, side=1.5, height=2, labels=True)
```

### `pyramid`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/pyramid.png" alt="pyramid" width="440"></p>

Regular right pyramid with an `n`-sided base.

**Example** (produces the image above)

```python
fg.pyramid(4, 1.5, 2, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n` | sides of the base |
| `side` | side of the base |
| `height` | pyramid height |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.pyramid(
    n=4,
    side=1.5,
    height=2.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.pyramid(n=5, side=1.2, height=2, labels=True)
```

### `cylinder`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/cylinder.png" alt="cylinder" width="440"></p>

Right circular cylinder with its radius and height dimensioned.

**Example** (produces the image above)

```python
fg.cylinder(1, 2.2, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `radius` | base radius |
| `height` | height |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.cylinder(
    radius=1.0,
    height=2.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.cylinder(2, 5, labels={"r": "2 cm", "h": "5 cm"})
# with units (any Quantity): fg.cylinder(2 * cm, 5 * cm, labels=True)
```

### `cone`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/cone.png" alt="cone" width="440"></p>

Right circular cone with silhouette generators, hidden base arc and dimensioned radius/height.

**Example** (produces the image above)

```python
fg.cone(1, 2.2, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `radius` | base radius |
| `height` | height |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.cone(
    radius=1.0,
    height=2.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.cone(1, 2.5, labels={"r": "r", "h": "h"})
```

### `sphere`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/sphere.png" alt="sphere" width="440"></p>

Sphere with silhouette, equator (hidden half dashed), polar axis and a dimensioned radius.

**Example** (produces the image above)

```python
fg.sphere(1, labels=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `radius` | sphere radius |
| `labels` | `True` (symbols), or a dict `{"r": "2 cm"}` (only the given keys are drawn); values may be `Quantity` |
| `color` | override the primary colour |
| `elev, azim` | view angles in degrees (elevation is clamped to 5-85) |

<details><summary>Full signature</summary>

```python
fg.sphere(
    radius=1.0,
    labels=False,
    digits=4,
    color=None,
    elev=22,
    azim=-55,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.sphere(1, labels={"r": "R"})
```

### `platonic`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/platonic.png" alt="platonic" width="440"></p>

The five Platonic solids with face shading and hidden edges.

**Example** (produces the image above)

```python
fg.platonic("dodecahedron")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `name` | `tetrahedron`, `cube`, `octahedron`, `dodecahedron` or `icosahedron` |
| `color` | primary colour override |
| `elev, azim` | view angles |

<details><summary>Full signature</summary>

```python
fg.platonic(
    name="dodecahedron",
    color=None,
    elev=None,
    azim=None,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.platonic("icosahedron")
```

### `polyhedron`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/polyhedron.png" alt="polyhedron" width="440"></p>

Convex polyhedron defined explicitly by its vertices and faces.

**Example** (produces the image above)

```python
fg.polyhedron(
    [(0, 0, 0), (2, 0, 0), (1, 2, 0), (1, 0.7, 1.8)],
    [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
    vertex_labels=True,
)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `vertices` | list of `(x, y, z)` |
| `faces` | list of lists of vertex indices (each face in cyclic order) |
| `vertex_labels` | `True` (A, B, C...) or list of texts |
| `edge_labels` | dict `{(i, j): "a"}` with a text at the midpoint of each edge |
| `fill` | `False` for a wireframe |

<details><summary>Full signature</summary>

```python
fg.polyhedron(
    vertices,
    faces,
    vertex_labels=False,
    edge_labels=None,
    color=None,
    elev=22,
    azim=-55,
    fill=True,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>


## Mechanics and dynamics

Vector diagrams, free-body diagrams and classical-mechanics sketches.


### `vectors`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/vectors.png" alt="vectors" width="440"></p>

2D vector diagram: arrows with names, optional resultant, tip-to-tail chaining, components and angles.

**Example** (produces the image above)

```python
fg.vectors({"F_1": (3, 1), "F_2": (1, 2.5)}, resultant=True, components=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `vecs` | dict `{"F_1": (3, 1), ...}` or list of `(x, y)` |
| `tip_to_tail` | chain the vectors head-to-tail |
| `resultant` | `True` or a name (e.g. `"R"`) |
| `components` | dotted projections on the axes |
| `angles` | angle of each vector with respect to x |
| `notation` | wrap names as `\vec{name}` |

<details><summary>Full signature</summary>

```python
fg.vectors(
    vecs,
    tip_to_tail=False,
    resultant=False,
    components=False,
    angles=False,
    axes=True,
    notation=True,
    digits=3,
    title=None,
    ax=None,
    figsize=(5.5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.vectors({"a": (3, 1), "b": (1, 2.5), "c": (-2, 1)}, tip_to_tail=True, resultant="R")
```

### `free_body`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/free_body.png" alt="free_body" width="440"></p>

Free-body diagram of a block/circle, optionally on an inclined plane.

**Example** (produces the image above)

```python
fg.free_body(incline=30, friction=True, components=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `forces` | list of `(label, angle_deg[, magnitude])`; magnitudes scale the arrows |
| `incline` | plane angle in degrees (default forces: N, mg) |
| `friction` | add friction on the incline |
| `body` | `"block"` or `"circle"` |
| `components` | resolve the weight along/perpendicular to the plane |

<details><summary>Full signature</summary>

```python
fg.free_body(
    forces=None,
    incline=None,
    friction=False,
    body="block",
    components=False,
    axes=False,
    title=None,
    ax=None,
    figsize=(5.5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.free_body([("N", 90), ("mg", 270), ("F", 0, 2), ("f", 180, 1)])
```

### `pendulum`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/pendulum.png" alt="pendulum" width="440"></p>

Simple pendulum displaced by `angle`, with optional forces (weight, tension, tangential component).

**Example** (produces the image above)

```python
fg.pendulum(30, forces=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `angle` | displacement angle (deg) |
| `length` | string length |
| `forces` | draw forces |
| `trace` | dotted swing arc |
| `labels` | draw θ and L |

<details><summary>Full signature</summary>

```python
fg.pendulum(
    angle=30.0,
    length=2.0,
    forces=False,
    trace=True,
    labels=True,
    title=None,
    ax=None,
    figsize=(4.6, 4.6),
    save=None,
    style=None,
)
```

</details>

### `spring_mass`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/spring_mass.png" alt="spring_mass" width="440"></p>

Horizontal mass–spring system with equilibrium line and displacement; supports a damper and coupled masses.

**Example** (produces the image above)

```python
fg.spring_mass(0.6, damper=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `displacement` | displacement x from equilibrium |
| `masses` | 1 or 2 (coupled oscillators) |
| `damper` | add a dashpot in parallel |

<details><summary>Full signature</summary>

```python
fg.spring_mass(
    displacement=0.5,
    masses=1,
    damper=False,
    friction=True,
    labels=True,
    title=None,
    ax=None,
    figsize=(6.5, 2.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.spring_mass(0.5, masses=2)
```

### `projectile`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/projectile.png" alt="projectile" width="440"></p>

Projectile motion: trajectory, velocity vectors, range R, maximum height H and launch angle.

**Example** (produces the image above)

```python
fg.projectile(20, 50)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `v0` | launch speed |
| `angle` | launch angle (deg) |
| `g` | gravity |
| `h0` | initial height |
| `vectors` | velocity vectors along the path |
| `markers` | range/height dimensions |

<details><summary>Full signature</summary>

```python
fg.projectile(
    v0=20.0,
    angle=45.0,
    g=9.81,
    h0=0.0,
    vectors=True,
    markers=True,
    title=None,
    ax=None,
    figsize=(6.5, 3.6),
    save=None,
    style=None,
)
```

</details>

### `atwood`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/atwood.png" alt="atwood" width="440"></p>

Atwood machine with pulley; mass squares scale with m, acceleration and tension arrows are shown.

**Example** (produces the image above)

```python
fg.atwood(3, 1)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `m1, m2` | masses |
| `labels` | mass labels |
| `forces` | draw m·g, tension and acceleration |

<details><summary>Full signature</summary>

```python
fg.atwood(
    m1=2.0,
    m2=1.0,
    labels=True,
    forces=True,
    title=None,
    ax=None,
    figsize=(3.8, 5),
    save=None,
    style=None,
)
```

</details>

### `collision`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/collision.png" alt="collision" width="440"></p>

1D collision shown before/after, with velocities computed from the coefficient of restitution.

**Example** (produces the image above)

```python
fg.collision(2, 3, 1, -1, e=0.8)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `m1, v1, m2, v2` | masses and initial velocities |
| `e` | restitution (1 elastic, 0 perfectly inelastic) |

<details><summary>Full signature</summary>

```python
fg.collision(
    m1=2.0,
    v1=3.0,
    m2=1.0,
    v2=-1.0,
    e=1.0,
    title=None,
    ax=None,
    figsize=(6.5, 3.3),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.collision(2, 3, 1, -1, e=0)
```

### `orbit`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/orbit.png" alt="orbit" width="440"></p>

Keplerian orbit with both foci, perihelion/aphelion and two equal-area sectors swept in equal times.

**Example** (produces the image above)

```python
fg.orbit(0.6)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `e` | eccentricity |
| `a` | semi-major axis |
| `areas` | shade the equal-area sectors |
| `labels` | annotations |

<details><summary>Full signature</summary>

```python
fg.orbit(
    e=0.6,
    a=1.0,
    areas=True,
    labels=True,
    title=None,
    ax=None,
    figsize=(6, 4.2),
    save=None,
    style=None,
)
```

</details>

### `doppler`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/doppler.png" alt="doppler" width="440"></p>

Wavefronts of a moving source (Doppler effect); for `mach > 1` the Mach cone appears.

**Example** (produces the image above)

```python
fg.doppler(0.5)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `mach` | source speed / wave speed |
| `n` | number of wavefronts |
| `observers` | mark observers A and B |

<details><summary>Full signature</summary>

```python
fg.doppler(
    mach=0.5,
    n=9,
    observers=True,
    title=None,
    ax=None,
    figsize=(6.5, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.doppler(1.6)
```

### `lorentz_force`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/lorentz_force.png" alt="lorentz_force" width="440"></p>

Charged particle in a uniform magnetic field: circular path, velocity and force.

**Example** (produces the image above)

```python
fg.lorentz_force()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `charge` | +1 or −1 |
| `field` | `"out"` (⊙) or `"in"` (⊗) |
| `radius` | orbit radius |
| `grid` | field-symbol density |

<details><summary>Full signature</summary>

```python
fg.lorentz_force(
    charge=1,
    field="out",
    speed=1.0,
    radius=1.0,
    grid=5,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.lorentz_force(charge=-1, field="in")
```

### `phase_portrait`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/phase_portrait.png" alt="phase_portrait" width="440"></p>

Phase portrait (position, velocity) with direction field and trajectories for built-in or custom systems.

**Example** (produces the image above)

```python
fg.phase_portrait("pendulum", damping=0.1)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `system` | `"pendulum"`, `"harmonic"`, `"duffing"`, `"vanderpol"` or a function `f(x, v) -> (dx, dv)` |
| `damping` | damping coefficient |
| `xlim, ylim` | view limits (custom systems) |
| `starts` | list of initial conditions `(x0, v0)` |
| `trajectories` | number of random trajectories |

<details><summary>Full signature</summary>

```python
fg.phase_portrait(
    system="pendulum",
    damping=0.0,
    trajectories=9,
    xlim=None,
    ylim=None,
    starts=None,
    title=None,
    ax=None,
    figsize=(5.5, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.phase_portrait(lambda x, v: (v, -x - 0.2 * v + x**3 / 6), xlim=(-3, 3), ylim=(-3, 3),
                  starts=[(1, 0), (2, 0), (-2, 1)])
```

### `lissajous`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/lissajous.png" alt="lissajous" width="440"></p>

Lissajous curve x = sin(a·t + δ), y = sin(b·t); several curves can be overlaid.

**Example** (produces the image above)

```python
fg.lissajous(3, 2)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `a, b` | frequency ratio |
| `delta` | phase shift (rad) |
| `curves` | list of `(a, b, delta)` to overlay |

<details><summary>Full signature</summary>

```python
fg.lissajous(
    a=3,
    b=2,
    delta=np.pi / 2,
    curves=None,
    title=None,
    ax=None,
    figsize=(4.6, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.lissajous(curves=[(3, 2, 0), (3, 2, 1.5)])
```


## Waves and optics

Waves, geometrical optics, diffraction and spectra.


### `wave`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/wave.png" alt="wave" width="440"></p>

Transverse wave (with wavelength λ, amplitude A and propagation arrow) or longitudinal wave (compressions/rarefactions).

**Example** (produces the image above)

```python
fg.wave()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `amplitude, wavelength` | wave parameters |
| `cycles` | number of cycles drawn |
| `kind` | `"transverse"` or `"longitudinal"` |
| `annotate` | dimension marks |

<details><summary>Full signature</summary>

```python
fg.wave(
    amplitude=1.0,
    wavelength=2.0,
    cycles=2.5,
    kind="transverse",
    annotate=True,
    title=None,
    ax=None,
    figsize=(6.5, 2.7),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.wave(kind="longitudinal")
```

### `standing_wave`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/standing_wave.png" alt="standing_wave" width="440"></p>

Standing waves on a fixed string with nodes and envelopes for several harmonics.

**Example** (produces the image above)

```python
fg.standing_wave()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `harmonics` | tuple of harmonic numbers |
| `nodes` | mark the nodes |
| `envelope` | dashed envelope |

<details><summary>Full signature</summary>

```python
fg.standing_wave(
    harmonics=(1, 2, 3),
    length=1.0,
    nodes=True,
    envelope=True,
    title=None,
    ax=None,
    figsize=(6, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.standing_wave(harmonics=(1, 2, 3, 4))
```

### `snell`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/snell.png" alt="snell" width="440"></p>

Refraction and reflection at an interface (Snell's law). Total internal reflection is detected and the critical angle is printed.

**Example** (produces the image above)

```python
fg.snell(1.0, 1.5, 40)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n1, n2` | refractive indices |
| `theta1` | angle of incidence (deg) |

<details><summary>Full signature</summary>

```python
fg.snell(
    n1=1.0,
    n2=1.5,
    theta1=40.0,
    title=None,
    ax=None,
    figsize=(5.2, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.snell(1.5, 1.0, 50)    # total internal reflection
```

### `lens`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/lens.png" alt="lens" width="440"></p>

Thin lens ray diagram: the three principal rays, image position (real/virtual) and magnification.

**Example** (produces the image above)

```python
fg.lens(2, 5)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `f` | focal length (>0 converging, <0 diverging) |
| `s` | object distance |
| `h` | object height |

<details><summary>Full signature</summary>

```python
fg.lens(
    f=2.0,
    s=5.0,
    h=1.0,
    rays=True,
    title=None,
    ax=None,
    figsize=(7.2, 3.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.lens(f=-2, s=5)      # diverging lens
```

### `mirror`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/mirror.png" alt="mirror" width="440"></p>

Spherical mirror ray diagram (concave `f>0`, convex `f<0`).

**Example** (produces the image above)

```python
fg.mirror(2, 5)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `f` | focal length |
| `s` | object distance |
| `h` | object height |

<details><summary>Full signature</summary>

```python
fg.mirror(
    f=2.0, s=5.0, h=1.0, title=None, ax=None, figsize=(7.2, 3.6), save=None, style=None
)
```

</details>

**More examples**

```python
fg.mirror(f=-2, s=5)
```

### `prism_dispersion`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/prism_dispersion.png" alt="prism_dispersion" width="440"></p>

Dispersion of white light by a prism (rays computed with vector Snell's law).

**Example** (produces the image above)

```python
fg.prism_dispersion()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `apex` | apex angle (deg) |
| `incidence` | angle of incidence (deg) |
| `n_red, n_blue` | refractive index for red and blue |

<details><summary>Full signature</summary>

```python
fg.prism_dispersion(
    apex=60.0,
    incidence=50.0,
    n_red=1.5,
    n_blue=1.54,
    title=None,
    ax=None,
    figsize=(6.4, 4.2),
    save=None,
    style=None,
)
```

</details>

### `diffraction`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/diffraction.png" alt="diffraction" width="440"></p>

Intensity pattern of single-slit diffraction, double slit or a grating of N slits, with envelope and fringe strip.

**Example** (produces the image above)

```python
fg.diffraction(4, 2)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `d_over_a` | slit separation / slit width |
| `slits` | number of slits (1 = single slit) |
| `orders` | range of a·sinθ/λ |
| `envelope` | dashed single-slit envelope |
| `strip` | fringe strip below the curve |

<details><summary>Full signature</summary>

```python
fg.diffraction(
    d_over_a=4.0,
    slits=2,
    orders=4,
    envelope=True,
    strip=True,
    title=None,
    ax=None,
    figsize=(6.5, 3.2),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.diffraction(slits=1)
```

### `spectrum`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/spectrum.png" alt="spectrum" width="440"></p>

Atomic emission/absorption spectrum with true spectral colours.

**Example** (produces the image above)

```python
fg.spectrum("H")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `lines` | `"H"`, `"He"`, `"Na"`, `"Hg"`, `"Ne"`, `"Ar"`, `"continuous"` or a list of wavelengths in nm |
| `kind` | `"emission"` or `"absorption"` |
| `wl_range` | `(λmin, λmax)` in nm |
| `labels` | print the wavelengths |

<details><summary>Full signature</summary>

```python
fg.spectrum(
    lines="H",
    kind="emission",
    wl_range=(380, 760),
    ticks=True,
    labels=True,
    title=None,
    ax=None,
    figsize=(7, 1.9),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.spectrum([450, 520, 589, 650], kind="absorption")
```

### `blackbody`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/blackbody.png" alt="blackbody" width="440"></p>

Planck curves for several temperatures with the Wien displacement locus and the visible band.

**Example** (produces the image above)

```python
fg.blackbody()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `T` | temperatures in K |
| `wien` | dashed locus of the maxima |
| `visible` | shade the visible band |

<details><summary>Full signature</summary>

```python
fg.blackbody(
    T=(3000, 4000, 5000, 6000),
    wien=True,
    visible=True,
    title=None,
    ax=None,
    figsize=(6.2, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.blackbody(T=(2500, 5800))
```


## Thermodynamics and statistical mechanics

Cycles, distributions and lattice models.


### `pv_diagram`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/pv_diagram.png" alt="pv_diagram" width="440"></p>

P–V diagram of an ideal-gas cycle (Carnot, Otto, Diesel, Stirling, Brayton) with numbered states, direction arrows and the shaded work area. Custom cycles are defined from states and processes.

**Example** (produces the image above)

```python
fg.pv_diagram("carnot")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `cycle` | `"carnot"`, `"otto"`, `"diesel"`, `"stirling"` or `"brayton"` |
| `gamma` | adiabatic index |
| `r` | compression ratio (Otto/Diesel) |
| `shade` | shade the enclosed work |
| `states` | custom cycle: list of `(V, P)` |
| `processes` | one per leg: `"isotherm"`, `"adiabat"`, `"isobar"`, `"isochore"` or `"line"` |

<details><summary>Full signature</summary>

```python
fg.pv_diagram(
    cycle="carnot",
    gamma=1.4,
    r=6.0,
    shade=True,
    labels=True,
    states=None,
    processes=None,
    title=None,
    ax=None,
    figsize=(5.2, 4.4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.pv_diagram("otto")
fg.pv_diagram(states=[(1, 4), (2, 4), (3, 1.33), (1.2, 0.8)],
              processes=["isobar", "adiabat", "isotherm", "adiabat"])
```

**Custom cycle**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/pv_custom.png" alt="pv_custom" width="440"></p>

```python
fg.pv_diagram(
    states=[(1, 4), (2, 4), (3, 1.33), (1.2, 0.8)],
    processes=["isobar", "adiabat", "isotherm", "adiabat"],
)
```

### `heat_engine`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/heat_engine.png" alt="heat_engine" width="440"></p>

Schematic of a heat engine, refrigerator or heat pump with arrows proportional to Q and W.

**Example** (produces the image above)

```python
fg.heat_engine()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `kind` | `"engine"`, `"refrigerator"` or `"heat_pump"` |
| `Qh, Qc` | heat exchanged with the hot / cold reservoir |

<details><summary>Full signature</summary>

```python
fg.heat_engine(
    kind="engine",
    Qh=100.0,
    Qc=60.0,
    labels=True,
    title=None,
    ax=None,
    figsize=(3.6, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.heat_engine("refrigerator", Qh=100, Qc=70)
```

### `maxwell_boltzmann`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/maxwell_boltzmann.png" alt="maxwell_boltzmann" width="440"></p>

Maxwell–Boltzmann speed distribution for several temperatures, marking v_p, ⟨v⟩ and v_rms.

**Example** (produces the image above)

```python
fg.maxwell_boltzmann()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `T` | temperatures in K |
| `mass` | molecular mass in u (28 = N₂) |
| `markers` | mark the characteristic speeds of the first curve |

<details><summary>Full signature</summary>

```python
fg.maxwell_boltzmann(
    T=(300, 600, 1200),
    mass=28.0,
    markers=True,
    title=None,
    ax=None,
    figsize=(6, 3.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.maxwell_boltzmann(T=(100, 300, 900), mass=4)
```

### `quantum_statistics`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/quantum_statistics.png" alt="quantum_statistics" width="440"></p>

Mean occupation versus (E − μ)/k_BT for Fermi–Dirac, Bose–Einstein and Maxwell–Boltzmann statistics.

**Example** (produces the image above)

```python
fg.quantum_statistics()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `show` | subset of `("FD", "BE", "MB")` |

<details><summary>Full signature</summary>

```python
fg.quantum_statistics(
    show=("FD", "BE", "MB"),
    title=None,
    ax=None,
    figsize=(5.6, 3.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.quantum_statistics(show=("FD", "MB"))
```

### `fermi_dirac`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/fermi_dirac.png" alt="fermi_dirac" width="440"></p>

Fermi–Dirac function f(E) for several temperatures (in units of T_F).

**Example** (produces the image above)

```python
fg.fermi_dirac()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `T` | temperatures T/T_F (0 = step function) |

<details><summary>Full signature</summary>

```python
fg.fermi_dirac(
    T=(0.0, 0.05, 0.15, 0.3),
    title=None,
    ax=None,
    figsize=(5.4, 3.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.fermi_dirac(T=(0, 0.1, 0.4))
```

### `boltzmann_levels`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/boltzmann_levels.png" alt="boltzmann_levels" width="440"></p>

Energy levels with population bars p_i ∝ g_i·exp(−E_i/k_BT).

**Example** (produces the image above)

```python
fg.boltzmann_levels([0, 1, 2, 3, 4], T=1.5, degeneracy=[1, 3, 5, 3, 1])
```

**Main parameters**

| Parameter | Description |
|---|---|
| `levels` | level energies |
| `T` | temperature (same units as the energies) |
| `degeneracy` | degeneracy g_i of each level |

<details><summary>Full signature</summary>

```python
fg.boltzmann_levels(
    levels=(0, 1, 2, 3, 4),
    T=1.0,
    degeneracy=None,
    title=None,
    ax=None,
    figsize=(5.2, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.boltzmann_levels([0, 1, 2, 3], T=0.8)
```

### `ising`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/ising.png" alt="ising" width="440"></p>

Snapshot of the 2D Ising model (Metropolis, checkerboard updates). The critical temperature is T_c ≈ 2.269 J/k_B.

**Example** (produces the image above)

```python
fg.ising(T=2.27)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `N` | lattice size N×N |
| `T` | temperature in units of J/k_B |
| `J` | coupling |
| `field` | external field |
| `sweeps` | Monte Carlo sweeps |
| `seed` | random seed |

<details><summary>Full signature</summary>

```python
fg.ising(
    N=48,
    T=2.27,
    J=1.0,
    field=0.0,
    sweeps=250,
    seed=1,
    title=None,
    ax=None,
    figsize=(4.6, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.ising(N=64, T=1.5)     # ordered
fg.ising(N=64, T=4.0)     # disordered
```

### `random_walk`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/random_walk.png" alt="random_walk" width="440"></p>

Random walks: 2D on a square lattice, or 1D versus time with the ±√n envelope.

**Example** (produces the image above)

```python
fg.random_walk()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `steps` | number of steps |
| `walkers` | number of walkers |
| `dim` | 1 or 2 |
| `seed` | random seed |

<details><summary>Full signature</summary>

```python
fg.random_walk(
    steps=400,
    walkers=4,
    dim=2,
    seed=3,
    title=None,
    ax=None,
    figsize=(5, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.random_walk(dim=1, steps=600)
```

### `phase_diagram`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/phase_diagram.png" alt="phase_diagram" width="440"></p>

Schematic P–T phase diagram with triple and critical points.

**Example** (produces the image above)

```python
fg.phase_diagram("water")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `substance` | `"generic"`, `"water"` (negative melting slope) or `"co2"` |
| `labels` | phase names |

<details><summary>Full signature</summary>

```python
fg.phase_diagram(
    substance="generic",
    labels=True,
    title=None,
    ax=None,
    figsize=(5.2, 4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.phase_diagram("co2")
```


## Electromagnetism

Fields, circuits and AC analysis.


### `field_lines`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/field_lines.png" alt="field_lines" width="440"></p>

Electric field lines of point charges (integrated numerically), optionally with equipotentials.

**Example** (produces the image above)

```python
fg.field_lines([(2, -1.2, 0), (-1, 1.2, 0)], equipotentials=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `charges` | list of `(q, x, y)` |
| `lines_per_charge` | lines per unit charge |
| `equipotentials` | dashed equipotential contours |
| `extent` | `(x0, x1, y0, y1)` view window |

<details><summary>Full signature</summary>

```python
fg.field_lines(
    charges=((1, -1, 0), (-1, 1, 0)),
    lines_per_charge=14,
    equipotentials=False,
    extent=None,
    title=None,
    ax=None,
    figsize=(5.6, 4.4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.field_lines([(1, 0, 0)])                                  # single charge
fg.field_lines([(1, -1, 0), (1, 1, 0)], equipotentials=True)  # like charges
```

### `magnetic_field`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/magnetic_field.png" alt="magnetic_field" width="440"></p>

Field lines of straight wires perpendicular to the plane (⊙ out, ⊗ in), from presets or explicit wires.

**Example** (produces the image above)

```python
fg.magnetic_field(kind="helmholtz")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `wires` | list of `(I, x, y)`; `I > 0` out of the page |
| `kind` | preset: `"wire"`, `"two_wires"`, `"antiparallel"`, `"helmholtz"`, `"solenoid"` |
| `density` | streamline density |

<details><summary>Full signature</summary>

```python
fg.magnetic_field(
    wires=None,
    kind="two_wires",
    extent=3.0,
    density=0.9,
    title=None,
    ax=None,
    figsize=(5.2, 4.4),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.magnetic_field(wires=[(1, -1, 0), (-1, 1, 0), (1, 0, 1.5)])
```

### `circuit`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/circuit.png" alt="circuit" width="440"></p>

Circuit schematic with resistors, capacitors, inductors, sources, switches, lamps, meters and diodes. Use a simple series/parallel list, or the free mode with explicit coordinates.

**Example** (produces the image above)

```python
fg.circuit(
    ["V=12 V", "S", "R1=100 Ω", ("parallel", [["C=10 µF"], ["L=1 mH", "R2=47 Ω"]])]
)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `elements` | list placed on the top branch; sources (`V`, `AC`) go on the left; `("parallel", [[branch], ...])` for parallel branches |
| `parts` | free mode: list of `(kind, a, b[, label])` or dicts |
| `wires` | free mode: list of polylines `[(x, y), ...]` |
| `nodes` | free mode: junction dots |

<details><summary>Full signature</summary>

```python
fg.circuit(
    elements=None,
    height=2.2,
    spacing=2.1,
    parts=None,
    wires=None,
    nodes=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.circuit(["AC=230 V", "R1=100 Ω", "L=1 mH", "A"])
```

**Free mode**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/circuit_free.png" alt="circuit_free" width="440"></p>

```python
fg.circuit(
    parts=[
        ("V", (0, 0), (0, 3), "V=9 V"),
        ("R", (0, 3), (3, 3), "R1=1 kΩ"),
        ("C", (3, 3), (3, 0), "C=1 µF"),
        dict(kind="D", a=(3, 3), b=(6, 3), label="D1"),
        ("lamp", (6, 3), (6, 0), ""),
    ],
    wires=[[(0, 0), (6, 0)]],
    nodes=[(3, 3), (3, 0)],
)
```

### `phasors`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/phasors.png" alt="phasors" width="440"></p>

Phasor diagram of a series RLC circuit (voltages or impedances) with the phase angle φ.

**Example** (produces the image above)

```python
fg.phasors()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `R, XL, XC` | resistance and reactances |
| `kind` | `"voltage"` or `"impedance"` |

<details><summary>Full signature</summary>

```python
fg.phasors(
    R=3.0,
    XL=5.0,
    XC=1.5,
    kind="voltage",
    title=None,
    ax=None,
    figsize=(5, 4.2),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.phasors(R=4, XL=2, XC=5, kind="impedance")
```

### `em_wave`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/em_wave.png" alt="em_wave" width="440"></p>

Plane electromagnetic wave: E (vertical) and B (horizontal) in phase, propagating along x.

**Example** (produces the image above)

```python
fg.em_wave()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `cycles` | number of wavelengths |

<details><summary>Full signature</summary>

```python
fg.em_wave(
    cycles=2.0,
    polarization="linear",
    title=None,
    ax=None,
    figsize=(6.5, 3.6),
    save=None,
    style=None,
)
```

</details>


## Quantum physics

Wavefunctions, scattering, atoms and energy-level diagrams. Natural units (ħ = m = 1) unless stated.


### `particle_in_box`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/particle_in_box.png" alt="particle_in_box" width="440"></p>

Infinite square well: levels E_n ∝ n² with the wavefunctions (or probability densities) shifted to their energies.

**Example** (produces the image above)

```python
fg.particle_in_box()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n_max` | number of states |
| `density` | plot \|ψ\|² instead of ψ |
| `scale` | amplitude of the plotted functions |

<details><summary>Full signature</summary>

```python
fg.particle_in_box(
    n_max=4,
    density=False,
    scale=0.45,
    title=None,
    ax=None,
    figsize=(5.4, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.particle_in_box(n_max=5, density=True)
```

### `schrodinger`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/schrodinger.png" alt="schrodinger" width="440"></p>

Bound states of any 1D potential, computed by finite-difference diagonalisation (ħ = m = 1).

**Example** (produces the image above)

```python
fg.schrodinger("double")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `potential` | `"harmonic"`, `"finite"`, `"double"`, `"morse"`, `"step"`, `"triangular"`, `"lattice"` or a function `V(x)` |
| `n_states` | number of states |
| `x_range` | `(x0, x1)` for custom potentials |
| `density` | plot \|ψ\|² |
| `E_max` | upper energy limit of the plot |

<details><summary>Full signature</summary>

```python
fg.schrodinger(
    potential="harmonic",
    n_states=5,
    x_range=None,
    scale=0.9,
    density=False,
    E_max=None,
    title=None,
    ax=None,
    figsize=(6, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
import numpy as np
fg.schrodinger(lambda x: 0.5 * x**2 + 0.3 * x**4, x_range=(-4, 4), n_states=4)
```

### `tunneling`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/tunneling.png" alt="tunneling" width="440"></p>

Scattering by a rectangular barrier computed exactly by matching conditions: Re ψ, |ψ|² and the transmission coefficient T (ħ = m = 1).

**Example** (produces the image above)

```python
fg.tunneling()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `E` | particle energy |
| `V0` | barrier height |
| `width` | barrier width |
| `show_density` | dashed \|ψ\|² |

<details><summary>Full signature</summary>

```python
fg.tunneling(
    E=2.0,
    V0=4.0,
    width=1.5,
    show_density=True,
    title=None,
    ax=None,
    figsize=(6.6, 3.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.tunneling(E=5, V0=4)      # above the barrier
```

### `wavepacket`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/wavepacket.png" alt="wavepacket" width="440"></p>

Gaussian wave packet: Re ψ, envelope and probability density.

**Example** (produces the image above)

```python
fg.wavepacket()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `k0` | central wave number |
| `sigma` | width |
| `envelope` | dashed envelope |
| `density` | probability density |

<details><summary>Full signature</summary>

```python
fg.wavepacket(
    k0=6.0,
    sigma=1.0,
    envelope=True,
    density=True,
    title=None,
    ax=None,
    figsize=(6.2, 3.0),
    save=None,
    style=None,
)
```

</details>

### `hydrogen_orbital`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/hydrogen_orbital.png" alt="hydrogen_orbital" width="440"></p>

Real hydrogen orbital ψ_nlm on a plane containing the z axis. Colours encode the sign of ψ; in outline mode solid/dashed contours are used.

**Example** (produces the image above)

```python
fg.hydrogen_orbital(3, 2, 0)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n, l, m` | quantum numbers (0 ≤ l < n, \|m\| ≤ l) |
| `kind` | `"wavefunction"` (sign) or `"density"` (\|ψ\|²) |
| `extent` | half-width of the window in Bohr radii |

<details><summary>Full signature</summary>

```python
fg.hydrogen_orbital(
    n=3,
    l=2,
    m=0,
    kind="wavefunction",
    extent=None,
    title=None,
    ax=None,
    figsize=(4.8, 4.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.hydrogen_orbital(2, 1, 1)
fg.hydrogen_orbital(3, 1, 0, kind="density")
```

### `bloch_sphere`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/bloch_sphere.png" alt="bloch_sphere" width="440"></p>

Bloch sphere of a qubit with state vector, projection and angles θ, φ.

**Example** (produces the image above)

```python
fg.bloch_sphere()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `theta, phi` | polar and azimuthal angles (rad) |
| `state` | alternatively `(alpha, beta)` amplitudes |
| `labels` | kets \|0⟩, \|1⟩, \|+⟩, \|+i⟩ |
| `elev, azim` | view angles |

<details><summary>Full signature</summary>

```python
fg.bloch_sphere(
    theta=np.pi / 3,
    phi=np.pi / 4,
    state=None,
    labels=True,
    elev=18,
    azim=-55,
    title=None,
    ax=None,
    figsize=(4.8, 4.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.bloch_sphere(state=(1, 1j))
```

### `bohr_atom`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/bohr_atom.png" alt="bohr_atom" width="440"></p>

Bohr model with n² orbits and a transition showing the emitted/absorbed photon and its wavelength.

**Example** (produces the image above)

```python
fg.bohr_atom()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n_max` | number of orbits |
| `transition` | `(n_initial, n_final)`; initial > final is emission |
| `Z` | nuclear charge |
| `labels` | orbit labels |

<details><summary>Full signature</summary>

```python
fg.bohr_atom(
    n_max=4,
    transition=(3, 2),
    Z=1,
    labels=True,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.bohr_atom(transition=(2, 4))      # absorption
```

### `energy_levels`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/energy_levels.png" alt="energy_levels" width="440"></p>

Generic energy-level diagram with transitions; each level can carry its own style, degeneracy and electrons.

**Example** (produces the image above)

```python
fg.energy_levels({"n=1": -13.6, "n=2": -3.4, "n=3": -1.51}, [("n=1", "n=3", "hν")])
```

**Main parameters**

| Parameter | Description |
|---|---|
| `levels` | dict `{name: E}` or list; a value may be a dict `{"E", "color", "label", "deg", "electrons"}` |
| `transitions` | list of `(from, to[, label])`; up = primary colour, down = secondary |
| `unit` | energy unit string |
| `values` | print the energies |
| `ylabel` | axis label |

<details><summary>Full signature</summary>

```python
fg.energy_levels(
    levels,
    transitions=None,
    unit="eV",
    values=True,
    ylabel="E",
    color=None,
    digits=4,
    title=None,
    ax=None,
    figsize=(5.5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.energy_levels({"1s": {"E": -13.6, "electrons": "ud"}, "2p": {"E": -3.4, "deg": 3}, "3d": -1.5},
                  [("1s", "3d", "hν")])
```

### `hydrogen_levels`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/hydrogen_levels.png" alt="hydrogen_levels" width="440"></p>

Levels of a hydrogen-like atom (E_n = −13.6 Z²/n² eV); transitions are labelled with their wavelength.

**Example** (produces the image above)

```python
fg.hydrogen_levels(5, [(3, 2), (4, 2), (5, 2)])
```

**Main parameters**

| Parameter | Description |
|---|---|
| `n_max` | highest level |
| `transitions` | list of `(n_i, n_f)` |
| `Z` | nuclear charge |
| `series` | draw the Lyman/Balmer/Paschen series |
| `values` | print energies |

<details><summary>Full signature</summary>

```python
fg.hydrogen_levels(
    n_max=6,
    transitions=None,
    Z=1,
    series=False,
    values=True,
    title=None,
    ax=None,
    figsize=(5.5, 6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.hydrogen_levels(6, series=True)
```

### `orbitals`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/orbitals.png" alt="orbitals" width="440"></p>

Orbital (box) diagram with spin arrows following Hund's rule. From an element, a configuration string, or fully explicit boxes.

**Example** (produces the image above)

```python
fg.orbitals("O")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `spec` | atomic number, symbol (`"Fe"`), configuration (`"1s2 2s2 2p4"`) or a dict `{"2p": ["ud", "u", "u"]}` |
| `valence_only` | show only the valence shell |

<details><summary>Full signature</summary>

```python
fg.orbitals(
    spec, valence_only=False, title=None, ax=None, figsize=None, save=None, style=None
)
```

</details>

**More examples**

```python
fg.orbitals("Fe", valence_only=True)
print(fg.electron_configuration("Cu"))
```

**Explicit boxes**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/orbitals_explicit.png" alt="orbitals_explicit" width="440"></p>

```python
fg.orbitals(
    {"1s": ["ud"], "2s": ["ud"], "2p": ["ud", "u", "u"], "3d": ["u", "u", "", "", ""]}
)
```


## Solid state

Lattices, crystals, reciprocal space, bands, semiconductors, phonons and diffraction.


### `lattice2d`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/lattice2d.png" alt="lattice2d" width="440"></p>

2D Bravais lattices (square, rectangular, hexagonal, oblique, honeycomb) with primitive cell, vectors and Wigner–Seitz cell. Fully explicit lattices are defined with `a1`, `a2` and `basis`.

**Example** (produces the image above)

```python
fg.lattice2d("honeycomb")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `kind` | `"square"`, `"rectangular"`, `"hexagonal"`, `"oblique"`, `"honeycomb"` |
| `a, b, gamma` | lattice parameters (b, γ for rectangular/oblique) |
| `n` | extent in cells |
| `cell, vectors, wigner_seitz` | toggles |
| `a1, a2` | explicit primitive vectors |
| `basis` | list of `(species, (f1, f2))` fractional positions |
| `bonds` | join atoms closer than this distance |

<details><summary>Full signature</summary>

```python
fg.lattice2d(
    kind="hexagonal",
    a=1.0,
    b=None,
    gamma=None,
    n=3,
    cell=True,
    vectors=True,
    wigner_seitz=False,
    bonds=None,
    a1=None,
    a2=None,
    basis=None,
    title=None,
    ax=None,
    figsize=(5.4, 4.6),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.lattice2d("hexagonal", wigner_seitz=True)
```

**Explicit lattice**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/lattice2d_custom.png" alt="lattice2d_custom" width="440"></p>

```python
fg.lattice2d(
    a1=(1, 0), a2=(0.3, 1.1), basis=[("Na", (0, 0)), ("Cl", (0.5, 0.5))], bonds=0.8
)
```

### `crystal`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/crystal.png" alt="crystal" width="440"></p>

3D unit cells: sc, bcc, fcc, diamond, zincblende, NaCl, CsCl, hcp — or any cell (even triclinic) from explicit atoms.

**Example** (produces the image above)

```python
fg.crystal("diamond")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `kind` | built-in structure name |
| `species` | names of species A/B for the legend |
| `bonds` | `True`/`False` or (explicit mode) list of `(sp_a, sp_b, d_max)` |
| `atom_size` | size multiplier |
| `atoms` | explicit: list of `(species, (fx, fy, fz))` in fractional coordinates |
| `cell` | explicit: `(a, b, c)` |
| `angles` | explicit: `(alpha, beta, gamma)` in degrees |
| `radii` | explicit: relative radius per species |

<details><summary>Full signature</summary>

```python
fg.crystal(
    kind="fcc",
    species=("A", "B"),
    bonds=None,
    atom_size=1.0,
    atoms=None,
    cell=(1, 1, 1),
    angles=(90, 90, 90),
    radii=None,
    elev=20,
    azim=-60,
    title=None,
    ax=None,
    figsize=(4.8, 4.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.crystal("nacl", species=("Na", "Cl"))
```

**Explicit cell**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/crystal_custom.png" alt="crystal_custom" width="440"></p>

```python
fg.crystal(
    atoms=[
        ("Ti", (0, 0, 0)),
        ("Ti", (0.5, 0.5, 0.5)),
        ("O", (0.3, 0.3, 0)),
        ("O", (0.7, 0.7, 0)),
        ("O", (0.8, 0.2, 0.5)),
        ("O", (0.2, 0.8, 0.5)),
    ],
    cell=(4.59, 4.59, 2.96),
    radii={"Ti": 1.3, "O": 0.8},
    bonds=[("Ti", "O", 2.1)],
)
```

### `brillouin_zone`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/brillouin_zone.png" alt="brillouin_zone" width="440"></p>

First Brillouin zone with high-symmetry points and the Γ→…→Γ path (2D: square, hexagonal2d; 3D: sc, fcc, bcc, hcp).

**Example** (produces the image above)

```python
fg.brillouin_zone("fcc")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `kind` | `"square"`, `"hexagonal2d"`, `"sc"`, `"fcc"`, `"bcc"`, `"hcp"` |
| `points` | label the symmetry points |
| `path` | draw the path |

<details><summary>Full signature</summary>

```python
fg.brillouin_zone(
    kind="fcc",
    points=True,
    path=True,
    elev=20,
    azim=-60,
    title=None,
    ax=None,
    figsize=(4.8, 4.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.brillouin_zone("hexagonal2d")
fg.brillouin_zone("bcc")
```

### `band_structure`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/band_structure.png" alt="band_structure" width="440"></p>

Band structure of simple models: free / nearly-free electron, tight-binding, Kronig–Penney and graphene — or your own functions E(k).

**Example** (produces the image above)

```python
fg.band_structure("graphene")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `model` | `"free_electron"`, `"tight_binding"`, `"kronig_penney"`, `"graphene"` |
| `gap` | gap for the nearly-free-electron model |
| `n_bands` | bands to draw |
| `P` | Kronig–Penney strength |
| `t` | hopping energy |
| `bands` | custom list of functions/arrays E(k) |
| `k_range` | k interval for custom bands |
| `ticks` | dict `{k: label}` for the k axis |

<details><summary>Full signature</summary>

```python
fg.band_structure(
    model="tight_binding",
    gap=0.0,
    n_bands=4,
    P=3.0,
    t=1.0,
    bands=None,
    k_range=(-1, 1),
    ticks=None,
    title=None,
    ax=None,
    figsize=(5.4, 4.0),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.band_structure("nearly_free", gap=1.2)
```

### `band_diagram`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/band_diagram.png" alt="band_diagram" width="440"></p>

Schematic band diagrams (VB, CB, E_g, E_F) for metals, semiconductors, insulators and doped semiconductors; several panels at once.

**Example** (produces the image above)

```python
fg.band_diagram()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `kind` | string or list: `"metal"`, `"semiconductor"`, `"insulator"`, `"n-type"`, `"p-type"` |

<details><summary>Full signature</summary>

```python
fg.band_diagram(
    kind=("metal", "semiconductor", "insulator"),
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.band_diagram(["n-type", "p-type"])
```

### `pn_junction`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/pn_junction.png" alt="pn_junction" width="440"></p>

Band bending of an abrupt p–n junction at equilibrium, forward or reverse bias.

**Example** (produces the image above)

```python
fg.pn_junction(0.3)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `bias` | applied voltage (> 0 forward) |
| `Eg` | band gap |

<details><summary>Full signature</summary>

```python
fg.pn_junction(
    bias=0.0, Eg=1.2, title=None, ax=None, figsize=(6.4, 3.8), save=None, style=None
)
```

</details>

**More examples**

```python
fg.pn_junction(bias=0)
fg.pn_junction(bias=0.4)
```

### `dos`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/dos.png" alt="dos" width="440"></p>

Density of states of free-electron gases in 3D, 2D, 1D and 0D, with optional filling up to E_F.

**Example** (produces the image above)

```python
fg.dos(fermi=0.5)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `dim` | int or tuple of dimensions to show (several panels) |
| `fermi` | Fermi energy (fills below it) |

<details><summary>Full signature</summary>

```python
fg.dos(
    dim=(3, 2, 1, 0),
    fermi=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.dos(dim=3, fermi=0.5)
```

### `phonons`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/phonons.png" alt="phonons" width="440"></p>

Phonon dispersion of a linear chain: acoustic branch (monoatomic) or acoustic + optical with a gap (diatomic).

**Example** (produces the image above)

```python
fg.phonons()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `model` | `"monoatomic"` or `"diatomic"` |
| `mass_ratio` | m₂/m₁ |
| `annotate` | branch labels and gap |

<details><summary>Full signature</summary>

```python
fg.phonons(
    model="diatomic",
    mass_ratio=2.0,
    annotate=True,
    title=None,
    ax=None,
    figsize=(5.4, 4.0),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.phonons("monoatomic")
```

### `bragg`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/bragg.png" alt="bragg" width="440"></p>

Bragg diffraction from lattice planes with incident/reflected rays, spacing d and the condition 2d sinθ = nλ.

**Example** (produces the image above)

```python
fg.bragg()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `theta` | glancing angle (deg) |
| `planes` | number of planes |

<details><summary>Full signature</summary>

```python
fg.bragg(
    theta=30.0, planes=4, title=None, ax=None, figsize=(6, 4.2), save=None, style=None
)
```

</details>

**More examples**

```python
fg.bragg(theta=40, planes=3)
```


## Particles, relativity and nuclear

Feynman diagrams, spacetime diagrams and nuclear data.


### `feynman`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/feynman.png" alt="feynman" width="440"></p>

Feynman diagrams from presets, or fully explicit with named vertices, fermion/photon/boson/gluon/scalar lines (straight or curved), loops, hadron blobs and momentum labels. Time runs to the right.

**Example** (produces the image above)

```python
fg.feynman("annihilation")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `diagram` | preset: `"ee_scattering"`, `"annihilation"`, `"compton"`, `"beta_decay"`, `"qed_vertex"`, `"gluon_exchange"`, `"higgs"` |
| `vertices` | dict `{name: (x, y)}` |
| `lines` | tuples `(a, b, type, label)` or dicts with `a, b, t, label, color, bend, momentum, label_side, label_offset` |
| `loops` | list of dicts `{t, center, r, label, color}` |
| `blobs` | list of dicts `{pos, r, label, fill, hatch}` |
| `texts` | list of `{pos, s}` |
| `vertex_dots` | `True`, `False` or a list of vertex names |
| `time_axis` | draw the time arrow |

<details><summary>Full signature</summary>

```python
fg.feynman(
    diagram="ee_scattering",
    vertices=None,
    lines=None,
    loops=None,
    blobs=None,
    texts=None,
    vertex_dots=True,
    time_axis=True,
    title=None,
    ax=None,
    figsize=(5.6, 3.8),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.feynman("compton")
```

**Explicit diagram**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/feynman_custom.png" alt="feynman_custom" width="440"></p>

```python
fg.feynman(
    vertices={"a": (0, 1.4), "b": (1.6, 0), "c": (3.2, 1.4), "d": (1.6, -1.6)},
    lines=[
        ("a", "b", "fermion", "$e^-$"),
        ("b", "c", "photon", "$\\gamma$"),
        ("b", "d", "antifermion", "$e^+$"),
        dict(a="c", b=(4.6, 2.4), t="fermion", label="q", bend=0.25, momentum="p"),
        dict(a="c", b=(4.6, 0.3), t="gluon", label="g"),
    ],
    loops=[dict(t="photon", center=(0.4, -1.0), r=0.4)],
    blobs=[dict(pos=(-0.5, -0.2), r=0.45, label="p")],
)
```

### `spacetime`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/spacetime.png" alt="spacetime" width="440"></p>

Minkowski diagram with the light cone, invariant hyperbolas and the axes of a boosted observer.

**Example** (produces the image above)

```python
fg.spacetime(0.5, events={"A": (0, 0), "B": (1.5, 2.5)})
```

**Main parameters**

| Parameter | Description |
|---|---|
| `beta` | v/c of the boosted frame |
| `events` | dict `{name: (x, ct)}` |
| `light_cone` | draw the cone |
| `hyperbolas` | invariant hyperbolas |
| `boosted` | boosted axes x', ct' |
| `extent` | half-size of the window |

<details><summary>Full signature</summary>

```python
fg.spacetime(
    beta=0.5,
    events=None,
    light_cone=True,
    hyperbolas=True,
    boosted=True,
    extent=4.0,
    title=None,
    ax=None,
    figsize=(5, 5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.spacetime(beta=0.8, events={"A": (0, 0), "B": (1, 3)})
```

### `radioactive_decay`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/radioactive_decay.png" alt="radioactive_decay" width="440"></p>

Exponential decay law with half-life markers and the mean lifetime τ.

**Example** (produces the image above)

```python
fg.radioactive_decay()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `half_life` | T½ |
| `N0` | initial amount |
| `n_half` | number of half-lives marked |
| `show_mean_life` | mark τ = T½/ln 2 |

<details><summary>Full signature</summary>

```python
fg.radioactive_decay(
    half_life=1.0,
    N0=1.0,
    n_half=5,
    show_mean_life=True,
    title=None,
    ax=None,
    figsize=(5.6, 3.8),
    save=None,
    style=None,
)
```

</details>

### `binding_energy`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/binding_energy.png" alt="binding_energy" width="440"></p>

Binding energy per nucleon versus mass number (semi-empirical mass formula) with key nuclei and the fusion/fission regions.

**Example** (produces the image above)

```python
fg.binding_energy()
```

**Main parameters**

| Parameter | Description |
|---|---|
| `mark` | label ²H, ⁴He, ¹²C, ¹⁶O, ⁵⁶Fe, ²³⁵U |
| `fusion_fission` | annotate fusion and fission |

<details><summary>Full signature</summary>

```python
fg.binding_energy(
    mark=True,
    fusion_fission=True,
    title=None,
    ax=None,
    figsize=(6.2, 3.9),
    save=None,
    style=None,
)
```

</details>


## Chemistry

Molecules and electronic structure (see also `orbitals` and `energy_levels`).


### `molecule`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/molecule.png" alt="molecule" width="440"></p>

2D molecules from a built-in library (name or formula), from SMILES (needs RDKit) or fully explicit atoms and bonds. Skeletal and ball-and-stick modes.

**Example** (produces the image above)

```python
fg.molecule("aspirin", formula=True)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `spec` | library name/formula, SMILES string, dict or `Molecule` |
| `mode` | `"skeletal"` or `"ball"` |
| `hydrogens` | draw all hydrogens explicitly |
| `show_carbons` | label carbons |
| `rotate, flip` | rotation in degrees / mirror |
| `bond_length` | bond length in inches (overall size) |
| `formula` | print the molecular formula |
| `atoms, bonds` | explicit molecule (see [Explicit molecules](#explicit-molecules)) |

<details><summary>Full signature</summary>

```python
fg.molecule(
    spec=None,
    mode="skeletal",
    hydrogens=False,
    show_carbons=False,
    rotate=0.0,
    flip=False,
    bond_length=0.8,
    formula=False,
    atoms=None,
    bonds=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.molecule("aspirin", formula=True)
fg.molecule("Cn1cnc2c1c(=O)n(C)c(=O)n2C", mode="ball")     # caffeine from SMILES (needs rdkit)
```

**Explicit molecule**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/molecule_explicit.png" alt="molecule_explicit" width="440"></p>

```python
fg.molecule(
    atoms={
        "c1": ("C", 0, 0),
        "c2": ("C", 0.87, 0.5),
        "c3": ("C", 1.73, 0),
        "o": ("O", 0.87, 1.5, {"label": "OH", "color": "secondary", "lone": 2}),
        "n": ("N", 2.6, 0.5, {"color": "primary", "label": "NH$_3^+$"}),
        "cl": ("Cl", -0.87, 0.5, {"lone": 3}),
    },
    bonds=[
        ("c1", "c2"),
        ("c2", "c3"),
        ("c2", "o", 1, "wedge"),
        ("c3", "n", 1, "dash"),
        ("c1", "cl", 1, "wavy"),
    ],
)
```


## Diagrams

Flowcharts.


### `flowchart`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/flowchart.png" alt="flowchart" width="440"></p>

Mini flowcharts: a linear list of steps (with decisions, side branches and loops) or an explicit graph with positioned nodes and routed edges.

**Example** (produces the image above)

```python
fg.flowchart(
    ["Start", "Measure", {"text": "Stable?", "kind": "decision", "no": 1}, "End"]
)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `steps` | list of `str`, `(text, kind)` or dicts `{text, kind, no, color}` |
| `direction` | `"down"` or `"right"` |
| `terminals` | first/last step as start/end |
| `wrap` | characters per line |
| `labels` | `(yes_text, no_text)` |
| `nodes` | graph mode: dict `{id: text \| (text, kind, (col, row)) \| dict}` |
| `edges` | graph mode: `(a, b[, label])` or dicts with `via`, `style`, `color` |

<details><summary>Full signature</summary>

```python
fg.flowchart(
    steps=None,
    direction="down",
    terminals=True,
    wrap=20,
    fontsize=10.5,
    gap=0.55,
    labels=("Yes", "No"),
    nodes=None,
    edges=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.flowchart(["Read data", "Filter noise",
              {"text": "Converged?", "kind": "decision", "no": 1},
              "Save results"], direction="right")
```

**Graph mode**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/flowchart_graph.png" alt="flowchart_graph" width="440"></p>

```python
fg.flowchart(
    nodes={
        "start": ("Start", "start", (0, 0)),
        "measure": ("Measure T", "process", (0, 1)),
        "stable": ("T stable?", "decision", (0, 2)),
        "wait": ("Wait 5 min", "process", (1.4, 2)),
        "log": ("Log", "io", (0, 3)),
        "stop": ("End", "end", (0, 4)),
    },
    edges=[
        ("start", "measure"),
        ("measure", "stable"),
        ("stable", "log", "Yes"),
        ("stable", "wait", "No"),
        dict(a="wait", b="measure", via=[(1.4, 1)], style="dashed"),
        ("log", "stop"),
    ],
)
```


## Music

Keyboard, fretted instruments, notation and theory.


### `piano`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/piano.png" alt="piano" width="440"></p>

Piano keyboard with highlighted notes, chords, scales or exact pressed keys, custom key colours and labels.

**Example** (produces the image above)

```python
fg.piano(pressed="C4 E4 G4 Bb4")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `start, end, octaves` | range of the keyboard (`start` omitted + `pressed` → automatic range) |
| `notes` | list or dict of notes (without octave = every octave) |
| `chord` | e.g. `"Cmaj7"` |
| `scale` | e.g. `"D dorian"` |
| `pressed` | EXACT keys: `"C4 E4 G4"`, list, MIDI numbers or dict of groups |
| `key_numbers` | 88-key numbers (1 = A0, 40 = middle C) |
| `key_colors` | dict `{note: colour}` |
| `key_labels` | dict `{note: text}` |
| `labels` | `"auto"`, `None`, `"c"`, `"white"`, `"all"`, `"highlighted"` |
| `flats` | flat names instead of sharps |
| `legend` | legend for grouped highlights |

<details><summary>Full signature</summary>

```python
fg.piano(
    start=None,
    end=None,
    octaves=2,
    notes=None,
    chord=None,
    scale=None,
    pressed=None,
    key_numbers=None,
    labels="auto",
    flats=False,
    key_width=0.38,
    legend=True,
    key_colors=None,
    key_labels=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.piano("C4", octaves=2, chord="Cmaj7")
fg.piano("A3", "A5", scale="A minor")
fg.piano(pressed={"left hand": "C3 G3", "right hand": "E4 C5"})
```

**Custom key colours and labels**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/piano_custom.png" alt="piano_custom" width="440"></p>

```python
fg.piano(
    pressed="C4 E4 G4",
    key_colors={"C4": "secondary"},
    key_labels={"C4": "1", "E4": "3", "G4": "5"},
)
```

### `guitar_chord`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/guitar_chord.png" alt="guitar_chord" width="440"></p>

Chord box diagram for guitar, bass, ukulele and other fretted instruments.

**Example** (produces the image above)

```python
fg.guitar_chord("x32010", fingers="x32010", name="C")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `frets` | `"x32010"` or a list (`None`/`"x"` = muted, 0 = open) |
| `fingers` | finger numbers per string |
| `barre` | `(fret, first_string, last_string)` |
| `name` | chord name |
| `tuning` | `"guitar"`, `"dropd"`, `"bass"`, `"bass5"`, `"ukulele"`, `"mandolin"`, `"violin"`, `"cello"`, `"banjo"` or a list of notes |
| `n_frets` | frets shown |
| `show_notes` | note names under each string |

<details><summary>Full signature</summary>

```python
fg.guitar_chord(
    frets,
    fingers=None,
    barre=None,
    name=None,
    tuning="guitar",
    n_frets=5,
    show_notes=False,
    flats=False,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.guitar_chord("133211", fingers="134211", barre=(1, 1, 6), name="F", show_notes=True)
```

### `fretboard`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/fretboard.png" alt="fretboard" width="440"></p>

Fretboard showing the notes of a scale, a chord, a list of notes or explicit dots.

**Example** (produces the image above)

```python
fg.fretboard(scale="A minor pentatonic")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `notes, chord, scale` | what to display (pitch classes, or exact notes with octave) |
| `root` | root note (highlighted) |
| `tuning` | see `guitar_chord` |
| `frets` | number of frets |
| `labels` | `"note"`, `"degree"` or `None` |
| `left_handed` | mirror the neck |
| `dots` | explicit: `[(string, fret, label, colour), ...]` (string 1 = highest) |

<details><summary>Full signature</summary>

```python
fg.fretboard(
    notes=None,
    chord=None,
    scale=None,
    root=None,
    tuning="guitar",
    frets=12,
    labels="note",
    flats=False,
    left_handed=False,
    dots=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.fretboard(chord="G7", tuning="ukulele", frets=7, labels="degree")
```

**Explicit dots**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/fretboard_dots.png" alt="fretboard_dots" width="440"></p>

```python
fg.fretboard(
    dots=[(6, 3, "1", "secondary"), (5, 2, "3"), (4, 0, "5"), (3, 0), (2, 1), (1, 0)],
    frets=5,
)
```

### `staff`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/staff.png" alt="staff" width="440"></p>

Music staff with treble/bass clefs, key and time signatures, rests, chords, ties, slurs, beams, dynamics, chord symbols, lyrics and multiple staves. See the [notation syntax](#staff-notation-syntax).

**Example** (produces the image above)

```python
fg.staff(
    [
        "G4:e",
        "A4",
        "B4",
        "C5",
        "D5:q",
        {"pitch": "B4", "dyn": "mf", "chord": "G"},
        "G4:h~",
        "G4:q",
        "r:q",
        ["G4", "B4", "D5"],
    ],
    key="G",
    time="4/4",
    tempo="♩ = 96",
)
```

**Main parameters**

| Parameter | Description |
|---|---|
| `notes` | list of events (see syntax) |
| `clef` | `"treble"` or `"bass"` |
| `key` | number of accidentals (+ sharps, − flats) or a key name (`"G"`, `"Bb"`, `"Em"`) |
| `time` | `"4/4"`, `"6/8"`, `"C"`... |
| `staves` | list of `dict(clef=..., notes=[...])` for a grand staff |
| `tempo` | tempo text above the first bar |
| `slurs` | list of `(i, j)` event indices |
| `size` | inches per staff space (scales everything) |
| `beam_group` | beats per beam group |

<details><summary>Full signature</summary>

```python
fg.staff(
    notes=None,
    clef="treble",
    key=0,
    time=None,
    staves=None,
    tempo=None,
    slurs=None,
    size=0.2,
    beam_group=None,
    title=None,
    ax=None,
    figsize=None,
    save=None,
    style=None,
)
```

</details>

**Grand staff**

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/staff_grand.png" alt="staff_grand" width="440"></p>

```python
fg.staff(
    staves=[
        dict(clef="treble", notes=[["C5", "E5", "G5"], ["D5", "F5", "A5"], "E5:h"]),
        dict(clef="bass", notes=["C3:h", "G2:h"]),
    ],
    time="4/4",
    key=-2,
)
```

### `circle_of_fifths`

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/circle_of_fifths.png" alt="circle_of_fifths" width="440"></p>

Circle of fifths with major and relative minor keys, key signatures, and the chosen key with its neighbours highlighted.

**Example** (produces the image above)

```python
fg.circle_of_fifths("D")
```

**Main parameters**

| Parameter | Description |
|---|---|
| `key` | major key to highlight (`"C"`, `"Bb"`, `"F#"`...) |
| `signatures` | show the number of sharps/flats |

<details><summary>Full signature</summary>

```python
fg.circle_of_fifths(
    key="C",
    signatures=True,
    title=None,
    ax=None,
    figsize=(5.5, 5.5),
    save=None,
    style=None,
)
```

</details>

**More examples**

```python
fg.circle_of_fifths("Eb")
```


## Sketch: explicit 2D scenes

`fg.Sketch` is a small scene builder for anything that is not covered by a ready-made figure: define **named points**,
then add elements that refer to them (or to raw coordinates). Methods are chainable. Render the scene with `fg.sketch(sk)`
or use it as `extra=sk` on top of any other figure.

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/sketch.png" alt="sketch" width="480"></p>

```python
sk = fg.Sketch()
sk.point("A", 0, 0, label=True).point("B", 4, 0, label=True).point("C", 1.5, 3, label=True)
sk.polygon(["A", "B", "C"], fill="primary").angle("A", "B", "C", label=r"$\alpha$", radius=0.5)
sk.dim("A", "B", "c = 4 cm", offset=-0.7).arrow((1.8, 1.0), (1.8, -0.2), label=r"$\vec F$", color="secondary")
sk.spring((5.5, 0), (5.5, 2.2)).ground(5, 6, 0).wave((6.5, 1), (9, 1)).box((8, 0.5), 1.4, 0.7, text="m")
fg.sketch(sk)
```

| Method | Draws | Main arguments |
|---|---|---|
| `point(name, x, y, label=None, dot=True, color="ink")` | named point (and optional label) | `label=True` uses the name; `label_angle` |
| `line(a, b, style="solid", color, lw, label)` | segment | `style`: `solid`, `dashed`, `dotted`, `dashdot` |
| `polyline(points, closed=False, fill=None, smooth=False)` | open/closed polyline | |
| `polygon(points, fill="primary")` | filled polygon | |
| `curve(points)` | smooth spline through points | |
| `arrow(a, b, label=None, color="ink", both=False)` | arrow | `style`, `label_offset` |
| `circle(center, r, fill=None)` / `ellipse(center, a, b, angle)` | circle / ellipse | |
| `arc(center, r, a0, a1, label=None)` | arc between angles (deg) | |
| `angle(vertex, p1, p2, label=None, radius=0.35)` | angle marker (square if right) | `right_angle`, `ccw` |
| `dim(a, b, text, offset=0.4)` | technical dimension line | `side` |
| `text(pos, s, fs=12, ha, va, rotation, bg=False)` | text | |
| `dot(pos, r=0.07)` | filled dot | |
| `rect(corner, w, h, fill, text)` / `box(center, w, h, text)` | rectangle / labelled box | `round` |
| `spring(a, b, n=8, w=0.2)` | spring | |
| `wave(a, b, amp, wl)` / `coil(a, b)` | wavy line (photon, wave) / spiral (gluon) | |
| `ground(x0, x1, y)` / `wall(x, y0, y1, side)` | hatched ground / wall | |
| `axes(origin, length, labels)` | small coordinate axes | |

Colours are `"ink"`, `"primary"`, `"secondary"`, `"muted"`, `"accent"`, `"none"` or any matplotlib colour; in outline mode everything
is drawn in black without fills.


## Explicit molecules

Besides library names and SMILES, molecules can be written atom by atom. Coordinates are in bond-length units (y points up).

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/molecule_explicit.png" alt="molecule_explicit" width="440"></p>

```python
fg.molecule(
    atoms={
        "c1": ("C", 0, 0),
        "c2": ("C", 0.87, 0.5),
        "c3": ("C", 1.73, 0),
        "o": ("O", 0.87, 1.5, {"label": "OH", "color": "secondary", "lone": 2}),
        "n": ("N", 2.6, 0.5, {"color": "primary", "label": "NH$_3^+$"}),
        "cl": ("Cl", -0.87, 0.5, {"lone": 3}),
    },
    bonds=[
        ("c1", "c2"),
        ("c2", "c3"),
        ("c2", "o", 1, "wedge"),
        ("c3", "n", 1, "dash"),
        ("c1", "cl", 1, "wavy"),
    ],
)
```

**Atoms** — `("C", x, y)` or `("O", x, y, {options})`, in a list or in a dict with identifiers. Options: `label` (replaces the symbol; mathtext allowed),
`color`, `charge`, `h` (number of implicit hydrogens), `show` (force a carbon label) and `lone` (lone electron pairs).

**Bonds** — `(a, b)`, `(a, b, order)`, `(a, b, order, style)` or dicts `{a, b, order, style, color}`, where `style` is
`"wedge"` (towards the viewer), `"dash"` (away), `"wavy"` or `"bold"`.

The same can be built programmatically with the `Molecule` class:

```python
m = fg.Molecule("ethanol")
c = m.chain(["C", "C", "O"])          # zig-zag chain
m.attach(c[1], "O", order=2)          # attach a double-bonded O at the most open angle
fg.molecule(m, formula=True)
```

| `Molecule` method | Description |
|---|---|
| `add(symbol, x, y, charge=0, h=None, show=False, bond_to=None, order=1, label=None, color=None, lone=0)` | add an atom (optionally bonded) |
| `bond(i, j, order=1, style=None, color=None)` | add a bond |
| `attach(i, symbol, angle=None, order=1, length=1.0, ...)` | add an atom bonded to `i` (automatic angle) |
| `chain(symbols, orders=None, start=(0, 0), first_angle=30)` | zig-zag chain, returns indices |
| `ring(n, symbols=None, orders=None, center=(0, 0), start_angle=90)` | regular ring, returns indices |
| `free_angle(i)` / `implicit_h(i)` | most open direction / implicit hydrogen count |
| `with_hydrogens()` | copy with explicit hydrogens |
| `formula()` | molecular formula (Hill order) |
| `Molecule.from_smiles(smiles)` | from SMILES (needs `rdkit`) |
| `Molecule.from_explicit(atoms, bonds)` | the explicit syntax above |

`fg.list_molecules()` returns the names in the built-in library (case, spaces and hyphens are ignored: `"Acetic acid"` → `aceticacid`).


## Staff notation syntax

`fg.staff` takes a list of *events*. Durations are **sticky**: an event without a duration inherits the previous one (the first defaults to a quarter note).

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/staff.png" alt="staff" width="640"></p>

```python
fg.staff(
    [
        "G4:e",
        "A4",
        "B4",
        "C5",
        "D5:q",
        {"pitch": "B4", "dyn": "mf", "chord": "G"},
        "G4:h~",
        "G4:q",
        "r:q",
        ["G4", "B4", "D5"],
    ],
    key="G",
    time="4/4",
    tempo="♩ = 96",
)
```

| Syntax | Meaning |
|---|---|
| `"C4"`, `"F#3"`, `"Bb5"` | note (letter, optional `#`/`b`/`n`, octave; `C4` = middle C) |
| `"C4:h"` | with explicit duration (inherited afterwards) |
| `"G4:q."` | dotted note (`..` = double dotted) |
| `"r:q"` | rest |
| `"C4~"` | tie to the next note of the same pitch |
| `["C4", "E4", "G4"]` or `"C4+E4+G4:h"` | chord |
| `"|"` | force a bar line |
| `{"pitch": "A4", "dur": "q", ...}` | dict form, see below |

| Duration | Name | Beats |
|---|---|---|
| `w` | whole | 4 |
| `h` | half | 2 |
| `q` | quarter | 1 |
| `e` | eighth | 0.5 |
| `s` | sixteenth | 0.25 |

| Dict key | Effect |
|---|---|
| `pitch`, `dur` | pitch (or list for a chord, `"r"` for a rest) and duration |
| `dyn` | dynamic mark below the staff (`"p"`, `"mf"`, `"ff"`…) |
| `chord` | chord symbol above the staff (`"Am7"`) |
| `lyric` | lyric syllable below the staff |
| `text` | expression text above the staff (`"dolce"`) |
| `accent`, `staccato`, `fermata` | articulations |
| `tie` | tie to the next note |
| `stem` | `"up"` or `"down"` |
| `color` | notehead/stem colour |

Eighth and sixteenth notes are **beamed automatically** within each beat (`beam_group` changes the group length). Bar lines follow the `time`
signature. Other options: `key` (e.g. `2`, `-3`, `"G"`, `"Bb"`, `"Em"`), `tempo`, `slurs=[(i, j)]` and `size` (inches per staff space).

**Grand staff** — pass `staves`; all staves share the same time axis, with a brace and joined bar lines:

<p align="center"><img src="https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/staff_grand.png" alt="staff_grand" width="560"></p>

```python
fg.staff(
    staves=[
        dict(clef="treble", notes=[["C5", "E5", "G5"], ["D5", "F5", "A5"], "E5:h"]),
        dict(clef="bass", notes=["C3:h", "G2:h"]),
    ],
    time="4/4",
    key=-2,
)
```


## Explicit construction at a glance

Most figures take numeric parameters, but these can also be **described explicitly**:

| Figure | Explicit arguments | Image |
|---|---|---|
| `sketch` | `Sketch` (points, lines, arrows, springs, waves…) | [sketch](#sketch-explicit-2d-scenes) |
| `molecule` | `atoms=`, `bonds=` (wedge/dash bonds, lone pairs, labels, colours) | [molecule_explicit](#explicit-molecules) |
| `feynman` | `vertices=`, `lines=`, `loops=`, `blobs=`, `texts=` | [feynman_custom](#feynman) |
| `flowchart` | `nodes=`, `edges=` (grid positions, routed edges) | [flowchart_graph](#flowchart) |
| `circuit` | `parts=`, `wires=`, `nodes=` (coordinates) | [circuit_free](#circuit) |
| `crystal` | `atoms=`, `cell=`, `angles=`, `radii=`, `bonds=` | [crystal_custom](#crystal) |
| `lattice2d` | `a1=`, `a2=`, `basis=`, `bonds=` | [lattice2d_custom](#lattice2d) |
| `polyhedron` | `vertices=`, `faces=` | [polyhedron](#polyhedron) |
| `orbitals` | dict of boxes `{"2p": ["ud", "u", "u"]}` | [orbitals_explicit](#orbitals) |
| `energy_levels` | per-level dicts (`E`, `color`, `label`, `deg`, `electrons`) | [energy_levels](#energy_levels) |
| `piano` | `pressed=`, `key_numbers=`, `key_colors=`, `key_labels=` | [piano_custom](#piano) |
| `fretboard` | `dots=[(string, fret, label, colour), ...]` | [fretboard_dots](#fretboard) |
| `guitar_chord` | `frets=`, `fingers=`, `barre=` | [guitar_chord](#guitar_chord) |
| `staff` | event list, `staves=` | [staff](#staff-notation-syntax) |
| `pv_diagram` | `states=`, `processes=` | [pv_custom](#pv_diagram) |
| `phase_portrait` | `system=f(x, v)`, `starts=` | [phase_portrait](#phase_portrait) |
| `band_structure` | `bands=[E1(k), E2(k)]`, `ticks=` | [band_structure](#band_structure) |
| `schrodinger` | `potential=V(x)` | [schrodinger](#schrodinger) |
| `vectors`, `free_body`, `field_lines`, `magnetic_field`, `polygon`, `spectrum` | vectors / forces / charges / wires / vertices / wavelengths are always explicit | |


## Helper functions

| Function | Description |
|---|---|
| `fg.gallery(folder, outline=False, only=None, fmt="png", dpi=200)` | save one example image of every figure (see [Generating the images](#generating-the-documentation-images)) |
| `fg.set_style(name)` | change the colour scheme of the whole library (`Data.set_style`) |
| `fg.set_outline(flag)` | enable/disable outline mode globally |
| `fg.get_palette(style=None)` | return the active `Palette` (colours and derived tones) |
| `fg.list_molecules()` | names in the built-in molecule library |
| `fg.electron_configuration(spec)` | configuration string, e.g. `"Cu"` → `1s² 2s² … 4s¹ 3d¹⁰` |
| `fg.note_to_midi("C4")` | MIDI number of a note (`C4` = 60) |
| `fg.chord_notes("Cmaj7", octave=4)` | MIDI notes of a chord (qualities: `maj m dim aug 7 maj7 m7 dim7 m7b5 sus2 sus4 6 9 add9`…) |
| `fg.scale_notes("D dorian", lo, hi)` | MIDI notes of a scale in a range (major, minor, harmonic/melodic minor, modes, pentatonic, blues, whole tone, chromatic) |
| `fg.TUNINGS` | dict of instrument tunings used by `guitar_chord` and `fretboard` |
| `fg.Sketch`, `fg.Molecule` | explicit builders |
