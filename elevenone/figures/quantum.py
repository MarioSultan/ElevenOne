"""
Quantum physics: ``particle_in_box``, ``schrodinger`` (wells and arbitrary potentials),
``tunneling``, ``wavepacket``, ``hydrogen_orbital``, ``bloch_sphere`` and ``bohr_atom``.
Natural atomic units: ħ = m = 1 unless stated otherwise.
"""
from __future__ import annotations

from math import comb, factorial

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle

from ._core import figure, get_palette, new_canvas, plot_canvas, set_extent, finish, arrow, mix
from ._draw import wavy
from .solids import _canvas3d, _view, _curve, _seg, _txt, HIDDEN

__all__ = ["particle_in_box", "schrodinger", "tunneling", "wavepacket", "hydrogen_orbital",
           "bloch_sphere", "bohr_atom"]


# ============================================================================
@figure
def particle_in_box(n_max=4, density=False, scale=0.45, title=None, ax=None, figsize=(5.4, 5), save=None, style=None):
    """Particle in an infinite well: levels E_n ∝ n² with ψ_n (or |ψ_n|² if ``density=True``)."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    x = np.linspace(0, 1, 400)
    cols = pal.series(n_max)
    for n, col in zip(range(1, n_max + 1), cols):
        E = n ** 2
        psi = np.sqrt(2) * np.sin(n * np.pi * x)
        y = psi ** 2 / 2 * 1.0 if density else psi / np.sqrt(2)
        ax.plot([0, 1], [E, E], color=pal.tone(0.5), lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.plot(x, E + scale * 2.2 * y, color=col, lw=2.4, zorder=3)
        ax.text(1.04, E, rf"$E_{n}={n}^2E_1$" if n > 1 else r"$E_1$", fontsize=11, va="center", color=pal.ink)
    ax.plot([0, 0], [0, n_max ** 2 + 2.5], color=pal.ink, lw=3, zorder=4)
    ax.plot([1, 1], [0, n_max ** 2 + 2.5], color=pal.ink, lw=3, zorder=4)
    ax.plot([0, 1], [0, 0], color=pal.ink, lw=3, zorder=4)
    arrow(ax, (-0.12, 0), (-0.12, n_max ** 2 + 2.5), pal.hairline, lw=1.3, ms=10, z=1)
    ax.text(-0.12, n_max ** 2 + 2.9, "E", ha="center", color=pal.muted, fontsize=11)
    ax.text(0, -0.9, "0", ha="center", fontsize=10.5, color=pal.muted)
    ax.text(1, -0.9, "L", ha="center", fontsize=10.5, color=pal.muted)
    ax.set_xlim(-0.25, 1.45)
    ax.set_ylim(-1.5, n_max ** 2 + 3.3)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
_POT = {
    "harmonic": (lambda x: 0.5 * x ** 2, (-6, 6)),
    "finite": (lambda x: np.where(np.abs(x) < 1.5, 0.0, 12.0), (-5, 5)),
    "double": (lambda x: (x ** 2 - 2.0) ** 2 / 3.0, (-4, 4)),
    "morse": (lambda x: 8 * (1 - np.exp(-0.6 * (x + 2))) ** 2, (-4, 12)),
    "step": (lambda x: np.where(x > 0, 4.0, 0.0) + np.where(np.abs(x) > 6, 100, 0), (-6, 6)),
    "triangular": (lambda x: np.where(x > 0, 2.0 * x, 100.0), (-0.5, 9)),
    "lattice": (lambda x: 3.0 * (1 - np.cos(2 * np.pi * x / 2.0)) * (np.abs(x) < 5.0) + np.where(np.abs(x) >= 5.0, 50, 0), (-6, 6)),
}


@figure
def schrodinger(potential="harmonic", n_states=5, x_range=None, scale=0.9, density=False, E_max=None,
                title=None, ax=None, figsize=(6, 4.6), save=None, style=None):
    """
    Bound states of a 1D potential (numerical diagonalisation, ħ = m = 1).

    potential : "harmonic" | "finite" | "double" | "morse" | "step" | "triangular" | "lattice"
                or a function ``V(x)`` (with ``x_range=(a, b)``).
    Draws V(x), the levels E_n and the functions ψ_n (or |ψ_n|²) shifted to their energy.
    """
    pal = get_palette(style)
    if callable(potential):
        V, xr = potential, x_range or (-5, 5)
    else:
        V, xr = _POT[potential]
        xr = x_range or xr
    N = 900
    x = np.linspace(*xr, N)
    dx = x[1] - x[0]
    Vx = np.asarray(V(x), float)
    H = np.diag(1.0 / dx ** 2 + Vx) + np.diag(-0.5 / dx ** 2 * np.ones(N - 1), 1) + np.diag(-0.5 / dx ** 2 * np.ones(N - 1), -1)
    w, v = np.linalg.eigh(H)
    w, v = w[:n_states], v[:, :n_states]
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    Emax = E_max or (w[-1] + (w[-1] - w[0]) / max(n_states - 1, 1) * 1.2)
    ax.plot(x, np.minimum(Vx, Emax * 1.5), color=pal.ink, lw=2.6, zorder=5)
    gap = np.min(np.diff(w)) if n_states > 1 else 1.0
    amp = scale * gap * 0.9
    cols = pal.series(n_states)
    for k, (e, col) in enumerate(zip(w, cols)):
        psi = v[:, k] / np.abs(v[:, k]).max()
        if density:
            psi = psi ** 2
        ax.plot([xr[0], xr[1]], [e, e], color=pal.tone(0.5), lw=0.9, ls=(0, (4, 3)), zorder=1)
        ax.plot(x, e + amp * psi, color=col, lw=2.1, zorder=4)
        ax.text(xr[1] + 0.02 * (xr[1] - xr[0]), e, rf"$E_{k}$", fontsize=10.5, va="center", color=pal.muted)
    ax.set_xlim(xr[0], xr[1] + 0.1 * (xr[1] - xr[0]))
    ax.set_ylim(min(Vx.min(), 0) - 0.05 * Emax, Emax)
    arrow(ax, (xr[0], 0), (xr[0], Emax), pal.hairline, lw=1.3, ms=10, z=1)
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def tunneling(E=2.0, V0=4.0, width=1.5, show_density=True, title=None, ax=None, figsize=(6.6, 3.6), save=None, style=None):
    """
    Tunnelling through a rectangular barrier (ħ = m = 1): real part of ψ,
    |ψ|², and the transmission coefficient T. If E > V₀ it shows the over-the-barrier case.
    """
    pal = get_palette(style)
    a = width
    k1 = np.sqrt(2 * E)
    k2 = np.sqrt(2 * (E - V0) + 0j)
    # ψ1 = e^{ik1x}+r e^{-ik1x} ; ψ2 = A e^{ik2x}+B e^{-ik2x} ; ψ3 = t e^{ik1x}
    M = np.array([[-1, 1, 1, 0],
                  [k1, k2, -k2, 0],
                  [0, np.exp(1j * k2 * a), np.exp(-1j * k2 * a), -np.exp(1j * k1 * a)],
                  [0, k2 * np.exp(1j * k2 * a), -k2 * np.exp(-1j * k2 * a), -k1 * np.exp(1j * k1 * a)]], complex)
    rhs = np.array([1, k1, 0, 0], complex)
    r, A, B, t = np.linalg.solve(M, rhs)
    T = abs(t) ** 2
    xl = np.linspace(-6, 0, 500); xm = np.linspace(0, a, 200); xr = np.linspace(a, a + 6, 500)
    psi = np.r_[np.exp(1j * k1 * xl) + r * np.exp(-1j * k1 * xl),
                A * np.exp(1j * k2 * xm) + B * np.exp(-1j * k2 * xm), t * np.exp(1j * k1 * xr)]
    X = np.r_[xl, xm, xr]
    fig, ax, created = new_canvas(ax, figsize, pal, title, equal=False)
    ax.add_patch(plt_rect(0, 0, a, V0, pal))
    ax.plot([X[0], 0, 0, a, a, X[-1]], [0, 0, V0, V0, 0, 0], color=pal.ink, lw=2.4, zorder=5)
    ax.plot([X[0], X[-1]], [E, E], color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.text(X[-1], E, " E", fontsize=11, va="center", color=pal.muted)
    ax.text(a / 2, V0 + 0.15, r"$V_0$", fontsize=12, ha="center", color=pal.ink)
    sc = 0.9
    ax.plot(X, E + sc * psi.real, color=pal.primary, lw=2.2, zorder=4)
    if show_density:
        ax.plot(X, E + sc * np.abs(psi) ** 2 * 0.6 - 0.0, color=pal.secondary if not pal.outline else pal.ink, lw=1.5, ls=(0, (5, 2)), zorder=3)
    ax.text(X[0], V0 * 1.18, rf"$T={T:.3g}$", fontsize=12, color=pal.ink, ha="left")
    ax.set_xlim(X[0], X[-1] + 0.8)
    ax.set_ylim(-0.4 + min(0, E - 2.5), max(V0, E) * 1.3 + 0.7)
    finish(fig, created, save, tight=False)
    return fig, ax


def plt_rect(x, y, w, h, pal):
    from matplotlib.patches import Rectangle
    return Rectangle((x, y), w, h, fc=pal.soft(pal.secondary, 0.22), ec="none", zorder=2,
                     hatch="///" if pal.outline else None)


@figure
def wavepacket(k0=6.0, sigma=1.0, envelope=True, density=True, title=None, ax=None, figsize=(6.2, 3.0), save=None, style=None):
    """Gaussian wave packet: Re ψ, envelope |ψ| and probability density."""
    pal = get_palette(style)
    fig, ax, created = plot_canvas(ax, figsize, pal, title, xlabel="x", ylabel=r"$\psi$", yticks=False, xticks=False)
    x = np.linspace(-5 * sigma, 5 * sigma, 1600)
    env = np.exp(-x ** 2 / (4 * sigma ** 2))
    ax.plot(x, env * np.cos(k0 * x), color=pal.primary, lw=2.0, zorder=3)
    if envelope:
        ax.plot(x, env, color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
        ax.plot(x, -env, color=pal.tone(0.5), lw=1.2, ls=(0, (4, 3)), zorder=2)
    if density:
        ax.plot(x, env ** 2, color=pal.secondary if not pal.outline else pal.ink, lw=1.8, zorder=3)
        if not pal.outline:
            ax.fill_between(x, env ** 2, color=pal.soft(pal.secondary, 0.25), zorder=1)
    ax.axhline(0, color=pal.tone(0.4), lw=1)
    ax.set_xlim(x[0], x[-1])
    finish(fig, created, save)
    return fig, ax


# ============================================================================
def _laguerre(k, alpha, x):
    return sum((-1) ** i * comb(k + alpha, k - i) * x ** i / factorial(i) for i in range(k + 1))


def _legendre(l, m, x):
    pmm = np.ones_like(x)
    if m > 0:
        somx2 = np.sqrt(np.maximum(1 - x ** 2, 0))
        fact = 1.0
        for _ in range(m):
            pmm = -pmm * fact * somx2
            fact += 2
    if l == m:
        return pmm
    pmmp1 = x * (2 * m + 1) * pmm
    if l == m + 1:
        return pmmp1
    for ll in range(m + 2, l + 1):
        pll = (x * (2 * ll - 1) * pmmp1 - (ll + m - 1) * pmm) / (ll - m)
        pmm, pmmp1 = pmmp1, pll
    return pmmp1


@figure
def hydrogen_orbital(n=3, l=2, m=0, kind="wavefunction", extent=None, title=None, ax=None, figsize=(4.8, 4.8),
                     save=None, style=None):
    """
    Hydrogen orbital ψ_nlm (real) on a plane containing the z axis.
    ``kind``: "wavefunction" (colours = sign of ψ) or "density" (|ψ|²). Outline mode: contours
    (solid ψ>0, dashed ψ<0). Units of a₀.
    """
    if not (0 <= l < n and abs(m) <= l):
        raise ValueError("Requires 0 ≤ l < n and |m| ≤ l.")
    pal = get_palette(style)
    ext = extent or (2.6 * n ** 2 + 2)
    N = 420
    xs = np.linspace(-ext, ext, N)
    X, Z = np.meshgrid(xs, xs[::-1])
    r = np.hypot(X, Z) + 1e-9
    ct = Z / r
    rho = 2 * r / n
    R = np.exp(-rho / 2) * rho ** l * _laguerre(n - l - 1, 2 * l + 1, rho)
    P = _legendre(l, abs(m), ct)
    phi = 0.0 if m >= 0 else np.pi / (2 * abs(m))
    phi_arr = np.where(X >= 0, phi, phi + np.pi)
    ang = np.cos(m * phi_arr) if m >= 0 else np.sin(abs(m) * phi_arr)
    psi = R * P * ang
    psi = psi / np.abs(psi).max()
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    if kind == "density":
        D = psi ** 2
        if pal.outline:
            ax.contour(X, Z, D, levels=np.linspace(0.02, 0.9, 7), colors="k", linewidths=1.0)
        else:
            cm = LinearSegmentedColormap.from_list("d", [pal.bg, pal.primary])
            ax.imshow(D ** 0.6, extent=[-ext, ext, -ext, ext], cmap=cm, vmin=0, vmax=1, interpolation="bilinear")
    else:
        if pal.outline:
            lv = np.array([0.05, 0.2, 0.4, 0.7])
            ax.contour(X, Z, psi, levels=lv, colors="k", linewidths=1.2, linestyles="-")
            ax.contour(X, Z, psi, levels=-lv[::-1], colors="k", linewidths=1.2, linestyles="--")
        else:
            cm = LinearSegmentedColormap.from_list("w", [pal.secondary, pal.bg, pal.primary])
            ax.imshow(np.sign(psi) * np.abs(psi) ** 0.55, extent=[-ext, ext, -ext, ext], cmap=cm, vmin=-1, vmax=1,
                      interpolation="bilinear")
    ax.plot([-ext, ext], [0, 0], color=pal.tone(0.45), lw=0.7, zorder=3)
    ax.plot([0, 0], [-ext, ext], color=pal.tone(0.45), lw=0.7, zorder=3)
    ax.scatter([0], [0], s=14, color=pal.ink, zorder=5)
    ax.add_patch(Circle((0, 0), 0, fc="none"))
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((-ext, -ext), 2 * ext, 2 * ext, fc="none", ec=pal.ink, lw=1.2))
    ax.set_xlim(-ext, ext)
    ax.set_ylim(-ext, ext)
    finish(fig, created, save)
    return fig, ax


# ============================================================================
@figure
def bloch_sphere(theta=np.pi / 3, phi=np.pi / 4, state=None, labels=True, elev=18, azim=-55, title=None,
                 ax=None, figsize=(4.8, 4.8), save=None, style=None):
    """
    Bloch sphere of a qubit. Give ``theta, phi`` (rad) or the state ``state=(α, β)``
    (|ψ⟩ = α|0⟩ + β|1⟩). Shows the Bloch vector, its projection and the angles.
    """
    pal = get_palette(style)
    if state is not None:
        al, be = np.array(state, complex) / np.linalg.norm(state)
        theta = 2 * np.arccos(min(abs(al), 1.0))
        phi = (np.angle(be) - np.angle(al)) % (2 * np.pi)
    cam, right, up = _view(elev, azim)
    fig, ax, created = _canvas3d(ax, figsize, pal, title)
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 80), np.linspace(0, np.pi, 40))
    ax.plot_surface(np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v), color=pal.soft(pal.primary, 0.9), alpha=0.13,
                    linewidth=0, shade=False, zorder=1) if not pal.outline else None
    t = np.linspace(0, 2 * np.pi, 361)
    sil = np.outer(np.cos(t), right) + np.outer(np.sin(t), up)
    ax.plot(sil[:, 0], sil[:, 1], sil[:, 2], color=pal.ink, lw=1.8, zorder=6)
    eq = np.c_[np.cos(t), np.sin(t), 0 * t]
    _curve(ax, eq, pal.tone(0.4), pal, cam, front_axis=np.array([cam[0], cam[1], 0.0]), lw=1.1)
    for k in (0, 1):
        mer = np.c_[np.cos(t) * (1 if k == 0 else 0), np.cos(t) * (0 if k == 0 else 1), np.sin(t)]
        _curve(ax, mer, pal.tone(0.4), pal, cam, front_axis=cam * 0 + np.array([cam[0] if k == 0 else 0, cam[1] if k == 1 else 0, 0.0001]), lw=1.0)
    for vec, nm in ((np.array([1.35, 0, 0]), "x"), (np.array([0, 1.35, 0]), "y"), (np.array([0, 0, 1.35]), "z")):
        _seg(ax, -vec * 0.0, vec, pal.tone(0.5), 1.2, z=3)
    if labels:
        _txt(ax, np.array([0, 0, 1.28]), r"$|0\rangle$", pal, fs=13)
        _txt(ax, np.array([0, 0, -1.28]), r"$|1\rangle$", pal, fs=13)
        _txt(ax, np.array([1.45, 0, 0]), r"$|+\rangle$", pal, fs=12)
        _txt(ax, np.array([0, 1.45, 0]), r"$|{+i}\rangle$", pal, fs=12)
    b = np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])
    proj = np.array([b[0], b[1], 0])
    _seg(ax, proj, b, pal.tone(0.5), 1.2, ls=HIDDEN, z=4)
    _seg(ax, np.zeros(3), proj, pal.tone(0.5), 1.2, ls=HIDDEN, z=4)
    ax.quiver(0, 0, 0, *b, color=pal.secondary if not pal.outline else pal.ink, arrow_length_ratio=0.12, lw=2.6, zorder=9)
    ax.scatter(*b, s=30, color=pal.secondary if not pal.outline else pal.ink, zorder=10, depthshade=False)
    # arcs θ and φ
    ta = np.linspace(0, theta, 30)
    az = np.array([np.cos(phi), np.sin(phi), 0])
    arcT = 0.35 * (np.outer(np.cos(ta), [0, 0, 1]) + np.outer(np.sin(ta), az))
    ax.plot(arcT[:, 0], arcT[:, 1], arcT[:, 2], color=pal.primary if not pal.outline else pal.ink, lw=1.8, zorder=8)
    pa = np.linspace(0, phi, 30)
    arcP = 0.45 * np.c_[np.cos(pa), np.sin(pa), 0 * pa]
    ax.plot(arcP[:, 0], arcP[:, 1], arcP[:, 2], color=pal.primary if not pal.outline else pal.ink, lw=1.8, zorder=8)
    _txt(ax, 0.55 * (np.cos(theta / 2) * np.array([0, 0, 1]) + np.sin(theta / 2) * az) + [0, 0, 0.05], r"$\theta$", pal, fs=12)
    _txt(ax, 0.66 * np.array([np.cos(phi / 2), np.sin(phi / 2), 0]), r"$\varphi$", pal, fs=12)
    ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5); ax.set_zlim(-1.5, 1.5)
    ax.set_box_aspect((1, 1, 1), zoom=1.75)
    ax.set_proj_type("ortho")
    ax.computed_zorder = False
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    finish(fig, created, save, tight=False)
    return fig, ax


# ============================================================================
@figure
def bohr_atom(n_max=4, transition=(3, 2), Z=1, labels=True, title=None, ax=None, figsize=(5, 5), save=None, style=None):
    """Bohr atom with n² orbits and one transition (n_i → n_f): emitted/absorbed photon and its λ."""
    pal = get_palette(style)
    fig, ax, created = new_canvas(ax, figsize, pal, title)
    rad = lambda n: 0.5 + 0.55 * (n - 1) ** 1.0 * 1.0 + 0.0 * n
    rad = lambda n: 0.45 * n ** 1.15
    for n in range(1, n_max + 1):
        ax.add_patch(Circle((0, 0), rad(n), fc="none", ec=pal.tone(0.45), lw=1.4, zorder=1))
        if labels:
            ax.text(rad(n) * np.cos(np.radians(-62)), rad(n) * np.sin(np.radians(-62)), f"n={n}", fontsize=9.5,
                    color=pal.muted, ha="left", va="top")
    ax.add_patch(Circle((0, 0), 0.2, fc=pal.strong(pal.secondary), ec=pal.ink, lw=1.6, zorder=5))
    ax.text(0, 0, "+" if Z == 1 else f"{Z}+", fontsize=10 if Z == 1 else 8, ha="center", va="center", zorder=6,
            color=pal.ink if pal.outline else pal.on(pal.secondary), fontweight="bold")
    ni, nf = transition
    em = ni > nf
    a_i, a_f = np.radians(100), np.radians(100)
    pi_ = rad(ni) * np.array([np.cos(a_i), np.sin(a_i)])
    pf_ = rad(nf) * np.array([np.cos(a_f), np.sin(a_f)])
    ax.add_patch(Circle(pf_ if em else pi_, 0.1, fc=pal.strong(pal.primary), ec=pal.ink, lw=1.4, zorder=6))
    ax.add_patch(Circle(pi_ if em else pf_, 0.1, fc="none", ec=pal.tone(0.55), lw=1.2, ls=(0, (2, 2)), zorder=6))
    arrow(ax, pi_ if em else pi_, pf_, pal.ink, lw=1.6, ms=11, z=7)
    R = 13.605693 * Z ** 2
    lam = 1239.84198 / (R * abs(1 / nf ** 2 - 1 / ni ** 2))
    d = np.array([1.0, 0.7]); d /= np.hypot(*d)
    p0 = (pf_ if em else pi_) * 1.0
    if em:
        p0 = (pi_ + pf_) / 2
        wavy(ax, p0, p0 + np.array([-1.0, 0.9]) * 1.4, pal.secondary if not pal.outline else pal.ink, amp=0.08, wl=0.3, lw=2.0, z=6, lead=0.2)
        ax.text(*(p0 + np.array([-1.5, 1.4])), rf"$h\nu$ ({lam:.4g} nm)", fontsize=11, ha="center", color=pal.deep(pal.secondary, .3))
    else:
        p1 = (pi_ + pf_) / 2
        wavy(ax, p1 + np.array([-1.4, 1.2]), p1, pal.secondary if not pal.outline else pal.ink, amp=0.08, wl=0.3, lw=2.0, z=6, lead=0.2)
        ax.text(*(p1 + np.array([-1.5, 1.5])), rf"$h\nu$ ({lam:.4g} nm)", fontsize=11, ha="center", color=pal.deep(pal.secondary, .3))
    lim = rad(n_max) * 1.12
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    finish(fig, created, save)
    return fig, ax
