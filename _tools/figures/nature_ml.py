"""ML figures in Nature house style (matplotlib).

Nature specs used: double column 183 mm, single column 89 mm; sans-serif text 5-7 pt;
bold lowercase panel letters 8 pt; line weights 0.25-1 pt; Okabe-Ito colour-blind-safe palette.
Numbers come from the manuscript tables and the seed table (fig1a_*.csv); nothing is re-fitted.
Run: python3 _tools/figures/nature_ml.py
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'figures')
MM = 1 / 25.4
OI = dict(orange='#E69F00', sky='#56B4E9', green='#009E73', blue='#0072B2',
          verm='#D55E00', purple='#CC79A7', grey='#7F7F7F', light='#D9D9D9')

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
    'font.size': 6.5, 'axes.labelsize': 7, 'axes.titlesize': 7, 'xtick.labelsize': 6, 'ytick.labelsize': 6,
    'legend.fontsize': 6, 'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'xtick.minor.width': 0.4, 'ytick.minor.width': 0.4, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
    'xtick.minor.size': 1.5, 'ytick.minor.size': 1.5, 'xtick.direction': 'out', 'ytick.direction': 'out',
    'axes.spines.top': False, 'axes.spines.right': False, 'lines.linewidth': 0.9,
    'svg.fonttype': 'none', 'savefig.transparent': False, 'figure.facecolor': 'white',
})


def letter(ax, s, x):
    # x in figure coordinates; aligned to the top of the axes
    top = ax.get_position().y1
    ax.figure.text(x, top + 0.02, s, fontsize=8, fontweight='bold', va='bottom', ha='left')


def halide():
    fig = plt.figure(figsize=(183 * MM, 62 * MM))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 0.95, 1.15], wspace=0.6, left=0.115, right=0.985, top=0.9, bottom=0.2)

    # a: grouped OOF MAE, group-bootstrap CI (line) + seed ticks (fitting variance)
    ax = fig.add_subplot(gs[0])
    rows = [('SOAP+Ridge', 0.229818, (0.181221, 0.291783), (), OI['verm']),
            ('CompositionNet', 0.283004, (0.230037, 0.348486), (0.281179, 0.285896, 0.281936), OI['blue']),
            ('ContinuousFilterNet', 0.286251, (0.233145, 0.357991), (0.292228, 0.273654, 0.292870), OI['blue']),
            ('GatedCrystalNet', 0.290758, (0.240157, 0.356056), (0.300116, 0.273885, 0.298275), OI['blue'])]
    for i, (lab, m, ci, seeds, c) in enumerate(rows):
        y = -i
        ax.plot(ci, [y, y], color=c, lw=0.9, solid_capstyle='butt', zorder=2)
        for s in seeds:
            ax.plot([s, s], [y - 0.17, y + 0.17], color=c, lw=0.6, zorder=3)
        if seeds:
            ax.plot(m, y, 'o', ms=3.6, mfc=c, mec='white', mew=0.5, zorder=4)
        else:
            ax.plot(m, y, 'D', ms=3.6, mfc='white', mec=c, mew=0.9, zorder=4)
    for v in (0.4683, 0.4744):
        ax.axvline(v, color=OI['grey'], lw=0.5, ls=(0, (2, 1.5)), zorder=1)
    ax.text(0.462, 0.62, 'Training-fold\nmean / median', ha='right', va='center', fontsize=5.5, color=OI['grey'])
    ax.set_yticks([-i for i in range(4)], [r[0] for r in rows])
    ax.set_ylim(-3.6, 0.9)
    ax.set_xlim(0.15, 0.50)
    ax.set_xticks([0.2, 0.3, 0.4, 0.5])
    ax.set_xticks([0.15, 0.25, 0.35, 0.45], minor=True)
    ax.set_xlabel('Out-of-fold MAE (eV)')
    ax.tick_params(axis='y', length=0)
    ax.spines['left'].set_visible(False)
    letter(ax, 'a', 0.005)

    # b: paired differences on identical resamples
    ax = fig.add_subplot(gs[1])
    pairs = [('Comp. − SOAP', 0.0532, (0.0313, 0.0766)), ('Cont. − SOAP', 0.0564, (0.0357, 0.0790)),
             ('Gated − SOAP', 0.0609, (0.0333, 0.0907)), ('Cont. − Comp.', 0.0032, (-0.0161, 0.0234)),
             ('Gated − Cont.', 0.0045, (-0.0191, 0.0293)), ('Gated − Comp.', 0.0078, (-0.0193, 0.0344))]
    for i, (lab, d, ci) in enumerate(pairs):
        y = -i - (0.5 if i >= 3 else 0)
        c = OI['verm'] if ci[0] > 0 else OI['blue']
        ax.plot(ci, [y, y], color=c, lw=0.9, solid_capstyle='butt')
        ax.plot(d, y, 'o', ms=3.2, mfc=c, mec='white', mew=0.5)
    ax.axvline(0, color='black', lw=0.6)
    ax.set_yticks([-i - (0.5 if i >= 3 else 0) for i in range(6)], [p[0] for p in pairs])
    ax.set_ylim(-6.1, 0.7)
    ax.set_xlim(-0.03, 0.10)
    ax.set_xticks([0, 0.05, 0.10], ['0', '0.05', '0.10'])
    ax.set_xticks([-0.025, 0.025, 0.075], minor=True)
    ax.set_xlabel('Paired ΔMAE (eV)')
    ax.tick_params(axis='y', length=0)
    ax.spines['left'].set_visible(False)
    letter(ax, 'b', 0.355)

    # c: endpoint-rule disagreement per Empa2026 library
    ax = fig.add_subplot(gs[2])
    libs = ['K100', 'K101', 'K102', 'K103', 'K104', 'K105', 'K106', 'K107', 'K108']
    dis = {'K100': 34, 'K101': 15, 'K103': 20}
    vals = [dis.get(L, 0) / 44 * 100 for L in libs]
    ax.bar(range(9), vals, width=0.7, color=[OI['verm'] if v else OI['light'] for v in vals], lw=0)
    for i, L in enumerate(libs):
        k = dis.get(L, 0)
        ax.text(i, vals[i] + 1.5, str(k), ha='center', va='bottom', fontsize=5.5,
                color='black' if k else OI['grey'])
    ax.set_xticks(range(9), [L[1:] for L in libs], fontsize=5.2)
    ax.set_xlabel('Empa2026 library (K…)')
    ax.set_ylabel('Discordant positions (%)')
    ax.set_ylim(0, 100)
    ax.set_xlim(-0.6, 8.6)
    ax.text(8.6, 97, '69 of 396 (17.4%)\nmedian shift 105 meV', ha='right', va='top', fontsize=5.5)
    letter(ax, 'c', 0.70)

    fig.savefig(os.path.join(OUT, 'halide_ml.svg'))
    fig.savefig('/tmp/prev/halide_ml.png', dpi=300)


def esol():
    fig, ax = plt.subplots(figsize=(89 * MM, 58 * MM))
    fig.subplots_adjust(left=0.36, right=0.97, top=0.86, bottom=0.2)
    rows = [('Random split', 'n = 1,117', 0.591, 0.911, 1.099, (0.557, 0.636)),
            ('Scaffold groups (S1)', 'n = 1,117', 0.793, 0.911, 1.099, None),
            ('Ring scaffolds (S2)', 'n = 801', 0.775, 0.954, 1.076, None),
            ('Acyclic only (S3)', 'n = 316', 0.509, 0.790, 1.154, None)]
    for i, (lab, n, new, es, fx, ci) in enumerate(rows):
        y = -i
        ax.plot([new, fx], [y, y], color=OI['light'], lw=0.8, zorder=1)
        if ci:
            ax.plot(ci, [y, y], color=OI['verm'], lw=2.2, alpha=0.35, solid_capstyle='butt', zorder=2)
        ax.plot(fx, y, 's', ms=3.2, mfc='white', mec=OI['grey'], mew=0.7, zorder=3)
        ax.plot(es, y, 'o', ms=3.4, mfc=OI['grey'], mec='white', mew=0.5, zorder=3)
        ax.plot(new, y, 'o', ms=3.8, mfc=OI['verm'], mec='white', mew=0.5, zorder=4)
        ax.text(new, y + 0.22, f'{new:.3f}', ha='center', va='bottom', fontsize=5.5, color=OI['verm'])
    ax.set_yticks([-i for i in range(4)], [f'{r[0]}\n{r[1]}' for r in rows])
    ax.tick_params(axis='y', length=0)
    ax.spines['left'].set_visible(False)
    ax.set_ylim(-3.5, 0.6)
    ax.set_xlim(0.4, 1.2)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2])
    ax.set_xlabel('Pooled out-of-fold RMSE (log S)')
    h = [plt.Line2D([], [], ls='', marker='o', ms=3.8, mfc=OI['verm'], mec='white', label='Best new model'),
         plt.Line2D([], [], ls='', marker='o', ms=3.4, mfc=OI['grey'], mec='white', label='ESOL'),
         plt.Line2D([], [], ls='', marker='s', ms=3.2, mfc='white', mec=OI['grey'], label='ESOL, fixed coefficients')]
    ax.legend(handles=h, loc='lower left', bbox_to_anchor=(-0.55, 1.0), ncol=3, frameon=False,
              handletextpad=0.2, columnspacing=0.9, borderaxespad=0.2)
    fig.savefig(os.path.join(OUT, 'esol_ml.svg'))
    fig.savefig('/tmp/prev/esol_ml.png', dpi=300)


if __name__ == '__main__':
    os.makedirs('/tmp/prev', exist_ok=True)
    halide(); esol(); print('ok')
