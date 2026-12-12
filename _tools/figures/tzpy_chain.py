"""One edge-sharing PbX4N2 chain (4 Pb) of TzPy-PbX2 (X = Cl, Br, I) from the SCXRD cells in structures.json.
Returns atoms, bonds, polyhedron vertices, a common view (perpendicular to b and to the Pb-N axis) and the
projected Pb positions in Angstrom, so the three halides can be shown at one scale."""
import json, os
import numpy as np
from ase import Atoms
from ase.neighborlist import neighbor_list

HERE = os.path.dirname(os.path.abspath(__file__))
S = {s['id']: s for s in json.load(open(os.path.join(HERE, 'structures.json')))}
CUT = {'Cl': 3.3, 'Br': 3.45, 'I': 3.7}


def chain(X, npb=4):
    v = S['tzpy']['variants'][X]
    cell = np.array(v['cell'])
    at = Atoms([a[0] for a in v['atoms']], scaled_positions=np.array([a[1:4] for a in v['atoms']], float) % 1.0,
               cell=cell, pbc=True).repeat((3, 7, 3))
    at.pbc = False
    sym = np.array(at.get_chemical_symbols()); pos = at.get_positions()
    i, j, d = neighbor_list('ijd', at, 3.8)
    nb = {}
    for a, b, dd in zip(i, j, d):
        if sym[a] == 'Pb' and ((sym[b] == X and dd < CUT[X]) or (sym[b] == 'N' and dd < 2.95)):
            nb.setdefault(a, []).append(b)
    bvec = cell[1] / np.linalg.norm(cell[1])
    c0 = pos.mean(0)
    pbs = [p for p in nb if len(nb[p]) == 6]
    p0 = min(pbs, key=lambda p: np.linalg.norm(pos[p] - c0))
    line = [p for p in pbs if np.linalg.norm(np.cross(pos[p] - pos[p0], bvec)) < 0.3]
    line.sort(key=lambda p: (pos[p] - pos[p0]) @ bvec)
    k0 = line.index(p0)
    sel = line[max(0, k0 - npb // 2): max(0, k0 - npb // 2) + npb]
    Ns = [n for n in nb[p0] if sym[n] == 'N']
    axis = pos[Ns[0]] - pos[Ns[1]]
    axis -= (axis @ bvec) * bvec; axis /= np.linalg.norm(axis)
    view = np.cross(bvec, axis); view /= np.linalg.norm(view)
    keep = list(sel) + sorted({n for p in sel for n in nb[p]})
    rem = {o: k for k, o in enumerate(keep)}
    atoms = [(sym[o], pos[o]) for o in keep]
    bonds = [(rem[p], rem[n]) for p in sel for n in nb[p]]
    polyv = {rem[p]: [pos[n] for n in nb[p]] for p in sel}
    return atoms, bonds, polyv, view, bvec, axis


if __name__ == '__main__':
    for X in ('Cl', 'Br', 'I'):
        atoms, bonds, pv, view, up, ax = chain(X)
        P = np.array([a[1] for a in atoms if a[0] == 'Pb'])
        print(X, len(atoms), np.round(np.linalg.norm(np.diff(P, axis=0), axis=1), 3))
