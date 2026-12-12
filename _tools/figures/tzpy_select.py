"""Ray-traced TzPy-PbI2 structure (ASE + POV-Ray) from the SCXRD cell in structures.json.

Shows two edge-sharing [PbI2]n chains (vertical, along b) bridged by one sheet of TzPy ligands,
viewed perpendicular to both the chain axis and the ligand long axis. Only complete ligands are kept,
and only I atoms bonded to a kept Pb. H atoms are not in the data set.
Run: python3 _tools/figures/render_tzpy.py   (needs ase, networkx, povray)
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import networkx as nx
from ase import Atoms
from ase.io import write
from ase.neighborlist import neighbor_list
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'assets', 'figures')
S = {s['id']: s for s in json.load(open(os.path.join(HERE, 'structures.json')))}
v = S['tzpy']['variants']['I']
cell = np.array(v['cell'])
at = Atoms([a[0] for a in v['atoms']], scaled_positions=np.array([a[1:4] for a in v['atoms']], float) % 1.0,
           cell=cell, pbc=True).repeat((3, 5, 3))
at.pbc = False

cut = {('I', 'Pb'): 3.7, ('N', 'Pb'): 2.95, ('C', 'C'): 1.65, ('C', 'N'): 1.6, ('C', 'S'): 1.85, ('N', 'S'): 1.8}
i, j, d = neighbor_list('ijd', at, 3.7)
bonds = []
for a, b, dd in zip(i, j, d):
    if a >= b: continue
    k = tuple(sorted((at[a].symbol, at[b].symbol)))
    if k in cut and dd <= cut[k]:
        bonds.append((a, b))

sym = at.get_chemical_symbols()
pos = at.get_positions()
G = nx.Graph(); G.add_edges_from((a, b) for a, b in bonds if sym[a] in 'CNS' and sym[b] in 'CNS')
ligs = [sorted(c) for c in nx.connected_components(G) if len(c) == 20]

pbN = {b if sym[a] == 'Pb' else a for a, b in bonds if {sym[a], sym[b]} == {'Pb', 'N'}}
L0 = next(L for L in ligs if len([k for k in L if k in pbN]) == 2)
nn = [k for k in L0 if k in pbN]
axis = pos[nn[1]] - pos[nn[0]]
bvec = cell[1] / np.linalg.norm(cell[1])
axis -= (axis @ bvec) * bvec; axis /= np.linalg.norm(axis)
view = np.cross(axis, bvec); view /= np.linalg.norm(view)

centre = pos.mean(0)
def coords(p):
    r = p - centre
    return np.array([r @ axis, r @ bvec, r @ view])

lc = np.array([coords(pos[L].mean(0)) for L in ligs])
mid = int(np.argmin(np.linalg.norm(lc, axis=1)))
x0, z0 = lc[mid, 0], lc[mid, 2]
keepL = [L for L, c in zip(ligs, lc) if abs(c[2] - z0) < 1.0 and abs(c[0] - x0) < 2.0 and abs(c[1]) < 12.0]
keep = set().union(*map(set, keepL))
ligN = keep & pbN
pbs = {a if sym[a] == 'Pb' else b for a, b in bonds if {sym[a], sym[b]} == {'Pb', 'N'} and (a in ligN or b in ligN)}
chainx = sorted({round(coords(pos[p])[0], 1) for p in pbs})
for p in range(len(at)):
    if sym[p] == 'Pb':
        c = coords(pos[p])
        if any(abs(c[0] - x) < 0.8 for x in chainx) and abs(c[2] - z0) < 3.5 and abs(c[1]) < 13.0:
            pbs.add(p)
pbs = {p for p in pbs if any(((a == p and b in ligN) or (b == p and a in ligN)) for a, b in bonds)}
keep |= pbs
keep |= {b if sym[a] == 'Pb' else a for a, b in bonds if {sym[a], sym[b]} == {'Pb', 'I'} and (a in pbs or b in pbs)}
idx = sorted(keep)
remap = {o: n for n, o in enumerate(idx)}
bonds = [(remap[a], remap[b]) for a, b in bonds if a in keep and b in keep]
at = at[idx]

# full PbX4N2 coordination for the polyhedra (vertices from the whole supercell, not only the shown ligands)
_full_pos = pos; _full_sym = sym
POLYV = {}
_nb = {}
for a_, b_, d_ in zip(i, j, d):
    if _full_sym[a_] == 'Pb' and _full_sym[b_] in ('I', 'N') and d_ < (3.7 if _full_sym[b_] == 'I' else 2.95):
        _nb.setdefault(a_, []).append(_full_pos[b_])
for n_new, o in enumerate(idx):
    if _full_sym[o] == 'Pb' and len(_nb.get(o, [])) >= 6:
        POLYV[n_new] = _nb[o]
ATOMS = [(e, p) for e, p in zip(at.get_chemical_symbols(), at.get_positions())]
BONDS = [(a, b) for a, b in bonds]
VIEW, UP = view, bvec
if __name__ == '__main__':
    from povrender import render
    render(ATOMS, BONDS, VIEW, UP, '/tmp/toc/tzpy.png', width=1800, poly={'Pb': {'I', 'N'}}, poly_col={'Pb': (0.55, 0.45, 0.70)}, poly_alpha=0.55)
