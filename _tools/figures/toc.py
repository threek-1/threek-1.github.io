"""Project summary figures (TOC style), one per research project.

Tools: RDKit (2D structures, chem.py), ASE + POV-Ray (crystal renders from the SCXRD data, povrender.py),
matplotlib in Nature house style (183 mm wide, 5-7 pt sans-serif, 8 pt bold panel letters, Okabe-Ito
colours checked with the dataviz skill validator). All numbers are from the manuscripts / theses.
Run: python3 _tools/figures/toc.py
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from PIL import Image
from chem import draw
from xtal import build
from povrender import render, prune, COL
import nature_ml  # noqa: F401  (applies the shared Nature rcParams)

OUT = os.path.join(HERE, '..', '..', 'assets', 'figures')
TMP = '/tmp/toc'; os.makedirs(TMP, exist_ok=True)
MM = 1 / 25.4
BLUE, VERM, PURPLE, GREY = '#0072B2', '#D55E00', '#5E3C99', '#7F7F7F'
HL_BLUE, HL_ORANGE = (0.70, 0.84, 0.95), (1.0, 0.78, 0.62)
plt.rcParams.update({'svg.fonttype': 'path'})


def img_ax(fig, rect, path):
    ax = fig.add_axes(rect); ax.imshow(Image.open(path)); ax.axis('off'); return ax


def letter(fig, x, y, s):
    fig.text(x, y, s, fontsize=8, fontweight='bold', va='top', ha='left')


def arrow(fig, x0, y0, x1, y1, lw=0.9):
    fig.patches.append(FancyArrowPatch((x0, y0), (x1, y1), transform=fig.transFigure, arrowstyle='-|>',
                                       mutation_scale=7, lw=lw, color='black'))


def key(fig, x, y, els, dx=0.042):
    for k, e in enumerate(els):
        fig.patches.append(plt.Circle((x + k * dx, y), 0.0042, transform=fig.transFigure, color=COL[e], ec='none'))
        fig.text(x + k * dx + 0.008, y, e, fontsize=6, va='center')


def dumbbell(ax, labels, vals, colors, unit, xlim, fmt='{:.2f}', xticks=None):
    for i, (l, v, c) in enumerate(zip(labels, vals, colors)):
        ax.plot(v, -i, 'o', ms=4.2, mfc=c, mec='white', mew=0.5, zorder=3)
        ax.text(v, -i + 0.32, fmt.format(v), ha='center', va='bottom', fontsize=6, color='black')
    ax.set_yticks([-i for i in range(len(labels))], labels)
    ax.set_ylim(-len(labels) + 0.4, 0.9); ax.set_xlim(*xlim)
    if xticks is not None: ax.set_xticks(xticks)
    ax.set_xlabel(unit); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), dpi=400, facecolor='white')
    fig.savefig(os.path.join(TMP, name + '_prev.png'), dpi=220, facecolor='white')
    plt.close(fig)


# ------------------------------------------------------------------ Pb–Cu
def toc_pbcu():
    draw('OC(=O)c1cccnc1S', f'{TMP}/mna.png', (560, 520), font=34, bond_w=3.4,
         highlight=['[SX2H1]', 'n'], hcolor=(0.70, 0.90, 0.92), bonds_only=False)
    at, bo, M = build('pbcu', 'Br', [(0, 5), (0, 1), (-0.5, 1.5)], shell=True)
    at, bo = prune(at, bo, min_span=4.0)
    render(at, bo, M[1], M[2], f'{TMP}/pbcu.png', width=1800)

    fig = plt.figure(figsize=(183 * MM, 78 * MM))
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
    img_ax(fig, [0.36, 0.10, 0.35, 0.88], f'{TMP}/pbcu.png')
    fig.text(0.525, 0.035, 'TJU-88(Br), view along $b$', ha='center', fontsize=6.5)
    key(fig, 0.38, 0.105, ['Pb', 'Cu', 'Br', 'S', 'N', 'O', 'C'], dx=0.043)

    letter(fig, 0.74, 0.99, 'b')
    ax = fig.add_axes([0.80, 0.62, 0.18, 0.28])
    dumbbell(ax, ['Br', 'I'], [2.41, 2.35], [VERM, PURPLE], 'Optical gap (eV)', (2.30, 2.46), xticks=[2.30, 2.35, 2.40, 2.45])
    ax2 = fig.add_axes([0.80, 0.17, 0.18, 0.28])
    dumbbell(ax2, ['Br', 'I'], [123.3, 187.5], [VERM, PURPLE], 'TRPL $\\tau_{avg}$ (ns)', (100, 210), fmt='{:.0f}', xticks=[100, 150, 200])
    fig.text(0.89, 0.965, 'TJU-88(X)', ha='center', fontsize=6.5, fontweight='bold')
    save(fig, 'toc_pbcu')


# ------------------------------------------------------------------ TMOF-24
def toc_tmof():
    draw('OC(=O)c1ccc2c(c1)Cc1cc(C(=O)O)ccc1-2', f'{TMP}/l23.png', (1000, 430), highlight=['c[CH2;R]c'], hcolor=HL_BLUE)
    draw('OC(=O)c1ccc2c(c1)C(=O)c1cc(C(=O)O)ccc1-2', f'{TMP}/l24.png', (1000, 480), highlight=['c[C;R](=O)c'], hcolor=HL_ORANGE)
    at, bo, M = build('tmof24', 'Cl', [(-0.02, 2.02), (-0.02, 2.02), (0, 1)], shell=True)
    at, bo = prune(at, bo, min_span=8.0)
    render(at, bo, M[2], M[1], f'{TMP}/tmof.png', width=1800, poly={'Pb': {'Cl', 'O'}},
           poly_col={'Pb': (0.42, 0.62, 0.82)}, poly_alpha=0.85)

    fig = plt.figure(figsize=(183 * MM, 80 * MM))
    letter(fig, 0.005, 0.99, 'a')
    fig.text(0.15, 0.95, 'TMOF-23 linker: –CH$_2$– bridge', ha='center', fontsize=6.5, color=BLUE, fontweight='bold')
    img_ax(fig, [0.01, 0.58, 0.28, 0.35], f'{TMP}/l23.png')
    arrow(fig, 0.15, 0.575, 0.15, 0.475, lw=1.1)
    fig.text(0.165, 0.525, 'CH$_2$ → C=O', fontsize=6, va='center')
    img_ax(fig, [0.01, 0.07, 0.28, 0.38], f'{TMP}/l24.png')
    fig.text(0.15, 0.045, 'TMOF-24 linker: fluorenone C=O', ha='center', fontsize=6.5, color=VERM, fontweight='bold')

    letter(fig, 0.30, 0.99, 'b')
    img_ax(fig, [0.31, 0.10, 0.37, 0.86], f'{TMP}/tmof.png')
    fig.text(0.495, 0.045, 'TMOF-24, view along $c$ (PbO$_x$Cl$_y$ polyhedra)', ha='center', fontsize=6.2)
    key(fig, 0.37, 0.095, ['Pb', 'Na', 'Cl', 'O', 'C'], dx=0.05)

    letter(fig, 0.70, 0.99, 'c')
    ax = fig.add_axes([0.77, 0.58, 0.21, 0.34])
    ax.bar([0, 1], [32, 99], width=0.62, color=[BLUE, VERM], lw=0)
    for x, v in zip([0, 1], [32, 99]):
        ax.text(x, v + 3, f'{v}%', ha='center', va='bottom', fontsize=6.5)
    ax.set_xticks([0, 1], ['TMOF-23', 'TMOF-24']); ax.set_ylim(0, 118); ax.set_yticks([0, 50, 100])
    ax.set_ylabel('Benzylamine\nconversion (%)')
    ax.set_title('Aerobic oxidative coupling, 2 h', fontsize=6, pad=3, color=GREY)

    letter(fig, 0.70, 0.46, 'd')
    ax = fig.add_axes([0.77, 0.15, 0.21, 0.2])
    dumbbell(ax, ['TMOF-23', 'TMOF-24'], [450, 535], [BLUE, VERM], 'Absorption edge (nm)', (420, 560), fmt='{:.0f}',
             xticks=[450, 500, 550])
    save(fig, 'toc_tmof')


# ------------------------------------------------------------------ TzPy–PbX2
def toc_tzpy():
    import tzpy_select as T
    render(T.ATOMS, T.BONDS, T.VIEW, T.UP, f'{TMP}/tzpy.png', width=1800, poly={'Pb': {'I', 'N'}},
           poly_col={'Pb': (0.55, 0.45, 0.70)}, poly_alpha=0.5, poly_vertices=T.POLYV)
    draw('c1cc(ccn1)-c1nc2sc(nc2s1)-c1ccncc1', f'{TMP}/tzpyL.png', (1100, 330), font=30,
         highlight=['c1nc2sc(nc2s1)'], hcolor=(1.0, 0.92, 0.62))
    import json
    S = {s['id']: s for s in json.load(open(os.path.join(HERE, 'structures.json')))}['tzpy']['variants']
    V = {'Cl': 839.9, 'Br': 872.0, 'I': 935.1}
    B = {x: float(np.linalg.norm(np.array(S[x]['cell'])[1])) for x in ('Cl', 'Br', 'I')}

    fig = plt.figure(figsize=(183 * MM, 80 * MM))
    letter(fig, 0.005, 0.99, 'a')
    img_ax(fig, [0.0, 0.66, 0.34, 0.26], f'{TMP}/tzpyL.png')
    fig.text(0.17, 0.62, 'TzPy (thiazolo[5,4-$d$]thiazole core)', ha='center', fontsize=6.3)
    letter(fig, 0.005, 0.54, 'b')
    ax = fig.add_axes([0.075, 0.13, 0.11, 0.33])
    ax.plot([0, 1, 2], [V['Cl'], V['Br'], V['I']], '-o', color=BLUE, ms=4, mfc=BLUE, mec='white', mew=0.5, lw=0.8)
    ax.set_xticks([0, 1, 2], ['Cl', 'Br', 'I']); ax.set_xlim(-0.4, 2.4); ax.set_ylim(820, 950)
    ax.set_ylabel('Cell volume (Å$^3$)')
    ax = fig.add_axes([0.24, 0.13, 0.11, 0.33])
    ax.plot([0, 1, 2], [B['Cl'], B['Br'], B['I']], '-o', color=BLUE, ms=4, mfc=BLUE, mec='white', mew=0.5, lw=0.8)
    ax.set_xticks([0, 1, 2], ['Cl', 'Br', 'I']); ax.set_xlim(-0.4, 2.4); ax.set_ylim(4.0, 4.5)
    ax.set_ylabel('$b$, Pb···Pb repeat (Å)')
    fig.text(0.215, 0.035, 'TzPy–PbX$_2$ (X = Cl, Br, I): all monoclinic $P$2/$c$, same topology', ha='center', fontsize=6, color=GREY)

    letter(fig, 0.40, 0.99, 'c')
    img_ax(fig, [0.42, 0.11, 0.50, 0.86], f'{TMP}/tzpy.png')
    fig.text(0.67, 0.035, 'TzPy–PbI$_2$: edge-sharing PbI$_4$N$_2$ octahedra form chains along $b$; one TzPy sheet shown', ha='center', fontsize=6.3)
    key(fig, 0.52, 0.095, ['Pb', 'I', 'S', 'N', 'C'], dx=0.05)
    fig.patches.append(FancyArrowPatch((0.955, 0.42), (0.955, 0.62), transform=fig.transFigure, arrowstyle='-|>', mutation_scale=7, lw=0.8, color='black'))
    fig.text(0.965, 0.52, '$b$', fontsize=7, va='center')
    save(fig, 'toc_tzpy')


# ------------------------------------------------------------------ OSC
def toc_osc():
    from rdkit import Chem
    draw('[*]c1ccc(cc1)C(c1ccccc1)=C(c1ccccc1C)c1ccccc1C', f'{TMP}/wing.png', (900, 720), highlight=['[CH3]'],
         hcolor=HL_ORANGE, bonds_only=False, spread=['[CH3]'], font=32, labels={0: 'Y-core'})
    fig = plt.figure(figsize=(183 * MM, 76 * MM))
    letter(fig, 0.005, 0.99, 'a')
    fig.text(0.19, 0.95, 'Target: ortho-methyl TPE wing on a Y-series acceptor', ha='center', fontsize=6.5, fontweight='bold')
    img_ax(fig, [0.02, 0.12, 0.36, 0.80], f'{TMP}/wing.png')
    fig.text(0.19, 0.06, 'Two ortho-CH$_3$ groups on the distal alkene carbon restrict ring motion;\nlinker phenyl left unsubstituted to keep conjugation',
             ha='center', va='center', fontsize=5.8, color=GREY)

    letter(fig, 0.42, 0.99, 'b')
    ax = fig.add_axes([0.50, 0.20, 0.19, 0.66])
    ax.bar([0, 1], [0.1, 64.3], width=0.62, color=[BLUE, VERM], lw=0)
    ax.set_yscale('log'); ax.set_ylim(0.03, 300)
    for x, v in zip([0, 1], [0.1, 64.3]):
        ax.text(x, v * 1.35, f'{v:g}%', ha='center', va='bottom', fontsize=6.5)
    ax.set_xticks([0, 1], ['TPE-4mM\n(meta-CH$_3$)', 'TPE-4oM\n(ortho-CH$_3$)'])
    ax.set_ylabel('Solution $\\Phi_{PL}$ (%)')

    letter(fig, 0.72, 0.99, 'c')
    ax = fig.add_axes([0.80, 0.20, 0.18, 0.66])
    ax.bar([0, 1], [1.8, 6.2], width=0.62, color=[BLUE, VERM], lw=0)
    for x, v in zip([0, 1], [1.8, 6.2]):
        ax.text(x, v + 0.15, f'{v}', ha='center', va='bottom', fontsize=6.5)
    ax.set_xticks([0, 1], ['TPE-4mM', 'TPE-4oM']); ax.set_ylim(0, 7.5)
    ax.set_ylabel('S$_1$ barrier to photocyclisation\n(kcal mol$^{-1}$, calc.)')
    fig.text(0.74, 0.04, 'b, c: model TPEs after Gao et al., J. Phys. Chem. A 2017', ha='center', fontsize=5.6, color=GREY)
    save(fig, 'toc_osc')


if __name__ == '__main__':
    which = sys.argv[1:] or ['pbcu', 'tmof', 'tzpy', 'osc']
    for w in which: globals()['toc_' + w]()
    print('ok', which)
