"""Generate inline SVG research figures for the homepage (Graphite dark theme)."""
import json, math, os, sys, csv
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from xtal import SER, build, render, axes_glyph, rot, COL, defs as xdefs

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'figures'); os.makedirs(OUT, exist_ok=True)
_DIGP = '/tmp/claude-0/s/946667750021/scratchpad/digitized.json'   # digitised curves (not in repo)
DIG = json.load(open(_DIGP)) if os.path.exists(_DIGP) else {}
CBR, CI = '#d1495b', '#5e3c99'     # series colours: Br warm, I violet (match element hues, lifted for dark ground)
CACC = '#c8692c'

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;')

def svg(w, h, body, label):
    return (f'<svg class="fg" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}" '
            f'xmlns="http://www.w3.org/2000/svg">{body}</svg>')

def smooth(pts, k=5):
    a = np.array(pts, float)
    if len(a) < k: return a
    y = np.convolve(a[:, 1], np.ones(k) / k, mode='same')
    y[:k // 2] = a[:k // 2, 1]; y[-(k // 2):] = a[-(k // 2):, 1]
    return np.c_[a[:, 0], y]

class Plot:
    def __init__(s, w=340, h=250, xr=(0, 1), yr=(0, 1), m=(48, 14, 16, 42), logy=False):
        s.w, s.h, s.xr, s.yr, s.logy = w, h, xr, yr, logy
        s.l, s.r, s.t, s.b = m
        s.pw, s.ph = w - s.l - s.r, h - s.t - s.b
        s.parts = []
        s.uid = f'c{abs(hash((w, h, xr, yr, m))) % 99999}'
    def X(s, x): return s.l + (x - s.xr[0]) / (s.xr[1] - s.xr[0]) * s.pw
    def Y(s, y):
        if s.logy:
            y = max(y, s.yr[0]); return s.t + s.ph - (math.log10(y) - math.log10(s.yr[0])) / (math.log10(s.yr[1]) - math.log10(s.yr[0])) * s.ph
        return s.t + s.ph - (y - s.yr[0]) / (s.yr[1] - s.yr[0]) * s.ph
    def add(s, x): s.parts.append(x)
    def frame(s, xt, yt, xl, yl, xfmt=str, yfmt=str, minor_x=None, minor_y=None):
        L, T, R, B = s.l, s.t, s.l + s.pw, s.t + s.ph
        o = [f'<rect x="{L}" y="{T}" width="{s.pw}" height="{s.ph}" class="fg-frame"/>']
        for v in xt:
            x = s.X(v); o.append(f'<path d="M{x:.1f} {B}v-4M{x:.1f} {T}v4" class="fg-tick"/><text x="{x:.1f}" y="{B+14}" class="fg-tl" text-anchor="middle">{xfmt(v)}</text>')
        for v in (minor_x or []):
            x = s.X(v); o.append(f'<path d="M{x:.1f} {B}v-2.2M{x:.1f} {T}v2.2" class="fg-tick"/>')
        for v in yt:
            y = s.Y(v); o.append(f'<path d="M{L} {y:.1f}h4M{R} {y:.1f}h-4" class="fg-tick"/><text x="{L-6}" y="{y+3.4:.1f}" class="fg-tl" text-anchor="end">{yfmt(v)}</text>')
        for v in (minor_y or []):
            y = s.Y(v); o.append(f'<path d="M{L} {y:.1f}h2.2M{R} {y:.1f}h-2.2" class="fg-tick"/>')
        o.append(f'<text x="{L+s.pw/2:.1f}" y="{s.h-8}" class="fg-at" text-anchor="middle">{xl}</text>')
        o.append(f'<text transform="translate(13 {T+s.ph/2:.1f}) rotate(-90)" class="fg-at" text-anchor="middle">{yl}</text>')
        s.parts.insert(0, ''.join(o))
    def clip(s):
        return f'<clipPath id="{s.uid}"><rect x="{s.l}" y="{s.t}" width="{s.pw}" height="{s.ph}"/></clipPath>'
    def line(s, pts, color, w=1.6, dash=None, op=1):
        pts = list(pts)
        if len(pts) > 160: pts = pts[::max(1, len(pts) // 160)] + [pts[-1]]
        d = 'M' + 'L'.join(f'{s.X(x):.1f} {s.Y(y):.1f}' for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        s.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" opacity="{op}"{da} clip-path="url(#{s.uid})"/>')
    def area(s, pts, color, op=.12):
        pts = list(pts)
        if len(pts) > 160: pts = pts[::max(1, len(pts) // 160)] + [pts[-1]]
        d = 'M' + 'L'.join(f'{s.X(x):.1f} {s.Y(y):.1f}' for x, y in pts)
        d += f'L{s.X(pts[-1][0]):.1f} {s.Y(s.yr[0]):.1f}L{s.X(pts[0][0]):.1f} {s.Y(s.yr[0]):.1f}Z'
        s.add(f'<path d="{d}" fill="{color}" opacity="{op}" clip-path="url(#{s.uid})"/>')
    def text(s, x, y, t, cls='fg-note', anchor='start', color=None, data=True):
        if data: x, y = s.X(x), s.Y(y)
        st = f' style="fill:{color}"' if color else ''
        s.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{st}>{t}</text>')
    def letter(s, L):
        s.add(f'<text x="4" y="13" class="fg-lt">{L}</text>')
    def legend(s, items, x, y, dy=14):
        for k, (lab, col, kind) in enumerate(items):
            yy = y + k * dy
            if kind == 'dash':
                s.add(f'<path d="M{x} {yy}h16" stroke="{col}" stroke-width="1.6" stroke-dasharray="3 2.5"/>')
            elif kind == 'dot':
                s.add(f'<circle cx="{x+8}" cy="{yy}" r="3.2" fill="{col}"/>')
            else:
                s.add(f'<path d="M{x} {yy}h16" stroke="{col}" stroke-width="2"/>')
            s.add(f'<text x="{x+22}" y="{yy+3.5}" class="fg-lg">{lab}</text>')
    def out(s, label):
        return svg(s.w, s.h, s.clip() + ''.join(s.parts), label)

FIG = {}

# ------------------------------------------------------------------ Pb–Cu photophysics
def fig_abs():
    p = Plot(xr=(250, 700), yr=(0, 1.08))
    for k, c in (('Br', CBR), ('I', CI)):
        pts = smooth(DIG['abs_' + k], 7); p.line(pts, c, 1.7)
    for x, c, lab, dy in ((546, CBR, '546 nm', -0.0), (557, CI, '557 nm', 0.0)):
        p.add(f'<path d="M{p.X(x):.1f} {p.Y(0)}V{p.Y(0.36):.1f}" stroke="{c}" stroke-width=".9" stroke-dasharray="2 2"/>')
    p.text(600, 0.30, '546 nm', 'fg-note fg-strong', 'start', CBR); p.text(600, 0.22, '557 nm', 'fg-note fg-strong', 'start', CI)
    p.legend([('TJU-88(Br)', CBR, ''), ('TJU-88(I)', CI, '')], p.l + 12, p.t + 132)
    p.frame([300, 400, 500, 600, 700], [0, .2, .4, .6, .8, 1.0], 'Wavelength (nm)', 'Absorbance (norm.)',
            yfmt=lambda v: f'{v:.1f}', minor_x=[250, 350, 450, 550, 650])
    p.letter('a'); return p.out('UV–vis absorption spectra of TJU-88(Br) and TJU-88(I), edges at 546 and 557 nm')

def tangent(pts, lo, hi, x0):
    a = np.array(pts); m = (a[:, 1] > lo) & (a[:, 1] < hi)
    k, b = np.polyfit(a[m, 0], a[m, 1], 1)
    return k, -b / k

def fig_tauc():
    p = Plot(xr=(1.8, 3.0), yr=(0, 80))
    for k, c, eg in (('Br', CBR, 2.41), ('I', CI, 2.35)):
        pts = smooth(DIG['tauc_' + k], 5)
        p.line(pts, c, 1.7)
        slope, xi = tangent(pts, 8, 26, eg)
        x2 = eg + 34 / slope
        p.line([(eg, 0), (x2, 34)], c, 1.0, dash='3 2.5', op=.9)
    p.add(f'<circle cx="{p.X(2.35):.1f}" cy="{p.Y(0):.1f}" r="2.6" fill="{CI}"/><circle cx="{p.X(2.41):.1f}" cy="{p.Y(0):.1f}" r="2.6" fill="{CBR}"/>')
    p.text(2.31, 7, '2.35 eV', 'fg-note fg-strong', 'end', CI)
    p.text(2.62, 4, '2.41 eV', 'fg-note fg-strong', 'start', CBR)
    p.text(2.0, 62, 'ΔE<tspan dy="2" font-size="7">g</tspan><tspan dy="-2"> ≈ 0.06 eV</tspan>', 'fg-note')
    p.legend([('TJU-88(Br)', CBR, ''), ('TJU-88(I)', CI, '')], p.l + 12, p.t + 14)
    p.frame([1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0], [0, 20, 40, 60, 80], 'Photon energy (eV)', '(αhν)² (a.u.)',
            xfmt=lambda v: f'{v:.1f}')
    p.letter('b'); return p.out('Tauc plots giving optical gaps of 2.41 eV (Br) and 2.35 eV (I)')

def fig_pl():
    p = Plot(xr=(420, 650), yr=(0, 5.4))
    for k, c in (('Br', CBR), ('I', CI)):
        pts = smooth(DIG['pl_' + k], 9); pts[:, 1] /= 1000
        p.area(pts, c, .10); p.line(pts, c, 1.7)
    p.text(540, 5.12, 'λ<tspan dy="2" font-size="7">em</tspan><tspan dy="-2"> ≈ 540 nm</tspan>', 'fg-note', 'middle')
    p.legend([('TJU-88(Br)', CBR, ''), ('TJU-88(I)', CI, '')], p.l + 196, p.t + 14)
    p.frame([450, 500, 550, 600, 650], [0, 1, 2, 3, 4, 5], 'Wavelength (nm)', 'PL intensity (10³ a.u.)',
            minor_x=[425, 475, 525, 575, 625])
    p.letter('c'); return p.out('Steady-state photoluminescence spectra, both peaking near 540 nm')

def fig_trpl():
    p = Plot(xr=(0, 1000), yr=(0.01, 1.2), logy=True)
    pars = {'Br': ((34.76, .8271), (546.91, .1729), 123.28), 'I': ((51.74, .7379), (569.84, .2621), 187.52)}
    for k, c in (('Br', CBR), ('I', CI)):
        (t1, a1), (t2, a2), tav = pars[k]
        pts = [(t, a1 * math.exp(-t / t1) + a2 * math.exp(-t / t2)) for t in np.linspace(0, 1000, 400)]
        p.line(pts, c, 1.8)
        # components
        p.line([(t, a2 * math.exp(-t / t2)) for t in np.linspace(0, 1000, 60)], c, .9, dash='2 3', op=.55)
    p.text(980, 0.75, 'τ<tspan dy="2" font-size="7">avg</tspan><tspan dy="-2"> = 123 ns</tspan>', 'fg-note fg-strong', 'end', CBR)
    p.text(980, 0.47, 'τ<tspan dy="2" font-size="7">avg</tspan><tspan dy="-2"> = 188 ns</tspan>', 'fg-note fg-strong', 'end', CI)
    p.text(990, 0.0142, 'dashed: slow component', 'fg-note fg-dim', 'end')
    p.legend([('TJU-88(Br)', CBR, ''), ('TJU-88(I)', CI, '')], p.l + 12, p.t + 116)
    p.frame([0, 200, 400, 600, 800, 1000], [0.01, 0.1, 1], 'Time (ns)', 'Normalized PL (log)',
            yfmt=lambda v: {0.01: '0.01', 0.1: '0.1', 1: '1'}[v],
            minor_y=[k * 10 ** e for e in (-2, -1) for k in range(2, 10)])
    p.letter('d'); return p.out('Biexponential TRPL fits: average lifetimes 123 ns (Br) and 188 ns (I)')

def fig_pc():
    p = Plot(xr=(0, 300), yr=(0, 10.5))
    I = smooth(DIG['pc_I'], 3)
    # light-on windows from the I trace (rising/falling edges)
    on = [(8.5, 37.5), (68.5, 97.5), (128.3, 157.5), (188.3, 217.5), (248.3, 277.5)]
    for a, b in on:
        p.add(f'<rect x="{p.X(a):.1f}" y="{p.t}" width="{p.X(b)-p.X(a):.1f}" height="{p.ph}" class="fg-on"/>')
    for k, c in (('Br', CBR), ('I', CI)):
        p.line(smooth(DIG['pc_' + k], 3), c, 1.6)
    p.text(23, 8.6, 'light on', 'fg-note fg-dim', 'middle')
    p.legend([('TJU-88(Br)', CBR, '')], p.l + 110, p.t + 12); p.legend([('TJU-88(I)', CI, '')], p.l + 196, p.t + 12)
    p.frame([0, 50, 100, 150, 200, 250, 300], [0, 2, 4, 6, 8, 10], 'Time (s)', 'Photocurrent (μA cm⁻²)')
    p.letter('e'); return p.out('Transient photocurrent under chopped illumination: TJU-88(I) about three times TJU-88(Br)')

# ------------------------------------------------------------------ band-edge schematic
def fig_bands():
    w, h = 340, 250
    o = ['<defs>'
         '<linearGradient id="bd-cb" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#5b8bd9" stop-opacity=".55"/><stop offset="1" stop-color="#5b8bd9" stop-opacity=".04"/></linearGradient>'
         '<linearGradient id="bd-vb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d07b3e" stop-opacity=".6"/><stop offset="1" stop-color="#d07b3e" stop-opacity=".04"/></linearGradient>'
         + ''.join(f'<marker id="bd-{k}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" fill="{c}"/></marker>' for k, c in (('br', CBR), ('i', CI), ('k', '#222')))
         + '</defs>']
    o.append('<text x="4" y="13" class="fg-lt">f</text><text x="18" y="13" class="fg-st">Band-edge character (from PDOS)</text>')
    o.append('<path d="M26 222V34" stroke="#222" stroke-width="1" marker-end="url(#bd-k)"/><text transform="translate(18 128) rotate(-90)" class="fg-at" text-anchor="middle">Energy</text>')
    for i_, (lab, eg, xc, col, mk) in enumerate((('TJU-88(Br)', 2.41, 70, CBR, 'br'), ('TJU-88(I)', 2.35, 200, CI, 'i'))):
        cbm = 74; vbm = cbm + eg * 44
        o.append(f'<rect x="{xc}" y="30" width="92" height="{cbm-30}" fill="url(#bd-cb)"/><path d="M{xc} {cbm}h92" stroke="#2f5fb8" stroke-width="1.6"/>')
        o.append(f'<rect x="{xc}" y="{vbm:.1f}" width="92" height="{214-vbm:.1f}" fill="url(#bd-vb)"/><path d="M{xc} {vbm:.1f}h92" stroke="#b5642a" stroke-width="1.6"/>')
        # electron transfer arrow (MLCT) slightly slanted from Cu/S to ligand
        o.append(f'<path d="M{xc+34} {vbm-3:.1f}L{xc+58} {cbm+4}" stroke="{col}" stroke-width="1.7" marker-end="url(#bd-{mk})"/>')
        o.append(f'<circle cx="{xc+34}" cy="{vbm+6:.1f}" r="3.6" fill="#fff" stroke="{col}" stroke-width="1.2"/><circle cx="{xc+58}" cy="{cbm-6}" r="3.6" fill="{col}"/>')
        o.append(f'<text x="{xc+62}" y="{(cbm+vbm)/2+4:.1f}" class="fg-note fg-strong" style="fill:{col}">{eg:.2f} eV</text>')
        # photon squiggle
        sx, sy = xc + 4, (cbm + vbm) / 2 - 18
        d = f'M{sx} {sy}' + ''.join(f' q3 {-4 if t%2==0 else 4} 6 0' for t in range(4))
        o.append(f'<path d="{d}" fill="none" stroke="#c8a400" stroke-width="1.3"/><path d="M{sx+24} {sy}l-4 -3v6z" fill="#c8a400"/><text x="{sx+6}" y="{sy-7}" class="fg-note" style="fill:#a88a00">hν</text>')
        o.append(f'<text x="{xc+46}" y="234" class="fg-lg fg-strong" text-anchor="middle" style="fill:{col}">{lab}</text>')
    o.append('<text x="181" y="46" class="fg-note" text-anchor="middle">CB: mna π* (C/N/O 2p) + Pb 6p</text>')
    o.append('<text x="181" y="206" class="fg-note" text-anchor="middle">VB: Cu 3d + S 3p</text>')
    o.append('<text x="181" y="140" class="fg-note fg-dim" text-anchor="middle">MLCT</text>')
    return svg(w, h, ''.join(o), 'Band-edge schematic from PDOS: Cu 3d and S 3p valence band, ligand pi-star conduction band, MLCT excitation')

# ------------------------------------------------------------------ synthesis route
def mna_skeleton(x, y, s=1.0):
    """2-mercaptonicotinic acid skeletal formula centred near x,y."""
    R = 17 * s
    pts = [(x + R * math.cos(math.radians(90 + 60 * i)), y - R * math.sin(math.radians(90 + 60 * i))) for i in range(6)]
    # ring order: 0 top, 1 upper-left, 2 lower-left, 3 bottom, 4 lower-right, 5 upper-right
    d = 'M' + 'L'.join(f'{px:.1f} {py:.1f}' for px, py in pts) + 'Z'
    o = [f'<path d="{d}" class="fg-bond" fill="none"/>']
    # inner double bonds
    cx, cy = x, y
    for a, b in ((0, 1), (2, 3), (4, 5)):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        f = .72
        o.append(f'<path d="M{cx+(x1-cx)*f:.1f} {cy+(y1-cy)*f:.1f}L{cx+(x2-cx)*f:.1f} {cy+(y2-cy)*f:.1f}" class="fg-bond"/>')
    # N at position 3 (bottom) -> label
    nx, ny = pts[3]
    o.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="5.5" class="fg-knock"/><text x="{nx:.1f}" y="{ny+3.6:.1f}" class="fg-atom" text-anchor="middle" style="fill:{COL["N"]}">N</text>')
    # SH on position 4 (lower-right), COOH on position 5 (upper-right)
    x4, y4 = pts[4]; x5, y5 = pts[5]
    sx, sy = x4 + 15 * s, y4 + 8 * s
    o.append(f'<path d="M{x4:.1f} {y4:.1f}L{sx-4:.1f} {sy-2:.1f}" class="fg-bond"/><text x="{sx:.1f}" y="{sy+4:.1f}" class="fg-atom" style="fill:{COL["S"]}">SH</text>')
    ccx, ccy = x5 + 15 * s, y5 - 8 * s
    o.append(f'<path d="M{x5:.1f} {y5:.1f}L{ccx:.1f} {ccy:.1f}" class="fg-bond"/>')
    o.append(f'<path d="M{ccx:.1f} {ccy:.1f}L{ccx:.1f} {ccy-13:.1f}M{ccx+3:.1f} {ccy:.1f}L{ccx+3:.1f} {ccy-13:.1f}" class="fg-bond"/><text x="{ccx+1.5:.1f}" y="{ccy-15:.1f}" class="fg-atom" text-anchor="middle" style="fill:{COL["O"]}">O</text>')
    o.append(f'<path d="M{ccx:.1f} {ccy:.1f}L{ccx+12:.1f} {ccy+7:.1f}" class="fg-bond"/><text x="{ccx+13:.1f}" y="{ccy+12:.1f}" class="fg-atom" style="fill:{COL["O"]}">OH</text>')
    return ''.join(o)

def fig_route():
    w, h = 340, 250
    M = np.array(SER['pbcu']['variants']['I']['cell']); a, b, c = M
    n = np.cross(c, a)
    o = ['<defs>'
         '<radialGradient id="rt-g1" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f3c39b" stop-opacity=".75"/><stop offset=".6" stop-color="#f7dcc4" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="rt-g2" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#c9d3e6" stop-opacity=".8"/><stop offset=".6" stop-color="#e2e8f3" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="rt-ar" x1="0" x2="1"><stop offset="0" stop-color="#b9b9b9"/><stop offset="1" stop-color="#4a4a4a"/></linearGradient>'
         '<marker id="rt-head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#4a4a4a"/></marker>'
         '</defs>']
    o.append('<text x="4" y="13" class="fg-lt">a</text><text x="18" y="13" class="fg-st">Stepwise assembly</text>')
    # ligand
    o.append(mna_skeleton(36, 94, 0.9))
    o.append('<text x="42" y="140" class="fg-lg fg-strong" text-anchor="middle">H₂mna</text>')
    # Cu-mna unit rendered from the crystal: Cu2S2 core with two mna ligands
    at, bo, _ = build('pbcu', 'I', [(0, 1), (0, 1), (0, 1)], keep=set('Cu S N O C'.split()))
    X = np.array([p[1] for p in at])
    cu = [i for i, p in enumerate(at) if p[0] == 'Cu']
    cen = X[cu].mean(0)
    # keep the connected unit around the Cu pair
    keepi = [i for i in range(len(at)) if np.linalg.norm(X[i] - cen) < 6.2]
    remap = {k: t for t, k in enumerate(keepi)}
    at2 = [at[k] for k in keepi]; bo2 = [(remap[x], remap[y], z) for x, y, z in bo if x in remap and y in remap]
    o.append('<circle cx="170" cy="92" r="52" fill="url(#rt-g1)"/>')
    frag, _ = render(at2, bo2, rot(a, n, 0.35), n, (126, 52, 88, 80), pad=2, fog=.2)
    o.append(frag)
    o.append('<text x="170" y="140" class="fg-lg fg-strong" text-anchor="middle">Cu₂(mna)₂ unit</text>')
    # framework
    at3, bo3, _ = build('pbcu', 'I', [(0, 1), (0.02, 1.98), (0, 2)])
    o.append('<circle cx="292" cy="92" r="54" fill="url(#rt-g2)"/>')
    frag3, _ = render(at3, bo3, rot(a, n, 0.12), n, (252, 46, 80, 92), pad=1, fog=.25)
    o.append(frag3)
    o.append('<text x="292" y="140" class="fg-lg fg-strong" text-anchor="middle">TJU-88(X)</text>')
    for x1, x2, top, bot in ((92, 118, 'Cu', 'Δ'), (218, 246, 'PbX₂', 'Δ')):
        o.append(f'<path d="M{x1} 92H{x2}" stroke="#4a4a4a" stroke-width="1.3" marker-end="url(#rt-head)"/>'
                 f'<text x="{(x1+x2)/2}" y="84" class="fg-note fg-strong" text-anchor="middle">{top}</text>'
                 f'<text x="{(x1+x2)/2}" y="106" class="fg-note fg-dim" text-anchor="middle">{bot}</text>')
    o.append('<text x="170" y="153" class="fg-note fg-dim" text-anchor="middle">Δ = solvothermal</text>')
    o.append('<path d="M16 164H324" class="fg-rule"/>')
    rows = [('soft–soft', 'Cu⁺ binds thiolate S and pyridyl N', COL['Cu']),
            ('hard–borderline', 'Pb²⁺ binds carboxylate O and X⁻', COL['Pb']),
            ('outcome', 'isostructural P−1 layers for X = Br, I', CACC)]
    for k, (t1, t2, col) in enumerate(rows):
        yy = 186 + k * 20
        o.append(f'<rect x="16" y="{yy-10}" width="96" height="14" rx="7" fill="{col}" fill-opacity=".14"/><circle cx="25" cy="{yy-3}" r="3" fill="{col}"/>'
                 f'<text x="32" y="{yy}" class="fg-note fg-strong">{t1}</text><text x="122" y="{yy}" class="fg-note">{t2}</text>')
    return svg(w, h, ''.join(o), 'Stepwise assembly: H2mna and Cu form a Cu2(mna)2 unit, which with PbX2 builds TJU-88(X)')

# ------------------------------------------------------------------ structures
def legend_elems(els, x, y, step=None):
    o = []; cx = x
    for e in els:
        o.append(f'<circle cx="{cx}" cy="{y}" r="4" fill="url(#xg-{e})"/><text x="{cx+7}" y="{y+3.5}" class="fg-lg">{e}</text>')
        cx += step or (18 + 7 * len(e))
    return ''.join(o)

def struct_panel(letter, frag, glyph, title, w=340, h=250, leg=None, label=''):
    body = frag + glyph + f'<text x="4" y="13" class="fg-lt">{letter}</text><text x="18" y="13" class="fg-st">{title}</text>' + (leg or '')
    return svg(w, h, body, label or title)

PPB = {'Pb': {'I', 'S', 'O'}}

def pbcu_structs():
    M = np.array(SER['pbcu']['variants']['I']['cell']); a, b, c = M
    n = np.cross(c, a)
    out = []
    at, bo, _ = build('pbcu', 'I', [(0, 1), (-0.05, 2.95), (0, 3)])
    f, info = render(at, bo, rot(a, n, 0.12), n, (0, 18, 340, 210), pad=6, fog=.3)
    out.append(struct_panel('b', f, axes_glyph(info, M, 30, 232), 'Layer stacking, view ≈ a',
                            leg=legend_elems(['Pb', 'Cu', 'I', 'S', 'O', 'N', 'C'], 70, 240, 34), label='TJU-88(I) packing: Pb–Cu layers stacked with mna ligands'))
    at, bo, _ = build('pbcu', 'I', [(0, 4), (0.08, 0.92), (0, 1.6)])
    f, info = render(at, bo, rot(-n, a, 0.18), np.cross(n, a), (0, 18, 340, 222), pad=6, fog=.3)
    out.append(struct_panel('c', f, axes_glyph(info, M, 30, 232), 'One layer, face-on', label='One TJU-88(I) layer viewed face-on'))
    at, bo, _ = build('pbcu', 'I', [(0, 5), (0, 1), (0, 1)], keep=set('Pb Cu S I'.split()))
    upv = np.cross(rot(c, a, 0.4), a)
    f, info = render(at, bo, rot(c, a, 0.4), upv, (0, 22, 340, 200), rscale=1.1, pad=4)
    note = '<text x="170" y="236" class="fg-note" text-anchor="middle">[Pb₂Cu₂S₂I₂] ribbon along a · Cu···Cu 2.69 Å (dashed)</text>'
    out.append(struct_panel('d', f, axes_glyph(info, M, 30, 214) + note, 'Inorganic ribbon', label='Inorganic Pb2Cu2S2I2 ribbon with Cu–Cu contacts'))
    return out

def tmof_structs():
    M = np.array(SER['tmof24']['variants']['Cl']['cell'])
    out = []
    at, bo, _ = build('tmof24', 'Cl', [(-0.02, 2.02), (-0.02, 2.02), (0, 1)], shell=True)
    f, info = render(at, bo, -rot(M[2], [1, 0, 0], 0.06), M[1], (0, 18, 340, 214), rscale=1.15, pad=2, fog=.2, poly={'Pb': {'Cl', 'O'}}, poly_op=.5)
    out.append(struct_panel('a', f, axes_glyph(info, M, 30, 232), 'TMOF-24, view down c',
                            leg=legend_elems(['Pb', 'Na', 'Cl', 'O', 'C'], 196, 244, 28), label='TMOF-24 viewed down c showing channels'))
    return out

def tzpy_structs():
    out = []
    for L, v, vol in (('a', 'Cl', '839.9'), ('b', 'Br', '872.0'), ('c', 'I', '935.1')):
        M = np.array(SER['tzpy']['variants'][v]['cell'])
        at, bo, _ = build('tzpy', v, [(0, 1), (0, 3), (0, 1)], shell=True)
        view = rot(np.cross(M[1], M[0]), M[1], 0.22)
        f, info = render(at, bo, view, M[1], (0, 20, 240, 224), pad=6, fog=.28, poly={'Pb': {'Cl', 'Br', 'I', 'N'}}, poly_op=.42)
        out.append(struct_panel(L, f, axes_glyph(info, M, 24, 236, L=12), f'TzPy–PbX₂, X = {v}', w=240, h=250,
                                leg=f'<text x="232" y="244" class="fg-note fg-dim" text-anchor="end">V = {vol} Å³</text>',
                                label=f'TzPy–Pb{v}2 chain structure'))
    return out

# ------------------------------------------------------------------ ML
def fig_esol():
    w, h = 340, 250
    rows = [('Random split', 1117, 0.591, 0.911, 1.099, 'SVR', (0.557, 0.636)),
            ('Scaffold groups (S1)', 1117, 0.793, 0.911, 1.099, 'XGB', None),
            ('Ring scaffolds (S2)', 801, 0.775, 0.954, 1.076, 'SVR', None),
            ('Acyclic only (S3)', 316, 0.509, 0.790, 1.154, 'XGB', None)]
    p = Plot(w, h, xr=(0.4, 1.2), yr=(0, 4), m=(112, 14, 30, 42))
    for i, (lab, n, new, esol, fixed, mdl, ci) in enumerate(rows):
        y = 3.5 - i
        Y = p.Y(y)
        p.add(f'<path d="M{p.X(new):.1f} {Y:.1f}H{p.X(fixed):.1f}" class="fg-rule"/>')
        if ci: p.add(f'<path d="M{p.X(ci[0]):.1f} {Y:.1f}H{p.X(ci[1]):.1f}" stroke="{CACC}" stroke-width="3" opacity=".45" stroke-linecap="round"/>')
        p.add(f'<rect x="{p.X(fixed)-3:.1f}" y="{Y-3:.1f}" width="6" height="6" class="fg-hollow"/>')
        p.add(f'<circle cx="{p.X(esol):.1f}" cy="{Y:.1f}" r="3.6" fill="#8b93a6"/>')
        p.add(f'<circle cx="{p.X(new):.1f}" cy="{Y:.1f}" r="4.2" fill="{CACC}"/>')
        p.add(f'<text x="{p.X(new):.1f}" y="{Y-8:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{CACC}">{new:.3f}</text>')
        p.add(f'<text x="{p.X(esol):.1f}" y="{Y-8:.1f}" class="fg-note fg-dim" text-anchor="middle">{esol:.3f}</text>')
        p.add(f'<text x="{p.l-8}" y="{Y-1:.1f}" class="fg-lg" text-anchor="end">{lab}</text>')
        p.add(f'<text x="{p.l-8}" y="{Y+10:.1f}" class="fg-note fg-dim" text-anchor="end">n = {n:,} · {mdl}</text>')
    p.legend([('Best new model', CACC, 'dot')], 20, 12); p.legend([('ESOL', '#8b93a6', 'dot')], 120, 12)
    p.add(f'<rect x="181" y="9" width="6" height="6" class="fg-hollow"/><text x="192" y="15.5" class="fg-lg">ESOL, fixed coefficients</text>')
    p.parts[-2:] = p.parts[-2:]  # noop
    # second legend item offset horizontally
    p.parts = [x for x in p.parts]
    p.frame([0.4, 0.6, 0.8, 1.0, 1.2], [], 'Pooled out-of-fold RMSE (log S)', '', xfmt=lambda v: f'{v:.1f}')
    p.letter('a')
    s = p.out('Best model versus ESOL RMSE under four evaluation protocols')
    return s

def fig_gap():
    p = Plot(xr=(0, 4), yr=(0.55, 0.82), m=(48, 14, 16, 54))
    steps = [('A', 'random', 'all 1,117', 0.591), ('B', 'random', 'eval rings', 0.626), ('C', 'random', 'train rings', 0.627), ('D', 'scaffold', 'rings', 0.775)]
    prev = None
    for i, (L, sp, sub, v) in enumerate(steps):
        x0, x1 = p.X(i + 0.22), p.X(i + 0.78)
        base = p.Y(0.55)
        if prev is None:
            p.add(f'<rect x="{x0:.1f}" y="{p.Y(v):.1f}" width="{x1-x0:.1f}" height="{base-p.Y(v):.1f}" fill="#8b93a6" opacity=".55" rx="1.5"/>')
        else:
            col = CACC if v - prev > 0.1 else '#8b93a6'
            p.add(f'<rect x="{x0:.1f}" y="{p.Y(prev):.1f}" width="{x1-x0:.1f}" height="{base-p.Y(prev):.1f}" fill="#8b93a6" opacity=".22" rx="1.5"/>')
            p.add(f'<rect x="{x0:.1f}" y="{p.Y(v):.1f}" width="{x1-x0:.1f}" height="{max(p.Y(prev)-p.Y(v),1.2):.1f}" fill="{col}" rx="1.5"/>')
            p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.Y(v)-16:.1f}" class="fg-note fg-strong" text-anchor="middle" style="fill:{col}">+{v-prev:.3f}</text>')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.Y(v)-5:.1f}" class="fg-note" text-anchor="middle">{v:.3f}</text>')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.t+p.ph+14}" class="fg-lg" text-anchor="middle">{L}</text>')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.t+p.ph+25}" class="fg-note fg-dim" text-anchor="middle">{sp}</text>')
        p.add(f'<text x="{(x0+x1)/2:.1f}" y="{p.t+p.ph+35}" class="fg-note fg-dim" text-anchor="middle">{sub}</text>')
        prev = v
    p.frame([], [0.55, 0.60, 0.65, 0.70, 0.75, 0.80], '', 'RMSE (log S)', yfmt=lambda v: f'{v:.2f}')
    p.text(0.2, 0.80, 'Combined + SVR, fixed', 'fg-note fg-dim', data=True)
    p.letter('b'); return p.out('Decomposition of the random-to-scaffold gap; scaffold isolation adds 0.148')

def fig_oxide():
    rows = list(csv.DictReader(open('/root/.claude/uploads/77b30bd8-eeed-571c-ab77-b6ee57ad18a5/c42d7351-submission_final.csv')))
    fe = np.array([float(r['formation_energy_ev_natom']) for r in rows]); bg = np.array([float(r['bandgap_energy_ev']) for r in rows])
    p = Plot(xr=(0, 5.5), yr=(0, 0.55))
    p.add(f'<g fill="{CACC}" fill-opacity=".55">')
    for x, y in zip(bg, fe):
        p.add(f'<circle cx="{p.X(x):.0f}" cy="{p.Y(y):.0f}" r="2.1"/>')
    p.add('</g>')
    p.text(5.35, 0.515, f'n = {len(rows)} test crystals', 'fg-note fg-dim', 'end')
    p.text(5.35, 0.485, '(Al<tspan dy="2" font-size="7">x</tspan><tspan dy="-2">Ga</tspan><tspan dy="2" font-size="7">y</tspan><tspan dy="-2">In</tspan><tspan dy="2" font-size="7">z</tspan><tspan dy="-2">)₂O₃</tspan>', 'fg-note fg-dim', 'end')
    p.frame([0, 1, 2, 3, 4, 5], [0, 0.1, 0.2, 0.3, 0.4, 0.5], 'Predicted band gap (eV)', 'Predicted E_f (eV/atom)'.replace('E_f', 'E<tspan dy="2" font-size="8">f</tspan><tspan dy="-2"></tspan>'),
            yfmt=lambda v: f'{v:.1f}')
    p.letter('c'); return p.out('Predicted formation energy versus band gap for 480 held-out Al–Ga–In oxides')

if __name__ == '__main__':
    FIG['pbcu_route'] = fig_route()
    s = pbcu_structs(); FIG['pbcu_stack'], FIG['pbcu_layer'], FIG['pbcu_ribbon'] = s
    FIG['pbcu_abs'] = fig_abs(); FIG['pbcu_tauc'] = fig_tauc(); FIG['pbcu_pl'] = fig_pl()
    FIG['pbcu_trpl'] = fig_trpl(); FIG['pbcu_pc'] = fig_pc(); FIG['pbcu_bands'] = fig_bands()
    FIG['tmof_struct'], = tmof_structs()
    FIG['tzpy_cl'], FIG['tzpy_br'], FIG['tzpy_i'] = tzpy_structs()
    FIG['ml_esol'] = fig_esol(); FIG['ml_gap'] = fig_gap(); FIG['ml_oxide'] = fig_oxide()
    for k, v in FIG.items(): open(os.path.join(OUT, k + '.svg'), 'w').write(v)
    open('/tmp/claude-0/s/946667750021/scratchpad/fig/out/xdefs.svg', 'w').write(xdefs())
    print('wrote', len(FIG))
