"""Orthographic ball-and-stick SVG renderer for the site's structure data."""
import json, math, os, re, itertools
import numpy as np

S = json.load(open(os.path.join(os.path.dirname(__file__), 'structures.json')))
SER = {s['id']: s for s in S}

COL = {'Pb': '#5d6675', 'Cu': '#d07b3e', 'Na': '#9b7fd1', 'I': '#7a3fa3', 'Br': '#a8322d',
       'Cl': '#2fa35a', 'S': '#e1b927', 'N': '#2f5fdc', 'O': '#e0352b', 'C': '#7d7d7d', 'H': '#f0f0f0'}
RAD = {'Pb': .62, 'Cu': .50, 'Na': .46, 'I': .60, 'Br': .54, 'Cl': .48, 'S': .44,
       'N': .30, 'O': .30, 'C': .28, 'H': .17}
ORG = set('C H N O S'.split())
# max bond lengths (Angstrom)
BMAX = {}
def _b(a, b, d): BMAX[frozenset((a, b))] = d
for x, d in (('I', 3.55), ('Br', 3.35), ('Cl', 3.2), ('S', 3.15), ('O', 2.95), ('N', 2.95)): _b('Pb', x, d)
for x, d in (('I', 2.85), ('Br', 2.7), ('Cl', 2.6), ('S', 2.45), ('N', 2.2), ('O', 2.3)): _b('Cu', x, d)
for x, d in (('O', 2.75), ('Cl', 3.05)): _b('Na', x, d)
for a, b, d in (('C', 'C', 1.68), ('C', 'N', 1.6), ('C', 'O', 1.5), ('C', 'S', 1.9), ('C', 'H', 1.2),
                ('N', 'H', 1.15), ('O', 'H', 1.1), ('N', 'N', 1.5), ('N', 'S', 1.8)): _b(a, b, d)
CUCU = 2.85


def parse_op(op):
    rows = []
    for e in op.replace(' ', '').lower().split(','):
        v = [0., 0., 0.]; t = 0.
        for sgn, term in re.findall(r'([+-]?)([^+-]+)', e):
            s = -1. if sgn == '-' else 1.
            if term in 'xyz': v['xyz'.index(term)] += s
            else:
                t += s * (eval(term) if '/' in term else float(term))
        rows.append((v, t))
    R = np.array([r[0] for r in rows]); T = np.array([r[1] for r in rows])
    return R, T


def unit_cell(var):
    at = [(a[0], np.array(a[1:4], float)) for a in var['atoms']]
    if 'symops' in var:
        out = []
        for op in var['symops']:
            R, T = parse_op(op)
            for el, f in at:
                g = (R @ f + T) % 1.0
                out.append((el, g))
        ded = []
        for el, g in out:
            if not any(e == el and np.allclose(((g - h + .5) % 1) - .5, 0, atol=2e-3) for e, h in ded):
                ded.append((el, g))
        return ded
    return at


def build(sid, vid, window, hideH=True, keep=None, completion=True, shell=False):
    s = SER[sid]; var = s['variants'][vid]
    M = np.array(var['cell'], float)  # rows a,b,c
    uc = unit_cell(var)
    lo = np.array([w[0] for w in window]); hi = np.array([w[1] for w in window])
    pool = []
    rng = [range(int(math.floor(lo[k])) - 1, int(math.ceil(hi[k])) + 1) for k in range(3)]
    for n in itertools.product(*rng):
        for el, f in uc:
            g = f + np.array(n)
            if hideH and el == 'H': continue
            if keep and el not in keep: continue
            pool.append((el, g))
    marg = np.array([8.5 / np.linalg.norm(M[k]) for k in range(3)])
    pool = [p for p in pool if np.all((p[1] >= lo - marg) & (p[1] <= hi + marg))]
    els = [p[0] for p in pool]; F = np.array([p[1] for p in pool]); X = F @ M
    inwin = np.all((F >= lo - 1e-6) & (F <= hi + 1e-6), axis=1)
    N = len(pool)
    # organic components
    D = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)
    parent = list(range(N))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(N):
        if els[i] not in ORG: continue
        for j in range(i + 1, N):
            if els[j] in ORG:
                m = BMAX.get(frozenset((els[i], els[j])))
                if m and D[i, j] < m: parent[find(i)] = find(j)
    sel = np.zeros(N, bool)
    comps = {}
    for i in range(N):
        if els[i] in ORG: comps.setdefault(find(i), []).append(i)
        else: sel[i] = inwin[i]
    for c, idx in comps.items():
        cen = F[idx].mean(0)
        if completion:
            if np.all((cen >= lo - 1e-6) & (cen <= hi + 1e-6)): sel[idx] = True
        else:
            sel[idx] = inwin[idx]
    if shell:
        METAL = {'Pb', 'Cu', 'Na'}
        add = []
        for i in np.where(sel)[0]:
            if els[i] not in METAL: continue
            for j in range(N):
                if sel[j] or els[j] in METAL: continue
                m = BMAX.get(frozenset((els[i], els[j])))
                if m and D[i, j] < m: add.append(j)
        sel[add] = True
    idx = np.where(sel)[0]
    atoms = [(els[i], X[i]) for i in idx]
    bonds = []
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            pair = frozenset((els[i], els[j]))
            if els[i] == 'Cu' and els[j] == 'Cu':
                if D[i, j] < CUCU: bonds.append((a, b, 'dash'))
                continue
            m = BMAX.get(pair)
            if m and D[i, j] < m: bonds.append((a, b, 'solid'))
    return atoms, bonds, M


def basis(view, up):
    v = np.array(view, float); v /= np.linalg.norm(v)
    u = np.array(up, float); u = u - v * (u @ v); u /= np.linalg.norm(u)
    r = np.cross(u, v)
    return r, u, v


def rot(vec, axis, ang):
    axis = np.array(axis, float); axis /= np.linalg.norm(axis)
    vec = np.array(vec, float)
    return vec * math.cos(ang) + np.cross(axis, vec) * math.sin(ang) + axis * (axis @ vec) * (1 - math.cos(ang))


def render(atoms, bonds, view, up, box, scale=None, pad=10, rscale=1.0, bw=None, fog=0.45,
           cell=None, cell_origin=None, ghost=None, poly=None, poly_op=0.34):
    """box = (x, y, w, h) in svg units. Returns svg string fragment."""
    r_, u_, v_ = basis(view, up)
    P = np.array([[a[1] @ r_, -(a[1] @ u_), a[1] @ v_] for a in atoms])
    x0, y0, w, h = box
    mn = P[:, :2].min(0) - 0.7; mx = P[:, :2].max(0) + 0.7
    if scale is None:
        scale = min((w - 2 * pad) / (mx[0] - mn[0]), (h - 2 * pad) / (mx[1] - mn[1]))
    cx = x0 + w / 2 - scale * (mn[0] + mx[0]) / 2
    cy = y0 + h / 2 - scale * (mn[1] + mx[1]) / 2
    Q = np.c_[cx + scale * P[:, 0], cy + scale * P[:, 1], P[:, 2]]
    zmin, zmax = Q[:, 2].min(), Q[:, 2].max()
    def fogv(z):  # 0 near .. fog far ; view vector points away from viewer
        if zmax - zmin < 1e-6: return 0
        return fog * (z - zmin) / (zmax - zmin)
    bw = bw or max(1.1, scale * 0.16)
    items = []
    hide = set()
    if poly:
        nb = {}
        for a, b, kind in bonds:
            if kind != 'solid': continue
            for c_, l_ in ((a, b), (b, a)):
                if atoms[c_][0] in poly and atoms[l_][0] in poly[atoms[c_][0]]:
                    nb.setdefault(c_, []).append(l_)
        for c_, ls in nb.items():
            if len(ls) < 4: continue
            P3 = np.array([atoms[l][1] for l in ls]); n = len(ls)
            faces = []
            for i, j, k in itertools.combinations(range(n), 3):
                nrm = np.cross(P3[j] - P3[i], P3[k] - P3[i])
                if np.linalg.norm(nrm) < 1e-6: continue
                sd = (P3 - P3[i]) @ nrm
                if np.all(sd <= 1e-3) or np.all(sd >= -1e-3): faces.append((i, j, k))
            col = COL[atoms[c_][0]]
            for f in faces:
                q = Q[[ls[t] for t in f]]
                z = q[:, 2].mean()
                pts = ' '.join(f'{x:.1f},{y:.1f}' for x, y, _ in q)
                items.append((z + 0.05, f'<polygon points="{pts}" fill="{col}" fill-opacity="{poly_op}" class="xg-poly"{op(fogv(z))}/>'))
            for l in ls: hide.add(frozenset((c_, l)))
    for a, b, kind in bonds:
        if frozenset((a, b)) in hide: continue
        A, B = Q[a], Q[b]; ea, eb = atoms[a][0], atoms[b][0]
        M = (A + B) / 2
        if kind == 'dash':
            items.append((M[2] + 0.01, f'<line x1="{A[0]:.1f}" y1="{A[1]:.1f}" x2="{B[0]:.1f}" y2="{B[1]:.1f}" stroke="{COL["Cu"]}" stroke-width="{bw*0.7:.2f}" stroke-dasharray="{bw*1.2:.1f} {bw*1.1:.1f}" stroke-linecap="round" opacity="{1-fogv(M[2]):.2f}"/>'))
            continue
        z = M[2]
        items.append((z + 0.02, f'<g{op(fogv(z))}><path d="M{A[0]:.1f} {A[1]:.1f}L{B[0]:.1f} {B[1]:.1f}" class="xo" style="stroke-width:{bw+1.0:.2f}"/>'
                      f'<path d="M{A[0]:.1f} {A[1]:.1f}L{M[0]:.1f} {M[1]:.1f}" class="xb-{ea}"/><path d="M{M[0]:.1f} {M[1]:.1f}L{B[0]:.1f} {B[1]:.1f}" class="xb-{eb}"/></g>'))
    for i, (el, _) in enumerate(atoms):
        q = Q[i]; rr = RAD[el] * scale * rscale
        items.append((q[2], f'<circle cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="{rr:.1f}" class="xa-{el}"{op(fogv(q[2]))}/>'))
    items.sort(key=lambda t: -t[0])
    out = []
    if cell is not None:
        o = np.array(cell_origin if cell_origin is not None else [0, 0, 0], float) @ cell
        a, b, c = cell
        corners = {}
        for i, j, k in itertools.product((0, 1), repeat=3):
            p = o + i * a + j * b + k * c
            corners[(i, j, k)] = (cx + scale * (p @ r_), cy - scale * (p @ u_))
        edges = [((0,0,0),(1,0,0)),((0,0,0),(0,1,0)),((0,0,0),(0,0,1)),((1,0,0),(1,1,0)),((1,0,0),(1,0,1)),((0,1,0),(1,1,0)),((0,1,0),(0,1,1)),((0,0,1),(1,0,1)),((0,0,1),(0,1,1)),((1,1,0),(1,1,1)),((1,0,1),(1,1,1)),((0,1,1),(1,1,1))]
        d = ''.join(f'M{corners[p][0]:.1f} {corners[p][1]:.1f}L{corners[q][0]:.1f} {corners[q][1]:.1f}' for p, q in edges)
        out.append(f'<path d="{d}" class="xg-cell" fill="none"/>')
    out.append(f'<g style="stroke-width:{bw:.2f}">' + ''.join(t[1] for t in items) + '</g>')
    return '\n'.join(out), dict(scale=scale, cx=cx, cy=cy, r=r_, u=u_, v=v_)


def op(f):
    v = round(1 - f, 2)
    return '' if v >= 0.995 else f' opacity="{v:g}"'


def axes_glyph(info, cell, x, y, L=16, labels='abc'):
    """Small crystallographic axis triad."""
    out = []
    for vec, lab in zip(cell, labels):
        d = np.array([vec @ info['r'], -(vec @ info['u'])])
        n = np.linalg.norm(d)
        if n < 0.25 * np.linalg.norm(vec):
            out.append(f'<circle cx="{x}" cy="{y}" r="2.2" class="xg-ax-dot"/><text x="{x+5}" y="{y-5}" class="xg-ax">{lab}</text>')
            continue
        d = d / n * L
        out.append(f'<line x1="{x}" y1="{y}" x2="{x+d[0]:.1f}" y2="{y+d[1]:.1f}" class="xg-ax-l"/>'
                   f'<text x="{x+d[0]*1.45:.1f}" y="{y+d[1]*1.45+3.5:.1f}" class="xg-ax" text-anchor="middle">{lab}</text>')
    return ''.join(out)


def defs():
    g = []
    for el, c in COL.items():
        g.append(f'<radialGradient id="xg-{el}" cx="0.36" cy="0.32" r="0.75"><stop offset="0" stop-color="{mix(c, "#ffffff", .62)}"/><stop offset="0.5" stop-color="{c}"/><stop offset="1" stop-color="{mix(c, "#000000", .42)}"/></radialGradient>')
    return ''.join(g)


def mix(a, b, t):
    a = [int(a[i:i+2], 16) for i in (1, 3, 5)]; b = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(a, b))
