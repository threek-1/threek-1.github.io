"""Summary figures for the validation-first ML project (Nature house style, matplotlib).

halide(): a, schematic of the label problem (four readings of one spectrum; synthetic curve, labelled as such);
b, source-grouped nested CV; c, out-of-fold MAE (group-bootstrap interval as a line, seed ticks for the
networks only, untruncated axis); d, paired MAE differences; e, endpoint-rule disagreement per Empa2026
library as a unit chart, with the persistence-gate outcome.
esol(): ESOL RMSE under four protocols, as arrows from the ESOL baseline to the best new model.
Numbers: fig1a_model_scores.csv, fig1a_seed_ticks.csv and the manuscript text. Palette checked with the
dataviz validator (#D55E00, #0072B2, #009E73 pass in light mode).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
import nature_ml  # noqa  rcParams

OUT = os.path.join(HERE, '..', '..', 'assets', 'figures')
TMP = '/tmp/toc'
MM = 1 / 25.4
VERM, BLUE, GREEN, GREY, LIGHT, INK = '#D55E00', '#0072B2', '#009E73', '#7F7F7F', '#E6E6E6', '#1A1A1A'
plt.rcParams.update({'svg.fonttype': 'path'})


def letter(fig, x, y, s):
    fig.text(x, y, s, fontsize=8, fontweight='bold', va='top', ha='left')


def clean(ax, left=False):
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    if not left:
        ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)


# ---------------------------------------------------------------- a: label schematic
def panel_labels(ax):
    E = np.linspace(2.2, 3.25, 900)
    Eg, w = 2.62, 0.045
    absn = 0.70 / (1 + np.exp(-(E - Eg) / w)) + 0.40 * np.exp(-((E - 2.76) / 0.05) ** 2) + 0.20 * np.clip(E - 2.62, 0, None)
    absn = absn / absn.max()
    pl = 0.55 * np.exp(-((E - 2.42) / 0.05) ** 2)
    ax.fill_between(E, 0, pl, color=GREEN, alpha=0.12, lw=0)
    ax.plot(E, pl, color=GREEN, lw=1.0)
    ax.plot(E, absn, color=INK, lw=1.1)
    f = lambda e: np.interp(e, E, absn)
    dd = np.gradient(absn, E); m_ = (E > 2.5) & (E < 2.76)
    Eg = E[m_][np.argmax(dd[m_])]
    s_ = (f(Eg + 0.002) - f(Eg - 0.002)) / 0.004
    e_tauc = Eg - f(Eg) / s_
    xx = np.linspace(e_tauc, Eg + 0.07, 10)
    ax.plot(xx, f(Eg) + s_ * (xx - Eg), color=GREY, lw=0.6, ls=(0, (2, 1.2)))
    marks = [(2.42, 0.55, 'PL peak', GREEN), (2.50, f(2.50), 'edge: lowest-\nenergy inflection', BLUE),
             (e_tauc, 0.0, 'Tauc gap', GREY), (Eg, f(Eg), 'edge: steepest\nslope', VERM),
             (2.76, f(2.76), 'absorption\nmaximum', INK)]
    lx = [2.27, 2.47, 2.67, 2.87, 3.07]
    ly = 1.30
    for (e, yv, lab, c), x_l in zip(marks, lx):
        ax.plot([e], [yv], 'o', ms=3.4, mfc='white', mec=c, mew=0.9, zorder=5)
        ax.plot([e, e, x_l], [yv + 0.03, 1.10, ly - 0.05], color=c, lw=0.5)
        ax.text(x_l, ly, lab, ha='center', va='bottom', fontsize=5.6, color=c, linespacing=1.05)
    ax.annotate('', xy=(Eg, -0.07), xytext=(2.50, -0.07),
                arrowprops=dict(arrowstyle='<->', lw=0.6, color=INK, shrinkA=0, shrinkB=0, mutation_scale=5))
    ax.text((Eg + 2.50) / 2, -0.11, 'two admissible "edges"', fontsize=5.5, ha='center', va='top')
    ax.text(3.22, 0.98, 'absorption', fontsize=5.8, ha='right', color=INK)
    ax.text(2.34, 0.42, 'PL', fontsize=5.8, ha='right', color=GREEN)
    ax.set_xlim(2.2, 3.25); ax.set_ylim(-0.30, 1.62)
    ax.set_yticks([]); ax.set_xticks([])
    for sp in ('left', 'top', 'right'): ax.spines[sp].set_visible(False)
    ax.set_xlabel('Photon energy  →', labelpad=2)
    ax.text(3.25, -0.30, 'schematic, not data', fontsize=5.2, color=GREY, ha='right', va='bottom')


# ---------------------------------------------------------------- b: grouped nested CV
def panel_cv(ax):
    rng = np.random.default_rng(3)
    sizes = rng.choice([1, 1, 1, 2, 2, 3, 4], 30)
    folds = np.arange(30) % 5
    x = 0.0
    W = 0.95 / sizes.sum() * 1.0
    ax.text(0.0, 0.98, '168 structures in 107 source groups (30 shown)', fontsize=5.8, va='top')
    for r in range(5):
        y = 0.70 - r * 0.15
        x = 0.0
        for g, (n, f) in enumerate(zip(sizes, folds)):
            test = f == r
            for j in range(n):
                ax.add_patch(Rectangle((x + j * W, y), W * 0.92, 0.10, fc=VERM if test else '#BFD7EA', ec='none'))
            ax.add_patch(Rectangle((x - W * 0.04, y - 0.012), n * W, 0.124, fc='none', ec=INK if test else 'none', lw=0.35))
            x += n * W + W * 0.35
        ax.text(-0.015, y + 0.05, f'fold {r + 1}', fontsize=5.5, ha='right', va='center')
    ax.add_patch(Rectangle((0.0, -0.13), 0.025, 0.06, fc=VERM, ec='none'))
    ax.text(0.035, -0.10, 'held-out groups', fontsize=5.5, va='center')
    ax.add_patch(Rectangle((0.28, -0.13), 0.025, 0.06, fc='#BFD7EA', ec='none'))
    ax.text(0.315, -0.10, 'training (inner CV for tuning)', fontsize=5.5, va='center')
    ax.text(0.0, -0.21, 'Every structure from one source stays on one side of the split.', fontsize=5.5, color=GREY, va='center')
    ax.set_xlim(-0.11, x + 0.01); ax.set_ylim(-0.27, 1.0); ax.axis('off')


# ---------------------------------------------------------------- c: MAE
ROWS = [('SOAP + ridge', 'kernel, deterministic', 0.229818, (0.181221, 0.291783), (), VERM),
        ('CompositionNet', 'MLP, 4.9k params', 0.283004, (0.230037, 0.348486), (0.281179, 0.285896, 0.281936), BLUE),
        ('ContinuousFilterNet', 'conv., 15.4k params', 0.286251, (0.233145, 0.357991), (0.292228, 0.273654, 0.292870), BLUE),
        ('GatedCrystalNet', 'graph conv., 17.7k', 0.290758, (0.240157, 0.356056), (0.300116, 0.273885, 0.298275), BLUE)]


def panel_mae(ax):
    nlo = min(r[2] for r in ROWS[1:]); nhi = max(r[2] for r in ROWS[1:])
    ax.axvspan(nlo, nhi, color=BLUE, alpha=0.10, lw=0, zorder=0)
    for v, lab in ((0.4683, 'mean'), (0.4744, 'median')):
        ax.axvline(v, color=GREY, lw=0.5, ls=(0, (2, 1.5)), zorder=1)
    ax.text(0.462, 0.95, 'training-fold\nmean | median', fontsize=5.2, color=GREY, ha='right', va='center', linespacing=1.05)
    for i, (lab, sub, m, ci, seeds, c) in enumerate(ROWS):
        y = -i
        ax.plot(ci, [y, y], color=c, lw=1.0, solid_capstyle='butt', zorder=2)
        for s_ in seeds:
            ax.plot([s_, s_], [y - 0.2, y + 0.2], color=c, lw=0.7, zorder=3)
        if seeds:
            ax.plot(m, y, 'o', ms=4.2, mfc=c, mec='white', mew=0.6, zorder=4)
        else:
            ax.plot(m, y, 'D', ms=4.2, mfc=c, mec='white', mew=0.6, zorder=4)
        ax.text(ci[1] + 0.006, y, f'{m:.3f}', fontsize=5.8, va='center', color=c, fontweight='bold' if not seeds else 'normal')
        ax.text(0.003, y + 0.02, lab, fontsize=6, ha='right', va='bottom', transform=ax.get_yaxis_transform(), color=INK)
        ax.text(0.003, y - 0.04, sub, fontsize=5.2, ha='right', va='top', transform=ax.get_yaxis_transform(), color=GREY)
    ax.set_yticks([]); ax.set_ylim(-3.55, 1.25)
    ax.set_xlim(0.0, 0.50); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5], ['0', '0.1', '0.2', '0.3', '0.4', '0.5'])
    ax.set_xlabel('Out-of-fold MAE (eV)'); clean(ax)
    # legend for the two variance sources
    y0 = 0.95
    ax.plot([0.02, 0.06], [y0, y0], color=INK, lw=1.0); ax.text(0.068, y0, 'group bootstrap 95%', fontsize=5.2, va='center')
    ax.plot([0.04, 0.04], [y0 - 0.5 - 0.18, y0 - 0.5 + 0.18], color=INK, lw=0.7); ax.text(0.068, y0 - 0.5, 'seed refits (×3)', fontsize=5.2, va='center')


# ---------------------------------------------------------------- d: paired differences
PAIRS = [('CompositionNet', 0.0532, (0.0313, 0.0766)), ('ContinuousFilterNet', 0.0564, (0.0357, 0.0790)),
         ('GatedCrystalNet', 0.0609, (0.0333, 0.0907)),
         ('Cont. − Comp.', 0.0032, (-0.0161, 0.0234)), ('Gated − Cont.', 0.0045, (-0.0191, 0.0293)),
         ('Gated − Comp.', 0.0078, (-0.0193, 0.0344))]


def panel_paired(ax):
    ax.axvspan(0, 0.105, color=VERM, alpha=0.06, lw=0, zorder=0)
    ax.axvline(0, color=INK, lw=0.6, zorder=1)
    ys = [0, -1, -2, -3.7, -4.7, -5.7]
    for (lab, d, ci), y in zip(PAIRS, ys):
        c = VERM if ci[0] > 0 else BLUE
        ax.plot(ci, [y, y], color=c, lw=1.0, solid_capstyle='butt', zorder=2)
        ax.plot(d, y, 'o', ms=3.8, mfc=c if ci[0] > 0 else 'white', mec=c, mew=0.8, zorder=3)
        ax.text(-0.035, y, lab, fontsize=5.6, ha='right', va='center')
    ax.text(-0.035, 0.95, 'network − SOAP', fontsize=6, ha='right', va='center', fontweight='bold', color=VERM)
    ax.text(-0.035, -2.75, 'between networks', fontsize=6, ha='right', va='center', fontweight='bold', color=BLUE)
    ax.text(0.102, 0.95, 'SOAP better →', fontsize=5.4, ha='right', va='center', color=VERM)
    ax.text(0.102, -2.75, 'all intervals cross 0', fontsize=5.4, ha='right', va='center', color=BLUE)
    ax.set_xlim(-0.03, 0.105); ax.set_ylim(-6.3, 1.4)
    ax.set_xticks([-0.025, 0, 0.025, 0.05, 0.075, 0.10], ['', '0', '', '0.05', '', '0.10'])
    ax.set_yticks([]); ax.set_xlabel('Paired ΔMAE (eV)'); clean(ax)


# ---------------------------------------------------------------- e: endpoint disagreement unit chart
def panel_units(ax):
    libs = ['K100', 'K101', 'K102', 'K103', 'K104', 'K105', 'K106', 'K107', 'K108']
    dis = {'K100': 34, 'K101': 15, 'K103': 20}
    n, cols = 44, 22
    s = 1.0
    for r, L in enumerate(libs):
        k = dis.get(L, 0)
        y0 = -r * 2.75
        for j in range(n):
            cx = j % cols; cy = j // cols
            on = j < k
            ax.add_patch(Rectangle((cx * s, y0 - cy * 1.1), 0.82, 0.82, fc=VERM if on else LIGHT, ec='none'))
        ax.text(-0.8, y0 - 0.15, L, fontsize=5.6, ha='right', va='center', color=INK if k else GREY)
        ax.text(cols + 0.6, y0 - 0.15, f'{k}/44' if k else '0', fontsize=5.6, ha='left', va='center',
                color=VERM if k else GREY, fontweight='bold' if k else 'normal')
    ax.set_xlim(-4.2, cols + 4.2); ax.set_ylim(-8 * 2.75 - 1.6, 1.6); ax.set_aspect('equal'); ax.axis('off')


def halide():
    fig = plt.figure(figsize=(183 * MM, 132 * MM))
    letter(fig, 0.005, 0.995, 'a')
    fig.text(0.03, 0.995, 'One spectrum, five literature labels', fontsize=7, fontweight='bold', va='top')
    panel_labels(fig.add_axes([0.03, 0.60, 0.45, 0.33]))
    letter(fig, 0.52, 0.995, 'b')
    fig.text(0.545, 0.995, 'Source-grouped nested cross-validation', fontsize=7, fontweight='bold', va='top')
    panel_cv(fig.add_axes([0.58, 0.60, 0.41, 0.34]))

    fig.add_artist(plt.Line2D([0.01, 0.99], [0.535, 0.535], color=LIGHT, lw=0.6))
    letter(fig, 0.005, 0.515, 'c')
    fig.text(0.03, 0.515, 'A kernel model beats three networks', fontsize=7, fontweight='bold', va='top')
    panel_mae(fig.add_axes([0.155, 0.09, 0.225, 0.36]))
    letter(fig, 0.40, 0.515, 'd')
    fig.text(0.425, 0.515, 'Paired differences, same resamples', fontsize=7, fontweight='bold', va='top')
    panel_paired(fig.add_axes([0.525, 0.09, 0.17, 0.36]))
    letter(fig, 0.715, 0.515, 'e')
    fig.text(0.74, 0.515, 'The two "edges" disagree', fontsize=7, fontweight='bold', va='top')
    ax = fig.add_axes([0.715, 0.19, 0.28, 0.29]); panel_units(ax)
    fig.text(0.855, 0.17, '69 of 396 positions (17.4%), median shift 105 meV', fontsize=5.6, ha='center', va='top', color=VERM)
    fig.text(0.855, 0.125, 'Fixed rule + persistence gate:', fontsize=5.6, ha='center', va='top', fontweight='bold')
    fig.text(0.855, 0.097, 'accepted disagreements 21 → 1\nsimulated background accepted 29.7% → 1.0%\ncoverage 68.4% → 61.6%',
             fontsize=5.4, ha='center', va='top', linespacing=1.25)
    fig.savefig(os.path.join(OUT, 'halide_ml.svg'))
    fig.savefig(os.path.join(OUT, 'halide_ml.png'), dpi=400, facecolor='white')
    fig.savefig(f'{TMP}/halide_ml_prev.png', dpi=220, facecolor='white')
    plt.close(fig)


def esol():
    fig = plt.figure(figsize=(120 * MM, 66 * MM))
    ax = fig.add_axes([0.24, 0.22, 0.72, 0.62])
    rows = [('Random split', 1117, 0.591, 0.911, 1.099, (0.557, 0.636)),
            ('Scaffold groups (S1)', 1117, 0.793, 0.911, 1.099, None),
            ('Ring scaffolds (S2)', 801, 0.775, 0.954, 1.076, None),
            ('Acyclic only (S3)', 316, 0.509, 0.790, 1.154, None)]
    for i, (lab, n, new, es, fx, ci) in enumerate(rows):
        y = -i
        ax.plot([0.4, 1.2], [y, y], color=LIGHT, lw=0.4, zorder=0)
        if ci:
            ax.add_patch(FancyBboxPatch((ci[0], y - 0.14), ci[1] - ci[0], 0.28, boxstyle='round,pad=0,rounding_size=0.02',
                                        fc=VERM, alpha=0.22, ec='none', zorder=1))
        ax.add_patch(FancyArrowPatch((es - 0.012, y), (new + 0.018, y), arrowstyle='-|>', mutation_scale=7, lw=1.1,
                                     color=VERM, zorder=2, shrinkA=0, shrinkB=0))
        ax.plot(fx, y, 's', ms=3.6, mfc='white', mec=GREY, mew=0.8, zorder=3)
        ax.plot(es, y, 'o', ms=4.0, mfc=GREY, mec='white', mew=0.6, zorder=3)
        ax.plot(new, y, 'o', ms=4.6, mfc=VERM, mec='white', mew=0.6, zorder=4)
        red = (es - new) / es * 100
        ax.text((ci[0] if ci else new) - 0.02, y, f'{new:.3f}', ha='right', va='center', fontsize=6, color=VERM, fontweight='bold')
        ax.text((es + new) / 2, y + 0.2, f'−{red:.0f}%', ha='center', va='bottom', fontsize=5.6, color=INK)
        ax.text(0.38, y + 0.08, lab, fontsize=6.2, ha='right', va='bottom', transform=ax.get_yaxis_transform() if False else ax.transData)
        ax.text(0.38, y - 0.06, f'n = {n:,}', fontsize=5.4, ha='right', va='top', color=GREY)
    ax.set_xlim(0.4, 1.2); ax.set_ylim(-3.55, 0.8)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2]); ax.set_yticks([])
    ax.set_xlabel('Pooled out-of-fold RMSE (log S)'); clean(ax)
    ax.spines['bottom'].set_bounds(0.4, 1.2)
    h = [plt.Line2D([], [], ls='', marker='o', ms=4.6, mfc=VERM, mec='white', label='best new model (RDKit desc., SVR/XGB)'),
         plt.Line2D([], [], ls='', marker='o', ms=4.0, mfc=GREY, mec='white', label='ESOL'),
         plt.Line2D([], [], ls='', marker='s', ms=3.6, mfc='white', mec=GREY, label='ESOL, fixed coefficients')]
    fig.legend(handles=h, loc='upper left', bbox_to_anchor=(0.01, 0.995), ncol=3, frameon=False, handletextpad=0.3,
               columnspacing=1.0, fontsize=5.6)
    fig.text(0.02, 0.025, 'Shaded: 95% cluster-bootstrap interval. Scaffold splitting itself drives the main error jump (+0.148 log S).',
             fontsize=5.2, color=GREY)
    fig.savefig(os.path.join(OUT, 'esol_ml.svg'))
    fig.savefig(os.path.join(OUT, 'esol_ml.png'), dpi=400, facecolor='white')
    fig.savefig(f'{TMP}/esol_ml_prev.png', dpi=220, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    os.makedirs(TMP, exist_ok=True)
    which = sys.argv[1:] or ['halide', 'esol']
    for w in which: globals()[w]()
    print('ok', which)
