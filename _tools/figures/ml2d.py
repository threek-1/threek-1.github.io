"""Panels for the 2D metal-halide optics study (grouped evaluation + endpoint ambiguity).

All numbers are taken from the manuscript (Table 1, Sections 3.1-3.3); nothing is re-fitted here.
Run:  python3 _tools/figures/ml2d.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from figgen import Plot, OUT, CACC

CNN = '#3b6ea5'      # neural baselines
CGR = '#8b93a6'      # constant baselines / concordant
CDI = '#b23a48'      # endpoint disagreement


def fig_mae():
    # fig1a_model_scores.csv / fig1a_seed_ticks.csv (seeds 20261028-30, pooled 5-fold OOF, n = 168)
    rows = [('SOAP+Ridge', 0.229818, (0.181221, 0.291783), None, CACC),
            ('CompositionNet', 0.283004, (0.230037, 0.348486), 0.002534, CNN),
            ('ContinuousFilterNet', 0.286251, (0.233145, 0.357991), 0.010914, CNN),
            ('GatedCrystalNet', 0.290758, (0.240157, 0.356056), 0.014642, CNN)]
    seeds = {'CompositionNet': (0.281179, 0.285896, 0.281936),
             'ContinuousFilterNet': (0.292228, 0.273654, 0.292870),
             'GatedCrystalNet': (0.300116, 0.273885, 0.298275)}
    p = Plot(340, 250, xr=(0.15, 0.50), yr=(0, 4.6), m=(112, 14, 30, 42))
    for xv, lab in ((0.4683, 'train mean'), (0.4744, 'median')):
        p.add(f'<path d="M{p.X(xv):.1f} {p.t}V{p.t+p.ph}" stroke="{CGR}" stroke-width=".9" stroke-dasharray="3 2.5"/>')
    p.text(0.4683, 4.32, 'constant', 'fg-note fg-dim', 'end')
    p.text(0.4683, 4.08, 'baselines', 'fg-note fg-dim', 'end')
    for i, (lab, m, ci, sd, c) in enumerate(rows):
        y = 3.5 - i; Y = p.Y(y)
        p.add(f'<path d="M{p.X(ci[0]):.1f} {Y:.1f}H{p.X(ci[1]):.1f}M{p.X(ci[0]):.1f} {Y-3.5:.1f}v7M{p.X(ci[1]):.1f} {Y-3.5:.1f}v7" stroke="{c}" stroke-width="1.3" fill="none"/>')
        for v in seeds.get(lab, ()):
            p.add(f'<path d="M{p.X(v):.1f} {Y-6.5:.1f}v13" stroke="{c}" stroke-width="1.1" opacity=".75"/>')
        if sd is None:
            p.add(f'<path d="M{p.X(m):.1f} {Y-5:.1f}l5 5l-5 5l-5 -5z" fill="#fff" stroke="{c}" stroke-width="1.6"/>')
        else:
            p.add(f'<circle cx="{p.X(m):.1f}" cy="{Y:.1f}" r="3.6" fill="{c}" stroke="#fff" stroke-width="1"/>')
        p.add(f'<text x="{p.X(m):.1f}" y="{Y-9:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{c}">{m:.3f}</text>')
        p.add(f'<text x="{p.l-8}" y="{Y-1:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
        sub = 'deterministic' if sd is None else f'seed SD {sd:.4f}'
        p.add(f'<text x="{p.l-8}" y="{Y+10:.1f}" class="fg-note fg-dim" text-anchor="end">{sub}</text>')
    p.frame([0.2, 0.3, 0.4, 0.5], [], 'Out-of-fold MAE (eV)', '', xfmt=lambda v: f'{v:.1f}',
            minor_x=[0.15, 0.25, 0.35, 0.45])
    p.text(0.157, 4.3, '168 materials · 107 groups', 'fg-note fg-dim', 'start')
    p.letter('a')
    return p.out('Grouped out-of-fold MAE: SOAP+Ridge 0.230 eV against 0.283 to 0.291 eV for three neural baselines')


def fig_paired():
    rows = [('Composition − SOAP', 0.0532, (0.0313, 0.0766), True),
            ('Continuous − SOAP', 0.0564, (0.0357, 0.0790), True),
            ('Gated − SOAP', 0.0609, (0.0333, 0.0907), True),
            ('Continuous − Composition', 0.0032, (-0.0161, 0.0234), False),
            ('Gated − Continuous', 0.0045, (-0.0191, 0.0293), False),
            ('Gated − Composition', 0.0078, (-0.0193, 0.0344), False)]
    p = Plot(340, 250, xr=(-0.03, 0.10), yr=(0, 6.4), m=(146, 14, 16, 42))
    p.add(f'<path d="M{p.X(0):.1f} {p.t}V{p.t+p.ph}" stroke="#141414" stroke-width=".9"/>')
    yb = p.Y(2.9)
    p.add(f'<path d="M{p.l} {yb:.1f}H{p.l+p.pw}" class="fg-rule" stroke-dasharray="2 2"/>')
    for i, (lab, d, ci, sep) in enumerate(rows):
        y = 5.75 - i - (0.3 if i >= 3 else 0); Y = p.Y(y)
        c = CACC if sep else CNN
        p.add(f'<path d="M{p.X(ci[0]):.1f} {Y:.1f}H{p.X(ci[1]):.1f}M{p.X(ci[0]):.1f} {Y-3:.1f}v6M{p.X(ci[1]):.1f} {Y-3:.1f}v6" stroke="{c}" stroke-width="1.3" fill="none"/>')
        p.add(f'<circle cx="{p.X(d):.1f}" cy="{Y:.1f}" r="3.4" fill="{c}"/>')
        p.add(f'<text x="{p.l-8}" y="{Y+3.4:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
    p.text(0.098, 5.95, 'CI excludes 0', 'fg-note fg-strong', 'end', CACC)
    p.text(0.098, 2.55, 'CI contains 0', 'fg-note fg-strong', 'end', CNN)
    p.frame([-0.025, 0, 0.025, 0.05, 0.075, 0.1], [], 'Paired ΔMAE (eV)', '',
            xfmt=lambda v: '0' if v == 0 else f'{v:.3f}'.rstrip('0'))
    p.letter('b')
    return p.out('Paired MAE differences on identical group resamples: all three against SOAP+Ridge exclude zero, the three neural pairs do not')


def fig_libs():
    libs = ['K100', 'K101', 'K102', 'K103', 'K104', 'K105', 'K106', 'K107', 'K108']
    dis = {'K100': 34, 'K101': 15, 'K103': 20}
    n = 44
    p = Plot(340, 250, xr=(0, 9), yr=(0, 1.0), m=(48, 14, 30, 42))
    for i, L in enumerate(libs):
        k = dis.get(L, 0)
        x0, x1 = p.X(i + 0.18), p.X(i + 0.82)
        p.add(f'<rect x="{x0:.1f}" y="{p.Y(1):.1f}" width="{x1-x0:.1f}" height="{p.Y(0)-p.Y(1):.1f}" fill="{CGR}" opacity=".12"/>')
        if k:
            p.add(f'<rect x="{x0:.1f}" y="{p.Y(k/n):.1f}" width="{x1-x0:.1f}" height="{p.Y(0)-p.Y(k/n):.1f}" fill="{CDI}"/>')
            p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.Y(k/n)-4:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{CDI}">{k}</text>')
        else:
            p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.Y(0)-4:.1f}" class="fg-note fg-dim" text-anchor="middle">0</text>')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.t+p.ph+13}" class="fg-tl" text-anchor="middle" font-size="8.5">{L}</text>')
    p.text(8.85, 0.93, '69 / 396 positions discordant', 'fg-note fg-strong', 'end')
    p.text(8.85, 0.86, '17.4% (95% CI 13.8–21.5)', 'fg-note fg-dim', 'end')
    p.text(8.85, 0.76, 'median shift 105 meV', 'fg-note fg-strong', 'end')
    p.text(8.85, 0.69, 'IQR 90–118 · max 171 meV', 'fg-note fg-dim', 'end')
    p.frame([], [0, 0.25, 0.5, 0.75, 1.0], 'Empa2026 library (44 positions each)', 'Fraction discordant',
            yfmt=lambda v: f'{v:.2f}')
    p.letter('b')
    return p.out('Strongest-slope and lowest-energy endpoint rules disagree at 69 of 396 positions, all in libraries K100, K101 and K103')


def fig_gate():
    rows = [('Rule v1', 250, 21, 125, '68.4%'), ('v1 + persistence', 243, 1, 152, '61.6%')]
    N = 396
    p = Plot(340, 250, xr=(0, N), yr=(0, 4), m=(92, 14, 16, 42))
    cols = [('#4f7f5a', 'rules agree'), (CDI, 'rules disagree'), (CGR, 'abstained')]
    for i, (lab, a, d, r, cov) in enumerate(rows):
        Y = p.Y(2.85 - i * 1.3); hgt = 22
        x = 0
        for v, (c, _) in zip((a, d, r), cols):
            op = '.35' if c == CGR else '1'
            p.add(f'<rect x="{p.X(x):.1f}" y="{Y-hgt/2:.1f}" width="{p.X(x+v)-p.X(x):.1f}" height="{hgt}" fill="{c}" opacity="{op}"/>')
            x += v
        p.add(f'<text x="{p.X(a/2):.1f}" y="{Y+3.4:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:#fff">{a}</text>')
        p.add(f'<text x="{p.X(a+d/2):.1f}" y="{Y-hgt/2-4:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{CDI}">{d}</text>')
        p.add(f'<text x="{p.X(a+d+r/2):.1f}" y="{Y+3.4:.1f}" class="fg-note" text-anchor="middle">{r}</text>')
        p.add(f'<text x="{p.l-8}" y="{Y-1:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
        p.add(f'<text x="{p.l-8}" y="{Y+10:.1f}" class="fg-note fg-dim" text-anchor="end">coverage {cov}</text>')
    for j, (c, t) in enumerate(cols):
        x0 = p.l + 2 + j * 82
        p.add(f'<circle cx="{x0+4}" cy="{p.Y(3.78):.1f}" r="3.2" fill="{c}"/><text x="{x0+11}" y="{p.Y(3.78)+3.4:.1f}" class="fg-lg">{t}</text>')
    p.text(N - 6, 0.82, 'simulated background', 'fg-note fg-dim', 'end')
    p.text(N - 6, 0.55, 'acceptance 29.7% → 1.0%', 'fg-note fg-strong', 'end')
    p.frame([0, 100, 200, 300, 396], [], 'Primary Empa2026 positions', '')
    p.letter('d')
    return p.out('The persistence gate removes 20 of 21 accepted disagreements at a cost of 7 unambiguous positions')


if __name__ == '__main__':
    figs = {'ml2d_mae': fig_mae(), 'ml2d_paired': fig_paired(), 'ml2d_libs': fig_libs(), 'ml2d_gate': fig_gate()}
    for k, v in figs.items():
        open(os.path.join(OUT, k + '.svg'), 'w').write(v)
    print('wrote', ', '.join(figs))
