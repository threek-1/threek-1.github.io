"""Ray-traced TzPy-PbI2 structure (ASE + POV-Ray) from the SCXRD cell in structures.json.

Shows two edge-sharing [PbI2]n chains (vertical, along b) bridged by one sheet of TzPy ligands,
viewed perpendicular to both the chain axis and the ligand long axis. Only complete ligands are kept,
and only I atoms bonded to a kept Pb. H atoms are not in the data set.
Run: python3 _tools/figures/render_tzpy.py   (needs ase, networkx, povray)
"""
import json, os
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

col = {'Pb': (0.33, 0.37, 0.43), 'I': (0.50, 0.27, 0.66), 'N': (0.20, 0.36, 0.90),
       'C': (0.45, 0.45, 0.45), 'S': (0.93, 0.74, 0.16)}
rad = {'Pb': 0.60, 'I': 0.56, 'N': 0.27, 'C': 0.25, 'S': 0.36}
s2 = at.get_chemical_symbols()
R = np.array([axis, bvec, view])
at.positions = (at.positions - at.positions.mean(0)) @ R.T
at.set_cell(np.zeros((3, 3)))
os.makedirs('/tmp/prev/pov', exist_ok=True)
cwd = os.getcwd(); os.chdir('/tmp/prev/pov')
r = write('tzpy_i.pov', at, format='pov', rotation='0x', radii=[rad[s] for s in s2], colors=[col[s] for s in s2],
          povray_settings=dict(canvas_width=1800, celllinewidth=0, background='White', camera_type='orthographic',
                               textures=['jmol'] * len(at), bondatoms=[(a, b, (0, 0, 0)) for a, b in bonds],
                               bondlinewidth=0.15, area_light=[(2., 3., 40.), 'White', .7, .7, 3, 3]))
r.render()
os.chdir(cwd)
im0 = Image.open('/tmp/prev/pov/tzpy_i.png').convert('RGBA')
im = Image.new('RGB', im0.size, 'white'); im.paste(im0, mask=im0.split()[3])
bb = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox()
im = im.crop((max(bb[0] - 40, 0), max(bb[1] - 40, 0), min(bb[2] + 40, im.width), min(bb[3] + 40, im.height)))
im.save('/tmp/prev/pov/tzpy_crop.png')

# compose a single-column (89 mm) panel with element key and chain-axis arrow
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans'], 'font.size': 6.5})
MM = 1 / 25.4
w, h = im.size
fig = plt.figure(figsize=(89 * MM, 89 * MM * (h / w) * 0.86 + 10 * MM))
ax = fig.add_axes([0.04, 0.1, 0.84, 0.88]); ax.imshow(im); ax.axis('off')
leg = fig.add_axes([0.0, 0.0, 1, 0.08]); leg.axis('off'); leg.set_xlim(0, 1); leg.set_ylim(0, 1)
for k, (el, c) in enumerate([('Pb', col['Pb']), ('I', col['I']), ('S', col['S']), ('N', col['N']), ('C', col['C'])]):
    x = 0.2 + k * 0.13
    leg.scatter([x], [0.5], s=40, color=c, edgecolors='none'); leg.text(x + 0.03, 0.5, el, va='center', fontsize=8.5)
arr = fig.add_axes([0.89, 0.42, 0.1, 0.2]); arr.axis('off'); arr.set_xlim(0, 1); arr.set_ylim(0, 1)
arr.annotate('', xy=(0.3, 1.0), xytext=(0.3, 0.0), arrowprops=dict(arrowstyle='-|>', lw=0.7, color='black', mutation_scale=6))
arr.text(0.5, 0.5, 'b', fontsize=9, style='italic', va='center')
fig.savefig(os.path.join(OUT, 'tzpy_i_render.png'), dpi=450, facecolor='white')
fig.savefig('/tmp/prev/tzpy_panel.png', dpi=200, facecolor='white')
print(im.size, len(at), len(bonds), len(keepL), 'ligands', chainx)
