"""2D metal-halide optics panels (numbers from the manuscript, Table 1 and Sections 3.1-3.3)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from figgen import Plot, CACC, OUT

GREY = '#8b93a6'
NN = ['#4f7cac', '#6a9a6b', '#9a6fb0']   # CompositionNet, ContinuousFilterNet, GatedCrystalNet


def fig_mae():
    rows = [('SOAP + Ridge', 0.2298, 0.1812, 0.2918, CACC, 'd'),
            ('CompositionNet', 0.2830, 0.2300, 0.3485, NN[0], 'o'),
            ('ContinuousFilterNet', 0.2863, 0.2331, 0.3580, NN[1], 'o'),
            ('GatedCrystalNet', 0.2908, 0.2402, 0.3561, NN[2], 'o'),
            ('Training-fold mean', 0.4683, 0.4164, 0.5218, GREY, 'h'),
            ('Training-fold median', 0.4744, 0.4197, 0.5317, GREY, 'h')]
    p = Plot(340, 250, xr=(0.15, 0.55), yr=(0, 6.6), m=(116, 14, 30, 42))
    for i, (lab, v, lo, hi, c, k) in enumerate(rows):
        y = 6.0 - i - (0.35 if i >= 4 else 0)
        Y = p.Y(y)
        p.add(f'<path d="M{p.X(lo):.1f} {Y:.1f}H{p.X(hi):.1f}M{p.X(lo):.1f} {Y-3:.1f}v6M{p.X(hi):.1f} {Y-3:.1f}v6" stroke="{c}" stroke-width="1.3" fill="none"/>')
        x = p.X(v)
        if k == 'd':
            p.add(f'<path d="M{x:.1f} {Y-5:.1f}l5 5l-5 5l-5-5z" fill="{c}" stroke="#fff" stroke-width=".8"/>')
        elif k == 'o':
            p.add(f'<circle cx="{x:.1f}" cy="{Y:.1f}" r="3.8" fill="{c}" stroke="#fff" stroke-width=".8"/>')
        else:
            p.add(f'<rect x="{x-3.3:.1f}" y="{Y-3.3:.1f}" width="6.6" height="6.6" class="fg-hollow"/>')
        p.add(f'<text x="{p.l-8}" y="{Y+3.4:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
        tx = p.X(hi) + 6 if hi < 0.48 else p.X(lo) - 6
        p.add(f'<text x="{tx:.1f}" y="{Y+3.2:.1f}" class="fg-note{" fg-strong" if k == "d" else ""}" text-anchor="{"start" if hi < 0.48 else "end"}"'
              f'{f" style=\"fill:{c}\"" if k == "d" else ""}>{v:.3f}</text>')
    ys = p.Y(6.0 - 3.68)
    p.add(f'<path d="M{p.l} {ys:.1f}H{p.l+p.pw}" class="fg-rule" stroke-dasharray="2 2.5"/>')
    p.text(p.l+p.pw, 22, '168 materials · 107 groups · grouped 5-fold CV', 'fg-note fg-dim', 'end', data=False)
    p.frame([0.2, 0.3, 0.4, 0.5], [], 'Out-of-fold MAE (eV)', '', xfmt=lambda v: f'{v:.1f}', minor_x=[0.15, 0.25, 0.35, 0.45, 0.55])
    p.letter('a')
    return p.out('Out-of-fold MAE with 95% group-bootstrap intervals: SOAP plus ridge 0.230 eV, neural baselines 0.283 to 0.291 eV, constant baselines about 0.47 eV')


def fig_diff():
    rows = [('CompNet − SOAP', 0.0532, 0.0313, 0.0766, NN[0]),
            ('CFNet − SOAP', 0.0564, 0.0357, 0.0790, NN[1]),
            ('GCNet − SOAP', 0.0609, 0.0333, 0.0907, NN[2]),
            ('GCNet − CompNet', 0.0078, -0.0193, 0.0344, GREY),
            ('CFNet − CompNet', 0.0032, -0.0161, 0.0234, GREY),
            ('GCNet − CFNet', 0.0045, -0.0191, 0.0293, GREY)]
    p = Plot(340, 250, xr=(-0.03, 0.10), yr=(0, 6.6), m=(112, 14, 16, 42))
    X0 = p.X(0)
    p.add(f'<path d="M{X0:.1f} {p.t}V{p.t+p.ph}" stroke="#141414" stroke-width=".8" stroke-dasharray="3 2.5" opacity=".55"/>')
    for i, (lab, v, lo, hi, c) in enumerate(rows):
        y = 6.0 - i - (0.35 if i >= 3 else 0)
        Y = p.Y(y)
        p.add(f'<path d="M{p.X(lo):.1f} {Y:.1f}H{p.X(hi):.1f}M{p.X(lo):.1f} {Y-3:.1f}v6M{p.X(hi):.1f} {Y-3:.1f}v6" stroke="{c}" stroke-width="1.3" fill="none"/>')
        p.add(f'<circle cx="{p.X(v):.1f}" cy="{Y:.1f}" r="3.6" fill="{c}" stroke="#fff" stroke-width=".8"/>')
        p.add(f'<text x="{p.l-8}" y="{Y+3.4:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
    ys = p.Y(6.0 - 2.68)
    p.add(f'<path d="M{p.l} {ys:.1f}H{p.l+p.pw}" class="fg-rule" stroke-dasharray="2 2.5"/>')
    p.text(0.098, 6.25, 'intervals exclude 0', 'fg-note fg-strong', 'end', color=CACC)
    p.text(0.098, 2.62, 'intervals include 0', 'fg-note fg-dim', 'end')
    p.frame([-0.025, 0, 0.025, 0.05, 0.075, 0.1], [], 'Paired ΔMAE (eV)', '',
            xfmt=lambda v: '0' if v == 0 else f'{v:.3f}'.rstrip('0').replace('-', '−'))
    p.letter('b')
    return p.out('Paired MAE differences on identical bootstrap resamples: all three neural models are worse than SOAP plus ridge, and cannot be ranked among themselves')


def fig_lib():
    libs = [('K100', 34), ('K101', 15), ('K102', 0), ('K103', 20), ('K104', 0), ('K105', 0), ('K106', 0), ('K107', 0), ('K108', 0)]
    p = Plot(340, 250, xr=(0, 9), yr=(0, 44), m=(48, 14, 30, 42))
    for i, (lab, d) in enumerate(libs):
        x0, x1 = p.X(i + 0.18), p.X(i + 0.82)
        p.add(f'<rect x="{x0:.1f}" y="{p.Y(44):.1f}" width="{x1-x0:.1f}" height="{p.Y(d)-p.Y(44):.1f}" fill="{GREY}" opacity=".32"/>')
        if d:
            p.add(f'<rect x="{x0:.1f}" y="{p.Y(d):.1f}" width="{x1-x0:.1f}" height="{p.Y(0)-p.Y(d):.1f}" fill="{CACC}"/>')
            p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.Y(d)-4:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:#fff">{d}</text>' if d > 8 else '')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.t+p.ph+13}" class="fg-note" text-anchor="middle">{lab[1:]}</text>')
    p.add(f'<rect x="{p.l+4}" y="-14" width="0" height="0"/>')
    lx = p.l + 4
    p.add(f'<rect x="{lx}" y="5" width="9" height="9" fill="{CACC}"/><text x="{lx+13}" y="13" class="fg-lg">rules disagree</text>')
    p.add(f'<rect x="{lx+100}" y="5" width="9" height="9" fill="{GREY}" opacity=".32"/><text x="{lx+113}" y="13" class="fg-lg">same root</text>')
    p.text(8.85, 41, '69 / 396 positions (17.4%)', 'fg-note fg-strong', 'end', color=CACC)
    p.text(8.85, 37.2, 'median shift 105 meV · max 171 meV', 'fg-note fg-dim', 'end')
    p.frame([], [0, 11, 22, 33, 44], 'Empa2026 library (K100–K108)', 'Positions per library')
    p.letter('c')
    return p.out('Endpoint-rule disagreement by library: all 69 discordant positions lie in libraries K100, K101 and K103')


def fig_gate():
    bars = [('Strongest\nslope', 327, 69, '100%'), ('v1\n9 settings', 250, 21, '68.4%'),
            ('v1 + SNR', 250, 21, '68.4%'), ('v1 + SNR\n+ persistence', 243, 1, '61.6%')]
    p = Plot(340, 250, xr=(0, 4), yr=(0, 470), m=(48, 14, 16, 50))
    for i, (lab, a, d, cov) in enumerate(bars):
        x0, x1 = p.X(i + 0.2), p.X(i + 0.8)
        p.add(f'<rect x="{x0:.1f}" y="{p.Y(a):.1f}" width="{x1-x0:.1f}" height="{p.Y(0)-p.Y(a):.1f}" fill="{GREY}" opacity=".45"/>')
        p.add(f'<rect x="{x0:.1f}" y="{p.Y(a+d):.1f}" width="{x1-x0:.1f}" height="{max(p.Y(a)-p.Y(a+d),1.4):.1f}" fill="{CACC}"/>')
        cx = (x0 + x1) / 2
        p.add(f'<text x="{cx:.1f}" y="{p.Y(a+d)-15:.1f}" class="fg-note" text-anchor="middle">{a+d} ({cov})</text>')
        p.add(f'<text x="{cx:.1f}" y="{p.Y(a+d)-4:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{CACC}">{d} disagree</text>')
        for k, ln in enumerate(lab.split('\n')):
            p.add(f'<text x="{cx:.1f}" y="{p.t+p.ph+13+k*10}" class="fg-note" text-anchor="middle">{ln}</text>')
    p.frame([], [0, 100, 200, 300, 400], '', 'Accepted positions (of 396)')
    p.letter('d')
    return p.out('Accepted positions and residual disagreements under four selection rules: gates cut accepted disagreements from 69 to 1 and coverage to 61.6%')


if __name__ == '__main__':
    for k, f in (('ml_pvk_mae', fig_mae), ('ml_pvk_diff', fig_diff), ('ml_pvk_lib', fig_lib), ('ml_pvk_gate', fig_gate)):
        open(os.path.join(OUT, k + '.svg'), 'w').write(f())
    print('ok')
