"""RDKit 2D depictions in journal style (black bonds, CPK heteroatoms, optional soft highlight)."""
from rdkit import Chem
from rdkit.Chem import rdDepictor, AllChem
from rdkit.Chem.Draw import rdMolDraw2D
from PIL import Image
import io

rdDepictor.SetPreferCoordGen(True)


def draw(smiles, out, size=(900, 600), highlight=None, hcolor=(1.0, 0.85, 0.6), bond_w=3.2, font=30,
         rotate=0, legend='', coordgen=True, bonds_only=True, spread=None, template=None, labels=None):
    m = Chem.MolFromSmiles(smiles)
    assert m is not None, smiles
    for i, t in (labels or {}).items(): m.GetAtomWithIdx(i).SetProp('atomLabel', t)
    rdDepictor.SetPreferCoordGen(coordgen)
    rdDepictor.Compute2DCoords(m)
    if template:
        t = Chem.MolFromSmiles(template[0]); rdDepictor.SetPreferCoordGen(template[1]); rdDepictor.Compute2DCoords(t)
        core = Chem.MolFromSmarts(template[2]); tm = t.GetSubstructMatch(core); mm = m.GetSubstructMatch(core)
        rdDepictor.GenerateDepictionMatching2DStructure(m, t, atomMap=list(zip(mm, tm)))
    if spread:
        # keep the layout, reflect substituted rings about their ipso-para axis (chemically equivalent)
        # and pick the arrangement with the largest smallest non-bonded contact over all atoms
        import numpy as np, itertools
        conf = m.GetConformer(); P0 = conf.GetPositions()[:, :2]
        marks = sorted({a for sm in spread for mt in m.GetSubstructMatches(Chem.MolFromSmarts(sm)) for a in mt})
        flips = []
        for ring in m.GetRingInfo().AtomRings():
            sub = [x for x in marks if any(n.GetIdx() in ring for n in m.GetAtomWithIdx(x).GetNeighbors())]
            if len(ring) != 6 or not sub: continue
            ipso = [r for r in ring if any(n.GetIdx() not in ring and n.GetIdx() not in sub for n in m.GetAtomWithIdx(r).GetNeighbors())]
            if len(ipso) != 1: continue
            k = ring.index(ipso[0]); flips.append((list(ring) + sub, ipso[0], ring[(k + 3) % 6]))
        def apply(P, sel):
            Q = P.copy()
            for on, (grp, i0, i1) in zip(sel, flips):
                if not on: continue
                o = Q[i0]; d = Q[i1] - o; d /= np.linalg.norm(d)
                for g in grp:
                    v = Q[g] - o; Q[g] = o + 2 * (v @ d) * d - v
            return Q
        dm = Chem.GetDistanceMatrix(m)
        far = np.argwhere(np.triu(dm >= 3))
        def score(Q):
            return float(np.min(np.linalg.norm(Q[far[:, 0]] - Q[far[:, 1]], axis=1)))
        allc = [(score(apply(P0, sel)), sel) for sel in itertools.product([0, 1], repeat=len(flips))]
        bestQ = apply(P0, max(allc)[1])
        def swing(Q, grp, i0, ang):
            piv = [n.GetIdx() for n in m.GetAtomWithIdx(i0).GetNeighbors() if n.GetIdx() not in grp][0]
            c, s_ = np.cos(ang), np.sin(ang); Rm = np.array([[c, -s_], [s_, c]]); Q = Q.copy()
            for g in grp: Q[g] = Q[piv] + Rm @ (Q[g] - Q[piv])
            return Q
        for _ in range(5):
            for grp, i0, i1 in flips:
                opts = [swing(apply(bestQ, [1 if f[1] == i0 else 0 for f in flips]) if fl else bestQ, grp, i0, np.deg2rad(a))
                        for fl in (0, 1) for a in (-20, -12, -6, 0, 6, 12, 20)]
                bestQ = max(opts, key=score)
        for i, q in enumerate(bestQ): conf.SetAtomPosition(i, (float(q[0]), float(q[1]), 0.0))
    if rotate:
        from rdkit.Chem import rdMolTransforms
        import numpy as np
        conf = m.GetConformer()
        th = np.deg2rad(rotate); R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        for i in range(m.GetNumAtoms()):
            p = conf.GetAtomPosition(i); x, y = R @ [p.x, p.y]
            conf.SetAtomPosition(i, (x, y, 0))
    hats, hbds = [], []
    if highlight:
        for sm in highlight:
            for match in m.GetSubstructMatches(Chem.MolFromSmarts(sm)):
                hats += list(match)
        hats = sorted(set(hats))
        hbds = [b.GetIdx() for b in m.GetBonds() if b.GetBeginAtomIdx() in hats and b.GetEndAtomIdx() in hats]
        if bonds_only: hats = []
    d = rdMolDraw2D.MolDraw2DCairo(*size)
    o = d.drawOptions()
    o.bondLineWidth = bond_w
    o.minFontSize = font; o.maxFontSize = font
    o.fixedFontSize = font
    o.padding = 0.06
    o.additionalAtomLabelPadding = 0.12
    o.useBWAtomPalette() if False else None
    o.setHighlightColour(hcolor)
    o.highlightRadius = 0.45
    o.fillHighlights = True
    o.continuousHighlight = True
    o.legendFontSize = font
    o.fontFile = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
    o.clearBackground = True
    d.DrawMolecule(m, highlightAtoms=hats, highlightBonds=hbds,
                   highlightAtomColors={a: hcolor for a in hats}, highlightBondColors={b: hcolor for b in hbds}, legend=legend)
    d.FinishDrawing()
    im = Image.open(io.BytesIO(d.GetDrawingText())).convert('RGB')
    im.save(out)
    return Chem.MolToSmiles(m), im
