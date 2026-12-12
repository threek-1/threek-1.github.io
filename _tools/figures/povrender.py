"""POV-Ray ball-and-stick renderer with coordination polyhedra (ASE writes the scene).

render(atoms, bonds, view, up, out_png, ...) where atoms = [(el, xyz)], bonds = [(i, j, ...)]
from xtal.build(). Polyhedra are convex hulls of a metal and its bonded ligand atoms.
"""
import os, re, subprocess
import numpy as np
from ase import Atoms
from ase.io import write
from scipy.spatial import ConvexHull
from PIL import Image, ImageChops

COL = {'Pb': (0.35, 0.37, 0.42), 'Cu': (0.12, 0.62, 0.70), 'Na': (0.62, 0.45, 0.85), 'I': (0.55, 0.22, 0.62),
       'Br': (0.62, 0.30, 0.14), 'Cl': (0.20, 0.66, 0.30), 'S': (0.95, 0.76, 0.18), 'N': (0.19, 0.31, 0.90),
       'O': (0.86, 0.16, 0.13), 'C': (0.42, 0.42, 0.42), 'H': (0.92, 0.92, 0.92)}
RAD = {'Pb': 0.62, 'Cu': 0.46, 'Na': 0.50, 'I': 0.56, 'Br': 0.50, 'Cl': 0.44, 'S': 0.38, 'N': 0.27,
       'O': 0.27, 'C': 0.24, 'H': 0.14}


def basis(view, up):
    v = np.array(view, float); v /= np.linalg.norm(v)
    u = np.array(up, float); u -= v * (u @ v); u /= np.linalg.norm(u)
    r = np.cross(u, v)
    return np.array([r, u, v])


def render(atoms, bonds, view, up, out_png, width=1800, rscale=1.0, bond_r=0.13, poly=None,
           poly_alpha=0.45, poly_col=None, hide=(), pad=30, scale_override=None, poly_vertices=None):
    keep = [k for k, a in enumerate(atoms) if a[0] not in hide]
    rem = {o: n for n, o in enumerate(keep)}
    els = [atoms[k][0] for k in keep]
    R = basis(view, up)
    X = np.array([atoms[k][1] for k in keep]) @ R.T
    shift = (X.max(0) + X.min(0)) / 2
    X -= shift
    bd = [(rem[b[0]], rem[b[1]]) for b in bonds if b[0] in rem and b[1] in rem and (len(b) < 3 or b[2] != 'dash')]
    at = Atoms(els, positions=X)
    tmp = os.path.splitext(out_png)[0]
    base = os.path.basename(tmp)
    wd = os.path.dirname(out_png) or '.'
    cwd = os.getcwd(); os.chdir(wd)
    write(base + '.pov', at, format='pov', rotation='0x', radii=[RAD[e] * rscale for e in els],
          colors=[COL[e] for e in els],
          povray_settings=dict(canvas_width=width, celllinewidth=0, background='White', camera_type='orthographic',
                               textures=['jmol'] * len(at), bondatoms=[(a, b, (0, 0, 0)) for a, b in bd],
                               bondlinewidth=bond_r, area_light=[(2., 3., 40.), 'White', .7, .7, 3, 3]))
    pov = open(base + '.pov').read()
    # recover the offset ASE applied to the coordinates
    m = re.search(r'atom\(<\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)>', pov)
    off = np.array([float(m.group(i)) for i in (1, 2, 3)]) - X[0]
    if poly:
        tri = []
        for c, e in enumerate(els):
            if e not in poly: continue
            orig = keep[c]
            if poly_vertices and orig in poly_vertices:
                P = np.array(poly_vertices[orig]) @ R.T - shift + off
            else:
                nb = [b if a == c else a for a, b in bd if c in (a, b)]
                nb = [n for n in nb if els[n] in poly[e]]
                if len(nb) < 4: continue
                P = X[nb] + off
            try:
                h = ConvexHull(P)
            except Exception:
                continue
            col = (poly_col or {}).get(e, COL[e])
            for s in h.simplices:
                a, b, d = P[s]
                tri.append(f'triangle{{<{a[0]:.3f},{a[1]:.3f},{a[2]:.3f}>,<{b[0]:.3f},{b[1]:.3f},{b[2]:.3f}>,<{d[0]:.3f},{d[1]:.3f},{d[2]:.3f}>}}')
            pov += ('mesh{' + ''.join(tri[-len(h.simplices):]) +
                    f' texture{{pigment{{rgbt <{col[0]:.2f},{col[1]:.2f},{col[2]:.2f},{1 - poly_alpha:.2f}>}} finish{{ambient 0.45 diffuse 0.6 specular 0.3 roughness 0.02}}}} no_shadow}}\n')
        open(base + '.pov', 'w').write(pov)
    subprocess.run(['povray', base + '.ini'], check=True, capture_output=True)
    os.chdir(cwd)
    im0 = Image.open(tmp + '.png').convert('RGBA')
    im = Image.new('RGB', im0.size, 'white'); im.paste(im0, mask=im0.split()[3])
    bb = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox()
    im = im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.width), min(bb[3] + pad, im.height)))
    im.save(out_png)
    return im


ORG = {'C', 'N', 'O', 'S', 'H'}
METALS = {'Pb', 'Cu', 'Na'}


def prune(atoms, bonds, min_span=6.0):
    """Drop organic fragments that are bonded to metals at only one end (cut at the window edge)."""
    import networkx as nx
    els = [a[0] for a in atoms]; X = np.array([a[1] for a in atoms])
    G = nx.Graph(); G.add_nodes_from(range(len(atoms)))
    G.add_edges_from((b[0], b[1]) for b in bonds if els[b[0]] in ORG and els[b[1]] in ORG)
    drop = set()
    for comp in nx.connected_components(G):
        comp = list(comp)
        if not any(els[k] in ORG for k in comp) or len(comp) < 4: continue
        anchors = [k for k in comp for b in bonds if k in b[:2] and els[b[0] if b[1] == k else b[1]] in METALS]
        if not anchors:
            drop.update(comp); continue
        P = X[anchors]
        if np.max(np.linalg.norm(P[:, None] - P[None], axis=2)) < min_span:
            drop.update(comp)
    keep = [k for k in range(len(atoms)) if k not in drop]
    # metals left with no ligand at all are dropped too
    rem = {o: n for n, o in enumerate(keep)}
    nb = [(rem[b[0]], rem[b[1]]) + tuple(b[2:]) for b in bonds if b[0] in rem and b[1] in rem]
    return [atoms[k] for k in keep], nb
