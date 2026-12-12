"""Project summary figures, round 3 (concept panels instead of thin two-number bar charts).

a/b layout per project at 183 mm, Nature house style (nature_ml rcParams), Okabe-Ito colours validated with
the dataviz skill script. Structures: RDKit (2D), ASE + POV-Ray (crystal). Run: python3 toc2.py [osc pbcu tmof tzpy]
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, FancyBboxPatch
from PIL import Image
from toc import img_ax, letter, arrow, key, save, MM, TMP, OUT, BLUE, VERM, GREY
import nature_ml  # noqa
from povrender import render, COL

GREEN = '#009E73'
INK = '#1A1A1A'
plt.rcParams.update({'svg.fonttype': 'path', 'axes.linewidth': 0.6})


def farrow(ax, p0, p1, color=INK, lw=0.9, rad=0.0, ls='-', ms=7, style='-|>', z=4):
    a = FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=ms, lw=lw, color=color, linestyle=ls,
                        connectionstyle=f'arc3,rad={rad}', shrinkA=0, shrinkB=0, zorder=z)
    ax.add_patch(a); return a


# ------------------------------------------------------------------ OSC molecule
OSC_SMI = ("N#CC(C#N)=C1C(=Cc2sc3c(c2[1*])sc4c3n([2*])c5c4c6nsnc6c6c5n([2*])c5c6sc7c5sc(C=C8C(=O)c9cc("
           "-c4ccc(cc4)C(c4ccccc4)=C(c4ccccc4C)c4ccccc4C)ccc9C8=C(C#N)C#N)c7[1*])C(=O)c9cc(F)c(F)cc19")


def osc_molecule(out, size=(2200, 1700)):
    from rdkit import Chem
    from rdkit.Chem import rdDepictor
    from rdkit.Chem.Draw import rdMolDraw2D
    from rdkit.Geometry import Point3D
    m = Chem.MolFromSmiles(OSC_SMI)

    def cis(a, b, x, y):
        bd = m.GetBondBetweenAtoms(a, b)
        if bd.GetBeginAtomIdx() != a: x, y = y, x
        bd.SetStereoAtoms(x, y); bd.SetStereo(Chem.BondStereo.STEREOCIS)
    cis(7, 6, 8, 83); cis(37, 38, 36, 39)          # Z exocyclic vinyl, C=O syn to the thiophene S (as drawn by the author)
    rdDepictor.SetPreferCoordGen(True); rdDepictor.Compute2DCoords(m)
    c = m.GetConformer(); P = np.array([[c.GetAtomPosition(i).x, c.GetAtomPosition(i).y] for i in range(m.GetNumAtoms())])
    ben = P[[19, 20, 21, 25, 26, 27]].mean(0); v = P[23] - ben; t = np.pi / 2 - np.arctan2(v[1], v[0])
    P = (P - ben) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]).T
    if P[50, 0] < 0: P[:, 0] *= -1
    for i, (x, y) in enumerate(P): c.SetAtomPosition(i, Point3D(x, y, 0))
    for a in m.GetAtoms():
        if a.GetAtomicNum() == 0:
            a.SetProp('atomLabel', 'R<sub>1</sub>' if a.GetIsotope() == 1 else 'R<sub>2</sub>')
            a.SetIsotope(0)
    d = rdMolDraw2D.MolDraw2DCairo(*size)
    o = d.drawOptions()
    o.bondLineWidth = 4; o.fixedFontSize = 44; o.minFontSize = 44; o.maxFontSize = 44
    o.fontFile = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
    o.padding = 0.04; o.multipleBondOffset = 0.18; o.additionalAtomLabelPadding = 0.05
    o.updateAtomPalette({16: (0.78, 0.60, 0.0), 9: (0.0, 0.55, 0.40)})
    d.DrawMolecule(m)
    d.FinishDrawing(); open(out, 'wb').write(d.GetDrawingText())
    im = Image.open(out).convert('RGBA'); a = np.array(im).astype(float)
    lum = a[..., :3].min(2); a[..., 3] = np.clip((255 - lum) * 3.0, 0, 255)
    Image.fromarray(a.astype(np.uint8)).save(out)
    xy = np.array([[d.GetDrawCoords(i).x, d.GetDrawCoords(i).y] for i in range(m.GetNumAtoms())])
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in m.GetBonds()]
    return xy, bonds, size


def blob(ax, xy, bonds, atoms, r, color, alpha=0.12, ec_alpha=0.55, lw=0.5, z=0.5):
    from shapely.geometry import LineString, Point
    from shapely.ops import unary_union
    geo = [LineString([xy[i], xy[j]]).buffer(r) for i, j in bonds if i in atoms and j in atoms]
    geo += [Point(xy[i]).buffer(r) for i in atoms]
    u = unary_union(geo).buffer(r * 0.6).buffer(-r * 0.6)
    polys = getattr(u, 'geoms', [u])
    from matplotlib.patches import Polygon
    for p in polys:
        ax.add_patch(Polygon(np.array(p.exterior.coords), closed=True, fc=color, ec='none', alpha=alpha, zorder=z))
        ax.add_patch(Polygon(np.array(p.exterior.coords), closed=True, fc='none', ec=color, lw=lw, alpha=ec_alpha, zorder=z))


def toc_osc():
    xy, bonds, (W, H) = osc_molecule(f'{TMP}/osc_mol.png')
    fig = plt.figure(figsize=(183 * MM, 86 * MM))
    letter(fig, 0.005, 0.99, 'a')
    ax = fig.add_axes([0.0, 0.07, 0.55, 0.90])
    ax.imshow(Image.open(f'{TMP}/osc_mol.png'), zorder=1, interpolation='lanczos'); ax.axis('off')
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    wing = list(range(44, 72))
    blob(ax, xy, bonds, wing, 62, GREEN, alpha=0.10)
    blob(ax, xy, bonds, [63, 64], 40, VERM, alpha=0.22, ec_alpha=0.0, z=0.6)
    blob(ax, xy, bonds, [70, 71], 40, VERM, alpha=0.22, ec_alpha=0.0, z=0.6)
    wx, wy = xy[wing].max(0)[0], xy[wing].mean(0)[1]
    ax.text(wx + 60, wy - 120, 'o-Me-TPE\nemitter wing', fontsize=7, color=GREEN, fontweight='bold', va='center', linespacing=1.15)
    ax.text(wx + 60, wy + 40, 'model TPEs: moving CH$_3$\nmeta → ortho raises\n$\\Phi_{PL}$ from 0.1% to 64.3%',
            fontsize=5.8, color=GREY, va='top', linespacing=1.25)
    mx = xy[[64, 71]].mean(0)
    ax.text(xy[[64, 71], 0].min() - 70, mx[1], 'ortho-CH$_3$', fontsize=6.2, color=VERM, ha='right', va='center')
    core = xy[list(range(8, 37))]
    ax.text(W / 2, H * 0.005, '', fontsize=1)
    fig.text(0.275, 0.03, 'Y-series (BTP) acceptor core with IC-2F and aryl-IC end groups;  R$_1$ = 2-butyloctyl, R$_2$ = 2-ethylhexyl',
             fontsize=5.6, color=GREY, ha='center')

    # ---------------- b: Marcus-type LE/CT picture
    letter(fig, 0.575, 0.99, 'b')
    bx = fig.add_axes([0.605, 0.10, 0.385, 0.84])
    kg, ke = 0.42, 1.55
    x = np.linspace(-3.0, 3.0, 800)
    top = 2.45

    def par(xc, e0, col, kk, lw=1.3, fill=True):
        y = e0 + kk * (x - xc) ** 2
        msk = y <= top
        if fill: bx.fill_between(x[msk], y[msk], top, color=col, alpha=0.06, lw=0, zorder=1)
        bx.plot(x[msk], y[msk], color=col, lw=lw, solid_capstyle='round', zorder=2)
    E_ct, E_a1, E_a2 = 1.30, 1.52, 1.40
    X_ct, X_a1, X_a2 = -1.25, 0.0, 1.25
    gs = lambda xx: kg * xx ** 2
    par(0.0, 0.0, INK, kg, lw=1.0, fill=False)
    par(X_ct, E_ct, VERM, ke, fill=False); par(X_a1, E_a1, BLUE, ke, fill=False); par(X_a2, E_a2, GREEN, ke, lw=1.7)
    for xc, e, col in ((X_ct, E_ct, VERM), (X_a1, E_a1, BLUE), (X_a2, E_a2, GREEN)):
        bx.plot([xc - 0.22, xc + 0.22], [e, e], color=col, lw=0.6, zorder=2)
    bx.text(X_ct, top + 0.20, 'CT', color=VERM, fontsize=7, fontweight='bold', ha='center')
    bx.text(X_ct, top + 0.07, 'D$^+$A$_1^-$', color=VERM, fontsize=6, ha='center')
    bx.text(X_a1, top + 0.20, 'LE', color=BLUE, fontsize=7, fontweight='bold', ha='center')
    bx.text(X_a1, top + 0.07, 'host A$_1^*$', color=BLUE, fontsize=6, ha='center')
    bx.text(X_a2, top + 0.20, 'LE', color=GREEN, fontsize=7, fontweight='bold', ha='center')
    bx.text(X_a2, top + 0.07, 'guest A$_2^*$ (this work)', color=GREEN, fontsize=6, ha='center')
    # transfers over the crossings
    farrow(bx, (X_ct + 0.06, E_ct + 0.10), (X_a1 - 0.06, E_a1 + 0.10), color=BLUE, rad=-0.6, lw=0.9, ls=(0, (2.4, 1.4)))
    bx.text((X_ct + X_a1) / 2, 2.02, '5×10$^9$ s$^{-1}$', fontsize=5.8, color=BLUE, ha='center', va='bottom',
            bbox=dict(fc='white', ec='none', pad=0.6))
    farrow(bx, (X_a1 + 0.06, E_a1 + 0.10), (X_a2 - 0.06, E_a2 + 0.10), color=GREEN, rad=-0.6, lw=1.2)
    bx.text((X_a1 + X_a2) / 2, 2.02, '8×10$^{12}$ s$^{-1}$', fontsize=5.8, color=GREEN, ha='center', va='bottom',
            bbox=dict(fc='white', ec='none', pad=0.6))
    # decays
    farrow(bx, (X_ct, E_ct - 0.04), (X_ct, gs(X_ct) + 0.03), color=VERM, lw=0.9, ls=(0, (2, 1.4)))
    bx.text(X_ct + 0.08, 0.98, '$k_{\\mathrm{nr}}$\n4×10$^8$ s$^{-1}$', fontsize=5.8, color=VERM, ha='left', va='center', linespacing=1.1)
    farrow(bx, (X_a1, E_a1 - 0.04), (X_a1, 0.03), color=BLUE, lw=0.9)
    bx.text(X_a1 + 0.07, 0.55, '$k_{\\mathrm{r}}$\n3×10$^7$ s$^{-1}$', fontsize=5.8, color=BLUE, ha='left', va='center', linespacing=1.1)
    farrow(bx, (X_a2, E_a2 - 0.04), (X_a2, gs(X_a2) + 0.03), color=GREEN, lw=1.7, ms=8)
    bx.text(X_a2 - 0.08, 0.98, '$k_{\\mathrm{r}}$\n5×10$^7$ s$^{-1}$', fontsize=5.8, color=GREEN, ha='right', va='center',
            fontweight='bold', linespacing=1.1)
    xs = np.linspace(0, 0.62, 120); ys = 0.045 * np.sin(xs / 0.62 * 2 * np.pi * 3)
    bx.plot(X_a2 + 0.18 + xs, 0.42 + ys, color=GREEN, lw=0.9)
    farrow(bx, (X_a2 + 0.78, 0.42), (X_a2 + 0.95, 0.42), color=GREEN, lw=0.9, ms=6)
    bx.text(X_a2 + 0.52, 0.30, 'h$\\nu$ (EL)', fontsize=6, color=GREEN, ha='center', va='top')
    xb = -2.35
    for e, x0 in ((E_ct, X_ct - 0.22), (E_a1, X_a1 - 0.22)):
        bx.plot([x0, xb + 0.06], [e, e], color=GREY, lw=0.4, ls=(0, (1.5, 1.5)), zorder=0)
    bx.annotate('', xy=(xb, E_a1), xytext=(xb, E_ct), arrowprops=dict(arrowstyle='<->', lw=0.6, color=INK, shrinkA=0, shrinkB=0, mutation_scale=5))
    bx.text(xb - 0.07, (E_ct + E_a1) / 2, '$\\Delta G$', fontsize=6, ha='right', va='center')
    bx.text(2.12, 1.70, 'S$_0$', fontsize=6.5, color=INK, ha='left')
    bx.set_xlim(-3.0, 3.0); bx.set_ylim(-0.1, top + 0.36)
    for sname in ('top', 'right', 'bottom', 'left'): bx.spines[sname].set_visible(False)
    bx.set_xticks([]); bx.set_yticks([])
    bx.annotate('', xy=(-3.0, top + 0.30), xytext=(-3.0, -0.1), arrowprops=dict(arrowstyle='-|>', lw=0.6, color=INK, mutation_scale=6, shrinkA=0, shrinkB=0))
    bx.annotate('', xy=(3.0, -0.1), xytext=(-3.0, -0.1), arrowprops=dict(arrowstyle='-|>', lw=0.6, color=INK, mutation_scale=6, shrinkA=0, shrinkB=0))
    bx.text(-3.12, 1.2, 'Energy', rotation=90, ha='right', va='center', fontsize=6.5)
    bx.text(0, -0.2, 'Nuclear coordinate', ha='center', va='top', fontsize=6.5)
    fig.text(0.795, 0.015, 'Emissive-guest strategy and rates after Zhang et al., Nat. Photon. 2026', fontsize=5.4, color=GREY, ha='center')
    save(fig, 'toc_osc')


def band(ax, x0, w, y0, y1, rgb, fade_to_top=True, z=1):
    from matplotlib.patches import FancyBboxPatch
    g = np.linspace(0, 1, 256)[:, None]
    a = (g if fade_to_top else 1 - g) * 0.85 + 0.08
    img = np.zeros((256, 2, 4)); img[..., :3] = rgb; img[..., 3] = np.repeat(a, 2, 1)
    p = FancyBboxPatch((x0, y0), w, y1 - y0, boxstyle='round,pad=0,rounding_size=0.05', fc='none', ec='none')
    ax.add_patch(p)
    im = ax.imshow(img if not fade_to_top else img, extent=(x0, x0 + w, y0, y1), origin='lower', aspect='auto', zorder=z,
                   interpolation='bicubic')
    im.set_clip_path(p)


def pbcu_bands(ax):
    TEAL = np.array(COL['Cu']); CBC = np.array([0.0, 0.447, 0.698])
    HAL = {'Br': COL['Br'], 'I': COL['I']}
    gaps = {'Br': 2.41, 'I': 2.35}; tau = {'Br': 123.3, 'I': 187.5}
    vbm = 0.0; w = 0.86
    for X, xc in (('Br', 0.62), ('I', 1.70)):
        cbm = vbm + gaps[X]
        band(ax, xc, w, cbm, cbm + 0.80, CBC, fade_to_top=False)
        band(ax, xc, w, vbm - 0.80, vbm, TEAL, fade_to_top=True)
        ax.plot([xc, xc + w], [cbm, cbm], color=CBC, lw=1.0, zorder=3)
        ax.plot([xc, xc + w], [vbm, vbm], color=TEAL * 0.8, lw=1.0, zorder=3)
        xa = xc + 0.20
        farrow(ax, (xa, vbm), (xa, cbm), color=INK, lw=0.9, ms=6)
        ax.plot([xa], [cbm + 0.15], 'o', ms=3.8, color='white', mec='white', zorder=6)
        ax.plot([xa], [cbm + 0.15], 'o', ms=3.2, color=INK, zorder=7)
        ax.plot([xa], [vbm - 0.15], 'o', ms=3.4, mfc='white', mec=INK, mew=0.7, zorder=7)
        ax.text(xa + 0.07, (vbm + cbm) / 2 + 0.14, f'{gaps[X]:.2f} eV', fontsize=6.5, fontweight='bold', va='center', zorder=8)
        ax.text(xa + 0.07, (vbm + cbm) / 2 - 0.16, f'$\\tau_{{avg}}$ {tau[X]:.0f} ns', fontsize=5.6, va='center', color=GREY, zorder=8)
        ax.text(xc + w / 2, cbm + 0.95, f'TJU-88({X})', fontsize=6.5, fontweight='bold', ha='center', color=HAL[X])
    ax.text(0.52, 2.41 + 0.40, 'CB\nmna $\\pi^*$\n+ Pb 6p', fontsize=5.8, ha='right', va='center', color=CBC, linespacing=1.15)
    ax.text(0.52, -0.40, 'VB\nCu 3d\n+ S 3p', fontsize=5.8, ha='right', va='center', color=TEAL * 0.8, linespacing=1.15)
    ax.set_xlim(0.0, 2.92); ax.set_ylim(-0.90, 3.65); ax.axis('off')


def toc_pbcu():
    from chem import draw
    from xtal import build
    from povrender import prune
    draw('OC(=O)c1cccnc1S', f'{TMP}/mna.png', (560, 520), font=34, bond_w=3.4,
         highlight=['[SX2H1]', 'n'], hcolor=(0.70, 0.90, 0.92), bonds_only=False)
    if not os.path.exists(f'{TMP}/pbcu.png'):
        at, bo, M = build('pbcu', 'Br', [(0, 5), (0, 1), (-0.5, 1.5)], shell=True)
        at, bo = prune(at, bo, min_span=4.0)
        render(at, bo, M[1], M[2], f'{TMP}/pbcu.png', width=1800)
    fig = plt.figure(figsize=(183 * MM, 80 * MM))
    letter(fig, 0.005, 0.99, 'a')
    img_ax(fig, [0.0, 0.40, 0.17, 0.42], f'{TMP}/mna.png')
    fig.text(0.085, 0.36, 'H$_2$mna', ha='center', fontsize=7, fontweight='bold')
    fig.text(0.085, 0.30, 'soft S, N donors\nhard COO$^-$ donor', ha='center', va='top', fontsize=6, color=GREY)
    arrow(fig, 0.170, 0.62, 0.225, 0.62)
    fig.text(0.1975, 0.66, 'Cu$^+$', ha='center', fontsize=7)
    fig.text(0.1975, 0.575, 'soft–soft\nCu–S, Cu–N', ha='center', va='top', fontsize=5.6, color=GREY)
    fig.text(0.257, 0.62, 'Cu–mna\nprecursor', ha='center', va='center', fontsize=6.3,
             bbox=dict(boxstyle='round,pad=0.35', fc='#EEF6F7', ec='#9CCFD4', lw=0.6))
    arrow(fig, 0.290, 0.62, 0.345, 0.62)
    fig.text(0.3175, 0.66, 'PbBr$_2$', ha='center', fontsize=7)
    fig.text(0.3175, 0.575, 'hard–borderline\nPb–O, Pb–Br', ha='center', va='top', fontsize=5.6, color=GREY)
    img_ax(fig, [0.355, 0.10, 0.35, 0.88], f'{TMP}/pbcu.png')
    fig.text(0.53, 0.035, 'TJU-88(Br), view along $b$', ha='center', fontsize=6.5)
    key(fig, 0.375, 0.105, ['Pb', 'Cu', 'Br', 'S', 'N', 'O', 'C'], dx=0.043)
    letter(fig, 0.725, 0.99, 'b')
    ax = fig.add_axes([0.745, 0.10, 0.25, 0.86])
    pbcu_bands(ax)
    fig.text(0.865, 0.035, 'MLCT excitation; band edges from PDOS, gaps to scale', ha='center', fontsize=5.6, color=GREY)
    save(fig, 'toc_pbcu')


def wl_rgb(w):
    """Approximate sRGB of a visible wavelength (nm), for the spectrum strip only."""
    if w < 380 or w > 700: return (0.92, 0.92, 0.92)
    if w < 440: r, g, bl = (440 - w) / 60, 0, 1
    elif w < 490: r, g, bl = 0, (w - 440) / 50, 1
    elif w < 510: r, g, bl = 0, 1, (510 - w) / 20
    elif w < 580: r, g, bl = (w - 510) / 70, 1, 0
    elif w < 645: r, g, bl = 1, (645 - w) / 65, 0
    else: r, g, bl = 1, 0, 0
    f = 0.35 + 0.65 * (w - 380) / 40 if w < 420 else (0.35 + 0.65 * (700 - w) / 50 if w > 650 else 1)
    return tuple(np.clip(np.array([r, g, bl]) * f * 0.85 + 0.15 * (1 - f * 0.0), 0, 1))


def toc_tmof():
    from chem import draw
    from xtal import build
    from povrender import prune
    draw('OC(=O)c1ccc2c(c1)Cc1cc(C(=O)O)ccc1-2', f'{TMP}/l23.png', (1000, 430), highlight=['c[CH2;R]c'], hcolor=(0.70, 0.84, 0.95))
    draw('OC(=O)c1ccc2c(c1)C(=O)c1cc(C(=O)O)ccc1-2', f'{TMP}/l24.png', (1000, 480), highlight=['c[C;R](=O)c'], hcolor=(1.0, 0.78, 0.62))
    draw('NCc1ccccc1', f'{TMP}/bza.png', (420, 300), font=52, bond_w=3.6)
    draw('C(=NCc1ccccc1)c1ccccc1', f'{TMP}/imine.png', (900, 300), font=52, bond_w=3.6)
    if not os.path.exists(f'{TMP}/tmof.png'):
        at, bo, M = build('tmof24', 'Cl', [(-0.02, 2.02), (-0.02, 2.02), (0, 1)], shell=True)
        at, bo = prune(at, bo, min_span=8.0)
        render(at, bo, M[2], M[1], f'{TMP}/tmof.png', width=1800, poly={'Pb': {'Cl', 'O'}},
               poly_col={'Pb': (0.42, 0.62, 0.82)}, poly_alpha=0.85)
    fig = plt.figure(figsize=(183 * MM, 82 * MM))
    letter(fig, 0.005, 0.99, 'a')
    fig.text(0.15, 0.95, 'TMOF-23 linker: –CH$_2$– bridge', ha='center', fontsize=6.5, color=BLUE, fontweight='bold')
    img_ax(fig, [0.01, 0.58, 0.28, 0.35], f'{TMP}/l23.png')
    arrow(fig, 0.15, 0.575, 0.15, 0.475, lw=1.1)
    fig.text(0.165, 0.525, 'CH$_2$ → C=O (acceptor)', fontsize=6, va='center')
    img_ax(fig, [0.01, 0.07, 0.28, 0.38], f'{TMP}/l24.png')
    fig.text(0.15, 0.045, 'TMOF-24 linker: fluorenone C=O', ha='center', fontsize=6.5, color=VERM, fontweight='bold')

    letter(fig, 0.30, 0.99, 'b')
    img_ax(fig, [0.30, 0.10, 0.36, 0.86], f'{TMP}/tmof.png')
    fig.text(0.48, 0.045, 'TMOF-24, view along $c$', ha='center', fontsize=6.3)
    key(fig, 0.36, 0.095, ['Pb', 'Na', 'Cl', 'O', 'C'], dx=0.05)

    # c: photocatalytic reaction
    letter(fig, 0.675, 0.99, 'c')
    img_ax(fig, [0.675, 0.73, 0.085, 0.16], f'{TMP}/bza.png')
    fig.text(0.675, 0.81, '2', fontsize=7, va='center', ha='left')
    arrow(fig, 0.765, 0.81, 0.835, 0.81, lw=0.9)
    fig.text(0.80, 0.85, 'O$_2$, visible light', fontsize=5.6, ha='center', va='bottom')
    fig.text(0.80, 0.77, 'MOF, 2 h', fontsize=5.6, ha='center', va='top')
    img_ax(fig, [0.835, 0.73, 0.16, 0.16], f'{TMP}/imine.png')
    rows = [('TMOF-23', 32, BLUE), ('TMOF-24', 99, VERM)]
    ax = fig.add_axes([0.745, 0.55, 0.235, 0.14])
    for k, (n, v, c) in enumerate(rows):
        y = 1 - k
        ax.add_patch(FancyBboxPatch((0, y - 0.17), 100, 0.34, boxstyle='round,pad=0,rounding_size=0.17', fc='#EFEFEF', ec='none', mutation_aspect=1 / 60))
        ax.add_patch(FancyBboxPatch((0, y - 0.17), v, 0.34, boxstyle='round,pad=0,rounding_size=0.17', fc=c, ec='none', mutation_aspect=1 / 60))
        ax.text(-3, y, n, fontsize=6, ha='right', va='center', color=c, fontweight='bold')
        ax.text(min(v, 100) + 3 if v < 80 else v - 3, y, f'{v}%', fontsize=6.3, va='center',
                ha='left' if v < 80 else 'right', color=INK if v < 80 else 'white', fontweight='bold')
    ax.set_xlim(0, 100); ax.set_ylim(-0.5, 1.5); ax.axis('off')
    fig.text(0.86, 0.51, 'conversion · TMOF-24 keeps >95% over 10 cycles', fontsize=5.4, color=GREY, ha='center', va='top')

    # d: absorption onset on the visible spectrum
    letter(fig, 0.675, 0.42, 'd')
    ax = fig.add_axes([0.745, 0.13, 0.235, 0.24])
    lam = np.linspace(380, 700, 400)
    ax.imshow(np.array([[wl_rgb(w) for w in lam]]), extent=(380, 700, 2.15, 2.45), aspect='auto', zorder=1)
    for k, (n, edge, c) in enumerate((('TMOF-23', 450, BLUE), ('TMOF-24', 535, VERM))):
        y = 1.45 - k * 0.85
        g = np.linspace(380, edge, 200)
        ax.fill_between(g, y - 0.16, y + 0.16, color=c, alpha=0.18, lw=0, zorder=2)
        tail = np.linspace(edge - 25, edge, 50)
        ax.plot([edge, edge], [y - 0.26, y + 0.26], color=c, lw=1.4, zorder=3)
        ax.plot([edge, edge], [y + 0.26, 2.15], color=c, lw=0.5, ls=(0, (1.5, 1.5)), zorder=3)
        ax.text(edge + 6, y, f'{edge} nm', fontsize=6.3, va='center', color=c, fontweight='bold')
        ax.text(376, y, n, fontsize=6, ha='right', va='center', color=c, fontweight='bold')
    farrow(ax, (452, 1.02), (533, 1.02), color=INK, lw=0.7, ms=5)
    ax.text(492, 0.97, '+85 nm', fontsize=5.8, ha='center', va='top')
    ax.set_xlim(380, 700); ax.set_ylim(0.3, 2.5)
    ax.set_yticks([]); ax.set_xticks([400, 500, 600, 700])
    for sname in ('top', 'right', 'left'): ax.spines[sname].set_visible(False)
    ax.set_xlabel('Absorption onset, wavelength (nm)', labelpad=2)
    save(fig, 'toc_tmof')


def toc_tzpy():
    from chem import draw
    from povrender import basis, RAD
    import tzpy_chain, tzpy_select as T, json
    draw('c1cc(ccn1)-c1nc2sc(nc2s1)-c1ccncc1', f'{TMP}/tzpyL.png', (1100, 330), font=30,
         highlight=['c1nc2sc(nc2s1)'], hcolor=(1.0, 0.92, 0.62))
    if not os.path.exists(f'{TMP}/tzpy.png'):
        render(T.ATOMS, T.BONDS, T.VIEW, T.UP, f'{TMP}/tzpy.png', width=1800, poly={'Pb': {'I', 'N'}},
               poly_col={'Pb': (0.55, 0.45, 0.70)}, poly_alpha=0.5, poly_vertices=T.POLYV)
    V = {'Cl': 839.9, 'Br': 872.0, 'I': 935.1}
    ch = {}
    view = up = None
    for X in ('Cl', 'Br', 'I'):
        atoms, bonds, pv, v, b, axis = tzpy_chain.chain(X)
        if view is None:
            t = np.radians(38)
            view = np.cos(t) * v + np.sin(t) * axis
            up = axis - (axis @ view) * view
        pad = 20
        im = render(atoms, bonds, view, up, f'{TMP}/chain_{X}.png', width=1500, poly={'Pb': {X, 'N'}},
                    poly_col={'Pb': (0.50, 0.42, 0.66)}, poly_alpha=0.82, poly_vertices=pv, pad=pad)
        R = basis(view, up)
        P = np.array([a[1] for a in atoms]) @ R.T
        r = np.array([RAD[a[0]] for a in atoms])
        lo = (P[:, :2] - r[:, None]).min(0); hi = (P[:, :2] + r[:, None]).max(0)
        sc = (im.width - 2 * pad) / (hi[0] - lo[0])
        ext = [lo[0] - pad / sc, hi[0] + pad / sc, lo[1] - pad / sc, lo[1] - pad / sc + im.height / sc]
        pb = P[[k for k, a in enumerate(atoms) if a[0] == 'Pb'], :2]
        a = np.array(im.convert('RGBA')).astype(float)
        ch[X] = (a.astype(np.uint8), ext, pb, P[:, 1].min() - r.max())

    fig = plt.figure(figsize=(183 * MM, 82 * MM))
    letter(fig, 0.005, 0.99, 'a')
    img_ax(fig, [0.0, 0.70, 0.36, 0.24], f'{TMP}/tzpyL.png')
    fig.text(0.18, 0.67, 'TzPy (thiazolo[5,4-$d$]thiazole core)', ha='center', fontsize=6.3)

    letter(fig, 0.005, 0.58, 'b')
    ax = fig.add_axes([0.07, 0.08, 0.31, 0.50])
    gap = 7.4
    x_ref = None
    for k, X in enumerate(('Cl', 'Br', 'I')):
        im, ext, pb, ymin = ch[X]
        pb = pb[np.argsort(pb[:, 0])]
        dx = -pb[0, 0]; dy = -k * gap - pb[:, 1].mean()
        ax.imshow(np.array(im), extent=(ext[0] + dx, ext[1] + dx, ext[2] + dy, ext[3] + dy), zorder=2, interpolation='lanczos')
        xs = pb[:, 0] + dx; y0 = -k * gap
        if x_ref is None: x_ref = xs
        yb = ymin + dy - 0.35
        ax.annotate('', xy=(xs[1], yb), xytext=(xs[0], yb), arrowprops=dict(arrowstyle='<->', lw=0.6, color=INK, shrinkA=0, shrinkB=0, mutation_scale=5))
        ax.text((xs[0] + xs[1]) / 2, yb - 0.25, f'$b$ = {xs[1] - xs[0]:.2f} Å', fontsize=6, ha='center', va='top')
        ax.text(xs[-1] + 3.3, y0 + 0.5, f'X = {X}', fontsize=6.5, fontweight='bold', color=COL[X], va='center')
        ax.text(xs[-1] + 3.3, y0 - 0.9, f'$V$ = {V[X]:.1f} Å$^3$', fontsize=5.8, color=GREY, va='center')
    for xv in x_ref[1:]:
        ax.plot([xv, xv], [3.0, -2 * gap - 3.2], color=VERM, lw=0.45, ls=(0, (1.5, 1.5)), zorder=3)
    ax.set_xlim(-3.4, x_ref[-1] + 9.6); ax.set_ylim(-2 * gap - 4.4, 3.6); ax.set_aspect('equal'); ax.axis('off')
    fig.text(0.215, 0.035, 'same scale; dotted lines mark the Cl repeat. All $P$2/$c$, same topology', ha='center', fontsize=5.6, color=GREY)

    letter(fig, 0.40, 0.99, 'c')
    img_ax(fig, [0.42, 0.11, 0.50, 0.86], f'{TMP}/tzpy.png')
    fig.text(0.67, 0.035, 'TzPy–PbI$_2$: edge-sharing PbI$_4$N$_2$ chains along $b$, bridged by one TzPy sheet', ha='center', fontsize=6.3)
    key(fig, 0.52, 0.095, ['Pb', 'I', 'S', 'N', 'C'], dx=0.05)
    fig.patches.append(FancyArrowPatch((0.955, 0.42), (0.955, 0.62), transform=fig.transFigure, arrowstyle='-|>', mutation_scale=7, lw=0.8, color='black'))
    fig.text(0.965, 0.52, '$b$', fontsize=7, va='center')
    save(fig, 'toc_tzpy')


if __name__ == '__main__':
    which = sys.argv[1:] or ['osc', 'pbcu', 'tmof', 'tzpy']
    for w in which: globals()['toc_' + w]()
    print('ok', which)
