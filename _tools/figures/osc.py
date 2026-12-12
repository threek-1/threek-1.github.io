"""OSC pillar figures: emissive-guest pathway, model TPEs, steric barrier, target design."""
import math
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
    o = [marker('ct', CT), marker('a1', A1), marker('a2', A2)]
    o.append('<text x="4" y="13" class="fg-lt">a</text><text x="18" y="13" class="fg-st">An emissive guest adds a radiative channel</text>')
    o.append('<text x="170" y="38" class="fg-note" text-anchor="middle">ΔV<tspan dy="2.5" font-size="7.5">nr</tspan><tspan dy="-2.5"> = −(k</tspan><tspan dy="2.5" font-size="7.5">B</tspan><tspan dy="-2.5">T/q) ln EQE</tspan><tspan dy="2.5" font-size="7.5">EL</tspan></text>')
    gy = 224
    o.append(f'<path d="M24 {gy}H326" class="fg-rule" style="stroke-width:1.4"/><text x="326" y="{gy+13}" class="fg-note fg-dim" text-anchor="end">ground state</text>')
    for (x0, x1, y), col, lab, sl in (((34, 112, 152), CT, 'CT', 'D⁺A₁⁻ interface'), ((146, 214, 112), A1, 'LE(A₁)', 'host acceptor'), ((252, 322, 122), A2, 'LE(A₂)', 'emissive guest')):
        o.append(f'<path d="M{x0} {y}H{x1}" stroke="{col}" stroke-width="2.6" stroke-linecap="round"/>')
        cxl = (x0 + x1) / 2 + (8 if lab.startswith('LE(A₂') else 0)
        o.append(f'<text x="{cxl}" y="{y-19}" class="fg-lg fg-strong" text-anchor="middle" style="fill:{col}">{lab}</text>')
        o.append(f'<text x="{cxl}" y="{y-8}" class="fg-note fg-dim" text-anchor="middle">{sl}</text>')
    o.append(f'<path d="M115 148C125 130 133 119 144 115" fill="none" stroke="{A1}" stroke-width="1.5" marker-end="url(#oa-a1)"/>')
    o.append('<text x="150" y="132" class="fg-note">thermal activation</text>')
    o.append(f'<path d="M215 108C227 92 238 96 250 116" fill="none" stroke="{A2}" stroke-width="1.5" marker-end="url(#oa-a2)"/>')
    o.append('<text x="232" y="76" class="fg-note" text-anchor="middle">energy transfer</text>')
    o.append('<path d="M92 157C122 206 232 206 262 128" fill="none" stroke="#868075" stroke-width="1" stroke-dasharray="3 3"/>')
    o.append('<path d="M171 188l8 8M179 188l-8 8" stroke="#c46a5a" stroke-width="1.6"/>')
    o.append('<text x="175" y="212" class="fg-note fg-dim" text-anchor="middle">direct CT → guest: weak coupling</text>')
    o.append(f'<path d="M304 125V{gy-3}" stroke="{A2}" stroke-width="2" marker-end="url(#oa-a2)"/>')
    o.append(f'<text x="310" y="178" class="fg-note fg-strong" style="fill:{A2}">hν</text>')
    path = 'M52 156'
    for i in range(10): path += f' q{5 if i%2==0 else -5} 3 0 6'
    o.append(f'<path d="{path}" fill="none" stroke="{CT}" stroke-width="1.3"/><path d="M52 {156+66}l-3 -6h6z" fill="{CT}"/>')
    o.append(f'<text x="45" y="192" class="fg-note" text-anchor="end" style="fill:{CT}">non-rad.</text>')
    return svg(w, h, ''.join(o), 'Kinetic pathway: the CT state thermally repopulates the host LE, which transfers energy to the emissive guest')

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
    o.append('<defs><radialGradient id="osc-glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#6fe0e6" stop-opacity=".28"/><stop offset="1" stop-color="#6fe0e6" stop-opacity="0"/></radialGradient>'
             '<marker id="fg-arr3m" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" class="fg-arrfill"/></marker></defs>')
    o.append('<circle cx="254" cy="106" r="80" fill="url(#osc-glow)"/>')
    o.append(tpe(82, 106, 1.3, 'm'))
    o.append(tpe(256, 106, 1.3, 'o'))
    o.append('<path d="M158 106h22" class="fg-flow" marker-end="url(#fg-arr3m)"/><text x="168" y="98" class="fg-note fg-dim" text-anchor="middle">m → o</text>')
    for x, name, pos, phi, col in ((84, 'TPE-4mM', 'meta-Me ×4', '~0.1%', '#bdb6aa'), (254, 'TPE-4oM', 'ortho-Me ×4', '64.3%', '#6fe0e6')):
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
    p.line(curve(6.2), '#6fe0e6', 2)
    for b, col, xx in ((6.2, '#6fe0e6', 2.0), (1.8, '#c46a5a', 2.0)):
        X = p.X(xx) + (10 if b > 2 else 22)
        p.add(f'<path d="M{X:.1f} {p.Y(0):.1f}V{p.Y(b):.1f}" stroke="{col}" stroke-width="1"/><path d="M{X-3:.1f} {p.Y(b):.1f}h6M{X-3:.1f} {p.Y(0):.1f}h6" stroke="{col}" stroke-width="1"/>')
    p.text(4.6, 7.4, '6.2 kcal mol⁻¹  TPE-4oM', 'fg-note fg-strong', color='#6fe0e6')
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
