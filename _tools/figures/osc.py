"""OSC pillar figures: emissive-guest pathway, model TPEs, steric barrier, target design."""
import math
import numpy as np
from figgen import svg, Plot, CACC, OUT
import os

CT, A1, A2 = '#e08a6a', '#7fa6e8', '#6fcf97'
ARR = ('<defs><marker id="oa-{id}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto">'
       '<path d="M0 0L8 4L0 8z" fill="{c}"/></marker></defs>')

def marker(mid, c): return ARR.format(id=mid, c=c)

def sub(t, s): return f'{t}<tspan dy="2.5" font-size="7.5">{s}</tspan><tspan dy="-2.5"></tspan>'

# ---------------------------------------------------------------- a. pathway
def fig_path():
    w, h = 340, 250
    CTc, A1c, A2c = '#d1495b', '#2f6fd6', '#1f9d63'
    o = ['<defs>' + ''.join(f'<marker id="pa-{k}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 0L8 4L0 8z" fill="{c}"/></marker>' for k, c in (('ct', CTc), ('a1', A1c), ('a2', A2c), ('k', '#222')))
         + ''.join(f'<linearGradient id="pf-{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c}" stop-opacity="0"/><stop offset="1" stop-color="{c}" stop-opacity=".16"/></linearGradient>' for k, c in (('ct', CTc), ('a1', A1c), ('a2', A2c))) + '</defs>']
    o.append('<text x="4" y="13" class="fg-lt">a</text><text x="18" y="13" class="fg-st">Emissive-guest pathway</text>')
    k = 0.0105
    def par(xc, ym, x0, x1, col, fid, sw=1.8):
        pts = [(x, ym - k * (x - xc) ** 2) for x in np.linspace(x0, x1, 90)]
        pts = [(x, y) for x, y in pts if y >= 46]
        d = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
        if fid: o.append(f'<path d="{d}Z" fill="url(#pf-{fid})"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>')
    def gnd(x): return 228 - k * (x - 178) ** 2
    o.append('<path d="M30 238V34" stroke="#222" stroke-width="1" marker-end="url(#pa-k)"/><text transform="translate(22 135) rotate(-90)" class="fg-at" text-anchor="middle">Energy</text>')
    o.append('<path d="M30 238H330" stroke="#222" stroke-width="1" marker-end="url(#pa-k)"/>')
    par(178, 228, 60, 296, '#1a1a1a', None, 2.0)
    par(116, 152, 40, 192, CTc, 'ct')
    par(178, 138, 104, 252, A1c, 'a1')
    par(248, 144, 172, 324, A2c, 'a2')
    for x, y, col in ((116, 152, CTc), (178, 138, A1c), (248, 144, A2c)):
        o.append(f'<circle cx="{x}" cy="{y}" r="2.4" fill="{col}"/>')
    o.append(f'<text x="40" y="44" class="fg-note fg-strong" style="fill:{CTc}">CT (D:A₁)</text><text x="40" y="55" class="fg-note" style="fill:{CTc}">D⁺A₁⁻A₂</text>')
    o.append(f'<text x="178" y="30" class="fg-note fg-strong" text-anchor="middle" style="fill:{A1c}">LE (A₁)</text><text x="178" y="41" class="fg-note" text-anchor="middle" style="fill:{A1c}">DA₁*A₂</text>')
    o.append(f'<text x="326" y="44" class="fg-note fg-strong" text-anchor="end" style="fill:{A2c}">LE (A₂)</text><text x="326" y="55" class="fg-note" text-anchor="end" style="fill:{A2c}">DA₁A₂*</text>')
    o.append(f'<path d="M122 146Q144 116 170 132" fill="none" stroke="{A1c}" stroke-width="1.3" stroke-dasharray="3 2" marker-end="url(#pa-a1)"/>')
    o.append(f'<text x="128" y="112" class="fg-note" style="fill:{A1c}">5×10⁹ s⁻¹</text>')
    o.append(f'<path d="M186 132Q214 108 240 136" fill="none" stroke="{A2c}" stroke-width="1.3" marker-end="url(#pa-a2)"/>')
    o.append(f'<text x="196" y="104" class="fg-note" style="fill:{A2c}">8×10¹² s⁻¹</text>')
    o.append(f'<path d="M116 155V{gnd(116)-3:.1f}" stroke="{CTc}" stroke-width="1.4" stroke-dasharray="2.5 2" marker-end="url(#pa-ct)"/><text x="98" y="176" class="fg-note" text-anchor="end" style="fill:{CTc}">k<tspan dy="2" font-size="7">nr</tspan><tspan dy="-2"> 4×10⁸ s⁻¹</tspan></text>')
    o.append(f'<path d="M178 141V{gnd(178)-3:.1f}" stroke="{A1c}" stroke-width="1.4" marker-end="url(#pa-a1)"/><text x="183" y="196" class="fg-note" style="fill:{A1c}">k<tspan dy="2" font-size="7">r</tspan><tspan dy="-2"> 3×10⁷ s⁻¹</tspan></text>')
    o.append(f'<path d="M248 147V{gnd(248)-3:.1f}" stroke="{A2c}" stroke-width="2.2" marker-end="url(#pa-a2)"/><text x="265" y="178" class="fg-note fg-strong" style="fill:{A2c}">k<tspan dy="2" font-size="7">r</tspan><tspan dy="-2"> 5×10⁷ s⁻¹</tspan></text>')
    o.append('<path d="M116 152H44M178 138H44" stroke="#999" stroke-width=".6" stroke-dasharray="2 2"/>')
    o.append('<path d="M38 152H48M38 138H48M43 152V138" stroke="#444" stroke-width=".9"/><text x="52" y="148" class="fg-note" font-size="8">ΔG</text>')
    o.append('<text x="178" y="249" class="fg-at" text-anchor="middle">Nuclear coordinate</text><text x="214" y="232" class="fg-note fg-dim">ground state</text>')
    return svg(w, h, ''.join(o), 'Marcus-type picture of the emissive-guest pathway: CT thermally repopulates host LE, which transfers energy to the guest')

# ---------------------------------------------------------------- TPE drawing
def ring(cx, cy, R, rot0, cls='fg-bond'):
    pts = [(cx + R * math.cos(rot0 + k * math.pi / 3), cy + R * math.sin(rot0 + k * math.pi / 3)) for k in range(6)]
    o = ['<path d="M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + f'Z" class="{cls}"/>']
    f = .68
    for a, b in ((1, 2), (3, 4), (5, 0)):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        o.append(f'<path d="M{cx+(x1-cx)*f:.1f} {cy+(y1-cy)*f:.1f}L{cx+(x2-cx)*f:.1f} {cy+(y2-cy)*f:.1f}" class="{cls}"/>')
    return ''.join(o), pts

def phenyl(ax, ay, ang, L, R, me=None, away=None, cls='fg-bond'):
    """Phenyl bonded to atom (ax,ay) along ang. me in {None,'o','m'}; methyl goes on the vertex farther from `away`."""
    ux, uy = math.cos(ang), math.sin(ang)
    ix, iy = ax + ux * L, ay + uy * L
    cx, cy = ix + ux * R, iy + uy * R
    o = [f'<path d="M{ax:.1f} {ay:.1f}L{ix:.1f} {iy:.1f}" class="{cls}"/>']
    r, pts = ring(cx, cy, R, ang + math.pi, cls)
    o.append(r)
    tip = None
    if me:
        cand = (1, 5) if me == 'o' else (2, 4)
        ov = away if away is not None else (ux, uy)
        k = max(cand, key=lambda k: (pts[k][0] - cx) * ov[0] + (pts[k][1] - cy) * ov[1])
        vx, vy = pts[k]; dx, dy = vx - cx, vy - cy; n = math.hypot(dx, dy)
        f = .55 if me == 'o' else .8
        tip = (vx + dx / n * L * f, vy + dy / n * L * f)
        o.append(f'<path d="M{vx:.1f} {vy:.1f}L{tip[0]:.1f} {tip[1]:.1f}" class="fg-me"/>')
    return ''.join(o), pts, tip

def tpe(x, y, s, me):
    L, R = 17 * s, 11 * s
    c1, c2 = (x - 8 * s, y), (x + 8 * s, y)
    o = [f'<path d="M{c1[0]:.1f} {y-2.2:.1f}H{c2[0]:.1f}M{c1[0]:.1f} {y+2.2:.1f}H{c2[0]:.1f}" class="fg-bond"/>']
    for c, angs in ((c1, (-122, 122)), (c2, (-58, 58))):
        for a in angs:
            o.append(phenyl(c[0], c[1], math.radians(a), L, R, me, ((0, 1 if a < 0 else -1) if me == 'o' else ((1 if c is c2 else -1), -1 if a < 0 else 1)))[0])
    return ''.join(o)

def fig_models():
    w, h = 340, 250
    o = ['<text x="4" y="13" class="fg-lt">b</text><text x="18" y="13" class="fg-st">Model TPEs differ only in methyl position</text>']
    o.append('<defs><radialGradient id="osc-glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#13a1b5" stop-opacity=".28"/><stop offset="1" stop-color="#13a1b5" stop-opacity="0"/></radialGradient>'
             '<marker id="fg-arr3m" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" class="fg-arrfill"/></marker></defs>')
    o.append('<circle cx="254" cy="106" r="80" fill="url(#osc-glow)"/>')
    o.append(tpe(82, 106, 1.3, 'm'))
    o.append(tpe(256, 106, 1.3, 'o'))
    o.append('<path d="M158 106h22" class="fg-flow" marker-end="url(#fg-arr3m)"/><text x="168" y="98" class="fg-note fg-dim" text-anchor="middle">m → o</text>')
    for x, name, pos, phi, col in ((84, 'TPE-4mM', 'meta-Me ×4', '~0.1%', '#555'), (254, 'TPE-4oM', 'ortho-Me ×4', '64.3%', '#13a1b5')):
        o.append(f'<text x="{x}" y="198" class="fg-lg fg-strong" text-anchor="middle">{name}</text>')
        o.append(f'<text x="{x}" y="211" class="fg-note fg-dim" text-anchor="middle">{pos}</text>')
        o.append(f'<text x="{x}" y="234" class="fg-note" text-anchor="middle">Φ<tspan dy="2.5" font-size="7.5">PL</tspan><tspan dy="-2.5"> (solution) = </tspan><tspan class="fg-strong" style="fill:{col}">{phi}</tspan></text>')
    return svg(w, h, ''.join(o), 'TPE-4mM versus TPE-4oM: moving four methyls from meta to ortho raises solution PLQY from 0.1% to 64.3%')

# ---------------------------------------------------------------- c. barrier schematic
def fig_barrier():
    p = Plot(xr=(0, 10), yr=(-24, 11), m=(46, 14, 26, 40))
    def curve(b, px=2.0, end=-20):
        pts = []
        for i in range(161):
            x = i / 160 * 10
            if x <= px: y = b * math.sin(math.pi / 2 * x / px)
            else:
                t = (x - px) / (10 - px); y = b - (b - end) * (1 - math.cos(math.pi * t)) / 2
            pts.append((x, y))
        return pts
    p.add(f'<path d="M{p.X(0):.1f} {p.Y(0):.1f}H{p.X(10):.1f}" class="fg-rule" stroke-dasharray="2 3"/>')
    p.line(curve(1.8), '#c46a5a', 2)
    p.line(curve(6.2), '#13a1b5', 2)
    for b, col, xx in ((6.2, '#13a1b5', 2.0), (1.8, '#c46a5a', 2.0)):
        X = p.X(xx) + (10 if b > 2 else 22)
        p.add(f'<path d="M{X:.1f} {p.Y(0):.1f}V{p.Y(b):.1f}" stroke="{col}" stroke-width="1"/><path d="M{X-3:.1f} {p.Y(b):.1f}h6M{X-3:.1f} {p.Y(0):.1f}h6" stroke="{col}" stroke-width="1"/>')
    p.text(4.6, 7.4, '6.2 kcal mol⁻¹  TPE-4oM', 'fg-note fg-strong', color='#13a1b5')
    p.text(4.6, 4.0, '1.8 kcal mol⁻¹  TPE-4mM', 'fg-note fg-strong', color='#c46a5a')
    p.add(f'<circle cx="{p.X(0):.1f}" cy="{p.Y(0):.1f}" r="3" class="fg-arrfill"/>')
    p.text(0.25, -3.2, 'FC (S₁)', 'fg-note')
    p.text(9.7, -17.4, 'CI → S₀', 'fg-note fg-dim', 'end')
    p.text(0.3, -15.5, 'photocyclisation path:', 'fg-note fg-dim')
    p.text(0.3, -18.3, 'fast non-radiative decay', 'fg-note fg-dim')
    p.frame([], [-20, -10, 0, 10], 'S₁ reaction coordinate (schematic)', 'ΔE vs FC (kcal mol⁻¹)')
    p.add('<text x="4" y="13" class="fg-lt">c</text>')
    return p.out('S1 barrier toward the photocyclisation conical intersection: 1.8 kcal/mol (meta) versus 6.2 kcal/mol (ortho)')

# ---------------------------------------------------------------- d. target design
def fig_target():
    w, h = 340, 250
    o = ['<text x="4" y="13" class="fg-lt">d</text><text x="18" y="13" class="fg-st">Target: ortho-Me TPE wing on a Y-series acceptor</text>']
    L, R = 19, 14
    o.append('<rect x="10" y="104" width="58" height="42" rx="7" class="fg-box"/><text x="39" y="122" class="fg-lg" text-anchor="middle">Y-series</text><text x="39" y="135" class="fg-note fg-dim" text-anchor="middle">acceptor</text>')
    seg, pts, _ = phenyl(68, 125, 0, 10, R, cls='fg-bond fg-blue')
    o.append(seg)
    px, py = pts[3]
    c1 = (px + L, py)
    o.append(f'<path d="M{px:.1f} {py:.1f}L{c1[0]:.1f} {c1[1]:.1f}" class="fg-bond"/>')
    ang = math.radians(-60)
    c2 = (c1[0] + 20, c1[1])
    o.append(f'<path d="M{c1[0]:.1f} {c1[1]-2.2:.1f}H{c2[0]:.1f}M{c1[0]:.1f} {c1[1]+2.2:.1f}H{c2[0]:.1f}" class="fg-bond"/>')
    o.append(phenyl(c1[0], c1[1], math.radians(-118), L, R)[0])
    mid = ((c1[0] + c2[0]) / 2, c1[1])
    seg_u, _, tip_u = phenyl(c2[0], c2[1], math.radians(-58), L, R, 'o', (0, 1))
    seg_d, _, tip_d = phenyl(c2[0], c2[1], math.radians(58), L, R, 'o', (0, -1))
    o += [seg_u, seg_d]
    for t in (tip_u, tip_d):
        o.append(f'<circle cx="{t[0]:.1f}" cy="{t[1]:.1f}" r="2.4" fill="var(--cu)"/>')
    o.append(f'<path d="M{tip_u[0]+3:.1f} {tip_u[1]-2:.1f}L250 56" class="fg-lead"/><path d="M{tip_d[0]+3:.1f} {tip_d[1]:.1f}L250 64" class="fg-lead"/>')
    o.append(f'<text x="253" y="52" class="fg-note fg-strong" style="fill:var(--cu)">ortho-Me ×2</text><text x="253" y="64" class="fg-note fg-dim">same alkene C;</text><text x="253" y="75" class="fg-note fg-dim">raise barriers to</text><text x="253" y="86" class="fg-note fg-dim">photocyclisation</text>')
    o.append(f'<path d="M84 140L84 186" class="fg-lead"/><text x="18" y="198" class="fg-note fg-strong" style="fill:#7fa6e8">linker phenyl unchanged</text><text x="18" y="210" class="fg-note fg-dim">avoids twisting the link;</text><text x="18" y="221" class="fg-note fg-dim">keeps conjugation and coupling</text>')
    o.append('<text x="253" y="198" class="fg-note fg-strong">Me, not OMe</text><text x="253" y="210" class="fg-note fg-dim">minimal extra</text><text x="253" y="221" class="fg-note fg-dim">electronic effect</text>')
    return svg(w, h, ''.join(o), 'Target design: one ortho-methyl on each phenyl of the distal alkene carbon; linker phenyl left unsubstituted')

if __name__ == '__main__':
    for name, fn in (('osc_path', fig_path), ('osc_models', fig_models), ('osc_barrier', fig_barrier), ('osc_target', fig_target)):
        open(os.path.join(OUT, name + '.svg'), 'w').write(fn())
    print('ok')
