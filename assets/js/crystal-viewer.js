/* Interactive crystal viewers: one card per structure series, a full-size
   dialog view, and local .cif preview. Depends on window.STRUCTURE_SERIES. */
(() => {
  'use strict';

  const ELEMENT_STYLE = {
    Pb: { color: '#cbd5e1', r: 1.54, cov: 1.46 },
    Cu: { color: '#e5945c', r: 1.32, cov: 1.32 },
    I:  { color: '#c084fc', r: 1.45, cov: 1.39 },
    Br: { color: '#f87171', r: 1.32, cov: 1.20 },
    Cl: { color: '#4ade80', r: 1.18, cov: 1.02 },
    S:  { color: '#facc15', r: 1.15, cov: 1.05 },
    N:  { color: '#60a5fa', r: 0.92, cov: 0.71 },
    O:  { color: '#fb7185', r: 0.88, cov: 0.66 },
    C:  { color: '#94a3b8', r: 0.92, cov: 0.76 },
    H:  { color: '#e2e8f0', r: 0.56, cov: 0.31 }
  };
  const DEFAULT_VIEW = { rotX: 0.38, rotY: -0.58, zoom: 1.0 };
  const AXIS = 'rgba(226,232,240,0.30)';

  const toast = (msg) => (window.siteToast ? window.siteToast(msg) : console.log(msg));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function fracToCart(f, cell) {
    return [
      f[0] * cell[0][0] + f[1] * cell[1][0] + f[2] * cell[2][0],
      f[0] * cell[0][1] + f[1] * cell[1][1] + f[2] * cell[2][1],
      f[0] * cell[0][2] + f[1] * cell[1][2] + f[2] * cell[2][2]
    ];
  }

  function buildGeometry(variant, packingVec, packingMode, showH) {
    const rep = packingMode ? (packingVec || [2, 1, 1]) : [1, 1, 1];
    const atoms = [];
    for (let ix = 0; ix < rep[0]; ix++)
      for (let iy = 0; iy < rep[1]; iy++)
        for (let iz = 0; iz < rep[2]; iz++)
          for (const a of variant.atoms) {
            if (!showH && a[0] === 'H') continue;
            const p = fracToCart([a[1] + ix, a[2] + iy, a[3] + iz], variant.cell);
            atoms.push({ sym: a[0], x: p[0], y: p[1], z: p[2] });
          }

    let cx = 0, cy = 0, cz = 0;
    for (const a of atoms) { cx += a.x; cy += a.y; cz += a.z; }
    const n = Math.max(1, atoms.length);
    cx /= n; cy /= n; cz /= n;
    for (const a of atoms) { a.x -= cx; a.y -= cy; a.z -= cz; }

    const bonds = [];
    for (let i = 0; i < atoms.length; i++) {
      const ai = atoms[i];
      const ci = (ELEMENT_STYLE[ai.sym] || { cov: 0.9 }).cov;
      for (let j = i + 1; j < atoms.length; j++) {
        const aj = atoms[j];
        const dx = ai.x - aj.x, dy = ai.y - aj.y, dz = ai.z - aj.z;
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 > 11.4 || d2 < 0.25) continue;
        const d = Math.sqrt(d2);
        const cj = (ELEMENT_STYLE[aj.sym] || { cov: 0.9 }).cov;
        const isCuCu = ai.sym === 'Cu' && aj.sym === 'Cu' && d < 2.85;
        const isPbLig = ((ai.sym === 'Pb' && 'IBrClSON'.includes(aj.sym)) || (aj.sym === 'Pb' && 'IBrClSON'.includes(ai.sym))) && d < 3.32;
        const isCuLig = ((ai.sym === 'Cu' && 'IBrClSN'.includes(aj.sym)) || (aj.sym === 'Cu' && 'IBrClSN'.includes(ai.sym))) && d < 2.75;
        if (isCuCu) bonds.push({ i, j, dashed: true });
        else if (d <= (ci + cj) * 1.24 || isPbLig || isCuLig) bonds.push({ i, j, dashed: false });
      }
    }

    const corners = [[0,0,0],[1,0,0],[0,1,0],[0,0,1],[1,1,0],[1,0,1],[0,1,1],[1,1,1]].map((f) => {
      const p = fracToCart(f, variant.cell);
      return [p[0] - cx, p[1] - cy, p[2] - cz];
    });
    const edges = [
      [0,1,'#f87171'],[0,2,'#4ade80'],[0,3,'#93c5fd'],
      [1,4,AXIS],[1,5,AXIS],[2,4,AXIS],[2,6,AXIS],[3,5,AXIS],[3,6,AXIS],[4,7,AXIS],[5,7,AXIS],[6,7,AXIS]
    ];
    let maxR = 1;
    for (const a of atoms) { const r = Math.hypot(a.x, a.y, a.z); if (r > maxR) maxR = r; }
    return { atoms, bonds, corners, edges, maxR };
  }

  function createViewer(canvas, series, initialState) {
    const state = Object.assign({
      variantKey: series.defaultVariant, style: 'ball-stick', packing: false,
      showH: false, showCell: true, ...DEFAULT_VIEW
    }, initialState || {});

    let geom = buildGeometry(series.variants[state.variantKey], series.packing, state.packing, state.showH);
    let dragging = false, lastX = 0, lastY = 0, raf = 0;

    function rotate(x, y, z) {
      const cy = Math.cos(state.rotY), sy = Math.sin(state.rotY);
      const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
      const cx = Math.cos(state.rotX), sx = Math.sin(state.rotX);
      return [x1, y * cx - z1 * sx, y * sx + z1 * cx];
    }

    function draw() {
      raf = 0;
      const rect = canvas.getBoundingClientRect();
      if (rect.width < 10 || rect.height < 10) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.round(rect.width * dpr), h = Math.round(rect.height * dpr);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      const ctx = canvas.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      const baseScale = (Math.min(W, H) * 0.43 / geom.maxR) * state.zoom;
      const proj = (pt) => {
        const r = rotate(pt[0], pt[1], pt[2]);
        const s = 1 / (1 - r[2] * 0.015);
        return { x: W / 2 + r[0] * baseScale * s, y: H / 2 - r[1] * baseScale * s, z: r[2], s };
      };

      if (state.showCell) {
        const pc = geom.corners.map(proj);
        for (const [u, v, col] of geom.edges) {
          const axis = col !== AXIS;
          ctx.beginPath(); ctx.moveTo(pc[u].x, pc[u].y); ctx.lineTo(pc[v].x, pc[v].y);
          ctx.strokeStyle = col; ctx.lineWidth = axis ? 1.4 : 0.9;
          ctx.setLineDash(axis ? [] : [3, 4]); ctx.stroke();
        }
        ctx.setLineDash([]);
      }

      // depth range for fog
      let zMin = Infinity, zMax = -Infinity;
      const pAtoms = geom.atoms.map((a) => {
        const p = proj([a.x, a.y, a.z]);
        if (p.z < zMin) zMin = p.z; if (p.z > zMax) zMax = p.z;
        const st = ELEMENT_STYLE[a.sym] || { color: '#cbd5e1', r: 0.9 };
        return { color: st.color, rBase: st.r, ...p };
      });
      const zSpan = Math.max(1e-3, zMax - zMin);
      const fog = (z) => 0.55 + 0.45 * ((z - zMin) / zSpan);

      const items = [];
      if (state.style !== 'space')
        for (const b of geom.bonds) {
          const a1 = pAtoms[b.i], a2 = pAtoms[b.j];
          items.push({ bond: true, z: (a1.z + a2.z) * 0.5, a1, a2, dashed: b.dashed });
        }
      if (state.style !== 'wire') for (const a of pAtoms) items.push({ bond: false, z: a.z, a });
      items.sort((u, v) => u.z - v.z);

      ctx.lineCap = 'round';
      for (const it of items) {
        ctx.globalAlpha = fog(it.z);
        if (it.bond) {
          const { a1, a2, dashed } = it;
          const mx = (a1.x + a2.x) * 0.5, my = (a1.y + a2.y) * 0.5;
          const lw = state.style === 'wire' ? 1.2 : (state.style === 'stick' ? Math.max(1.9, baseScale * 0.18 * a1.s) : Math.max(1.5, baseScale * 0.12 * a1.s));
          if (dashed) {
            ctx.beginPath(); ctx.moveTo(a1.x, a1.y); ctx.lineTo(a2.x, a2.y);
            ctx.strokeStyle = '#e3a882'; ctx.lineWidth = Math.max(1.2, lw * 0.75);
            ctx.setLineDash([4, 4]); ctx.stroke(); ctx.setLineDash([]);
          } else {
            ctx.beginPath(); ctx.moveTo(a1.x, a1.y); ctx.lineTo(mx, my); ctx.strokeStyle = a1.color; ctx.lineWidth = lw; ctx.stroke();
            ctx.beginPath(); ctx.moveTo(mx, my); ctx.lineTo(a2.x, a2.y); ctx.strokeStyle = a2.color; ctx.lineWidth = lw; ctx.stroke();
          }
        } else {
          const a = it.a;
          const mult = state.style === 'space' ? 0.9 : (state.style === 'stick' ? 0.16 : 0.33);
          const rad = Math.max(1.8, a.rBase * baseScale * mult * a.s);
          const g = ctx.createRadialGradient(a.x - rad * 0.32, a.y - rad * 0.32, rad * 0.08, a.x, a.y, rad);
          g.addColorStop(0, '#f8fafc'); g.addColorStop(0.34, a.color); g.addColorStop(1, '#0a1022');
          ctx.beginPath(); ctx.arc(a.x, a.y, rad, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
    }

    const render = () => { if (!raf) raf = requestAnimationFrame(draw); };
    const rebuild = () => {
      geom = buildGeometry(series.variants[state.variantKey], series.packing, state.packing, state.showH);
      render();
    };

    canvas.addEventListener('pointerdown', (e) => {
      dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      state.rotY += (e.clientX - lastX) * 0.011; state.rotX += (e.clientY - lastY) * 0.011;
      lastX = e.clientX; lastY = e.clientY; render();
    });
    const stop = () => { dragging = false; };
    canvas.addEventListener('pointerup', stop);
    canvas.addEventListener('pointercancel', stop);
    canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      state.zoom = Math.min(2.8, Math.max(0.45, state.zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
      render();
    }, { passive: false });
    canvas.addEventListener('dblclick', () => { Object.assign(state, DEFAULT_VIEW); render(); });

    const ro = new ResizeObserver(render);
    ro.observe(canvas);
    render();
    return { state, render, rebuild, destroy: () => { ro.disconnect(); if (raf) cancelAnimationFrame(raf); } };
  }

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function pill(label, on) {
    const b = el('button', 'pill' + (on ? ' is-on' : ''), label);
    b.type = 'button';
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    return b;
  }
  function setOn(b, on) { b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); }

  function buildControls(container, series, viewer, compact) {
    container.innerHTML = '';
    const left = el('div', 'ctrl-group'), right = el('div', 'ctrl-group');

    const pack = pill(viewer.state.packing ? series.packingLabel : 'Cell 1×1', viewer.state.packing);
    pack.title = 'Toggle supercell packing';
    pack.addEventListener('click', () => {
      viewer.state.packing = !viewer.state.packing;
      pack.textContent = viewer.state.packing ? series.packingLabel : 'Cell 1×1';
      setOn(pack, viewer.state.packing);
      viewer.rebuild();
    });
    left.appendChild(pack);

    const styles = compact
      ? [['ball-stick', 'Ball'], ['stick', 'Stick'], ['space', 'VDW']]
      : [['ball-stick', 'Ball & stick'], ['stick', 'Stick'], ['space', 'Space-filling'], ['wire', 'Wireframe']];
    const btns = styles.map(([key, label]) => {
      const b = pill(label, viewer.state.style === key);
      b.addEventListener('click', () => {
        viewer.state.style = key;
        btns.forEach((x) => setOn(x, x === b));
        viewer.render();
      });
      left.appendChild(b);
      return b;
    });

    if (!compact && series.hasH) {
      const h = pill('H', viewer.state.showH);
      h.title = 'Show hydrogen atoms';
      h.addEventListener('click', () => { viewer.state.showH = !viewer.state.showH; setOn(h, viewer.state.showH); viewer.rebuild(); });
      right.appendChild(h);
    }
    const box = pill('Box', viewer.state.showCell);
    box.title = 'Show unit cell';
    box.addEventListener('click', () => { viewer.state.showCell = !viewer.state.showCell; setOn(box, viewer.state.showCell); viewer.render(); });
    right.appendChild(box);

    container.append(left, right);
  }

  function buildHalides(container, series, viewer, subEl) {
    container.innerHTML = '';
    const keys = Object.keys(series.variants);
    if (keys.length <= 1) return;
    container.setAttribute('role', 'group');
    container.setAttribute('aria-label', 'Halide');
    const btns = keys.map((k) => {
      const b = el('button', 'halide' + (viewer.state.variantKey === k ? ' is-on' : ''), series.variants[k].label);
      b.type = 'button';
      b.setAttribute('aria-pressed', viewer.state.variantKey === k ? 'true' : 'false');
      b.addEventListener('click', () => {
        viewer.state.variantKey = k;
        btns.forEach((x) => { x.classList.toggle('is-on', x === b); x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        if (subEl) subEl.textContent = series.variants[k].subtitle;
        viewer.rebuild();
      });
      container.appendChild(b);
      return b;
    });
  }

  function parseCIF(text, fileName) {
    const num = (k) => { const m = text.match(new RegExp('^' + k + '\\s+([\\d.\\-]+)', 'm')); return m ? parseFloat(m[1]) : null; };
    const a = num('_cell_length_a'), b = num('_cell_length_b'), c = num('_cell_length_c');
    const al = (num('_cell_angle_alpha') || 90) * Math.PI / 180;
    const be = (num('_cell_angle_beta') || 90) * Math.PI / 180;
    const ga = (num('_cell_angle_gamma') || 90) * Math.PI / 180;
    if (!a || !b || !c) return null;
    const va = [a, 0, 0], vb = [b * Math.cos(ga), b * Math.sin(ga), 0];
    const cx = c * Math.cos(be), cy = c * (Math.cos(al) - Math.cos(be) * Math.cos(ga)) / Math.sin(ga);
    const cz = Math.sqrt(Math.max(0, c * c - cx * cx - cy * cy));
    // find the loop_ block that carries fractional atom-site coordinates
    const all = text.split(/\r?\n/).map((l) => l.trim());
    let cols = [], rows = [];
    for (let i = 0; i < all.length; i++) {
      if (all[i].toLowerCase() !== 'loop_') continue;
      const c = [], r = [];
      let j = i + 1;
      while (j < all.length && all[j].startsWith('_')) c.push(all[j++].split(/\s+/)[0]);
      while (j < all.length && all[j] && !all[j].startsWith('_') && all[j].toLowerCase() !== 'loop_' && !all[j].startsWith('#')) r.push(all[j++]);
      if (c.includes('_atom_site_fract_x')) { cols = c; rows = r; break; }
    }
    if (!cols.length) return null;
    const iSym = cols.indexOf('_atom_site_type_symbol'), iLab = cols.indexOf('_atom_site_label');
    const iX = cols.indexOf('_atom_site_fract_x'), iY = cols.indexOf('_atom_site_fract_y'), iZ = cols.indexOf('_atom_site_fract_z');
    if (iX < 0 || iY < 0 || iZ < 0) return null;
    const atoms = []; let hasH = false;
    for (const row of rows) {
      const p = row.split(/\s+/);
      if (p.length < cols.length) continue;
      const sym = (iSym >= 0 ? p[iSym] : p[iLab]).replace(/[^A-Za-z]/g, '').slice(0, 2);
      if (sym === 'H') hasH = true;
      const f = [p[iX], p[iY], p[iZ]].map((v) => parseFloat(v.replace(/\(.*\)/, '')));
      if (f.every((v) => !Number.isNaN(v))) atoms.push([sym, f[0], f[1], f[2]]);
    }
    if (!atoms.length) return null;
    return {
      id: 'custom-' + Date.now(), title: fileName.replace(/\.cif$/i, ''), tag: 'Local CIF', badge: `${atoms.length} sites`,
      packing: [2, 1, 1], packingLabel: '2×1×1', hasH,
      caption: 'Loaded locally in your browser; nothing is uploaded. Drag to rotate, scroll to zoom.', defaultVariant: 'CIF',
      variants: { CIF: { label: 'CIF', subtitle: `a=${a.toFixed(2)}, b=${b.toFixed(2)}, c=${c.toFixed(2)} Å`, cell: [va, vb, [cx, cy, cz]], atoms } }
    };
  }

  // ---------------------------------------------------------------- dialog
  const dlg = document.getElementById('struct-dialog');
  let dlgViewer = null;

  function openDialog(series, sourceState) {
    if (!dlg) return;
    const sub = document.getElementById('struct-dlg-sub');
    document.getElementById('struct-dlg-title').textContent = series.title;
    sub.textContent = series.variants[sourceState.variantKey].subtitle;
    if (dlgViewer) dlgViewer.destroy();
    dlg.showModal();
    dlgViewer = createViewer(document.getElementById('struct-dlg-canvas'), series, { ...sourceState });
    buildHalides(document.getElementById('struct-dlg-halides'), series, dlgViewer, sub);
    buildControls(document.getElementById('struct-dlg-controls'), series, dlgViewer, false);
  }
  if (dlg) dlg.addEventListener('close', () => { if (dlgViewer) { dlgViewer.destroy(); dlgViewer = null; } });

  // ---------------------------------------------------------------- cards
  const grid = document.getElementById('structures-grid');
  const EXPAND = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M9.5 2.5h4v4M6.5 13.5h-4v-4M13.5 2.5 9 7M2.5 13.5 7 9"/></svg>';

  function addCard(series) {
    const card = el('article', 'crystal');
    card.innerHTML = `
      <div class="crystal__head">
        <div style="min-width:0">
          <h3 class="crystal__title">${esc(series.title)}</h3>
          <p class="crystal__sub">${esc(series.variants[series.defaultVariant].subtitle)}</p>
        </div>
        <div class="crystal__tools">
          <div class="ctrl-group"></div>
          <button type="button" class="icon-btn" aria-label="Open ${esc(series.title)} in a larger 3D viewer" title="Larger view">${EXPAND}</button>
        </div>
      </div>
      <div class="crystal__view"><canvas aria-label="Interactive 3D view of ${esc(series.title)}. Drag to rotate, scroll to zoom."></canvas></div>
      <div class="crystal__controls"></div>
      <p class="crystal__caption">${esc(series.caption)}</p>`;
    grid.appendChild(card);
    const viewer = createViewer(card.querySelector('canvas'), series);
    buildHalides(card.querySelector('.crystal__tools .ctrl-group'), series, viewer, card.querySelector('.crystal__sub'));
    buildControls(card.querySelector('.crystal__controls'), series, viewer, true);
    card.querySelector('.icon-btn').addEventListener('click', () => openDialog(series, viewer.state));
    return card;
  }

  if (grid && Array.isArray(window.STRUCTURE_SERIES)) window.STRUCTURE_SERIES.forEach(addCard);

  const input = document.getElementById('cif-upload-input');
  if (input) input.addEventListener('change', (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const parsed = parseCIF(String(reader.result || ''), file.name);
      if (!parsed) { toast('Could not parse fractional coordinates from this CIF.'); return; }
      const card = addCard(parsed);
      card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      toast(`Added ${parsed.title} to Crystal Structures`);
    };
    reader.readAsText(file);
    e.target.value = '';
  });
})();
