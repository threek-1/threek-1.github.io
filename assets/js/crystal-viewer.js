/* Interactive crystal viewers.
   - expands symmetry (asymmetric unit + symops) to the full cell
   - completes coordination shells and organic ligands across cell edges,
     so nothing is drawn as a broken fragment
   - opens on an automatic best view (principal axes), with a slow swing
   - draws pre-shaded atom sprites and cylinder-style bonds, fogged by depth
   Depends on window.STRUCTURE_SERIES. */
(() => {
  'use strict';

  const ELEMENTS = {
    Pb: { color: '#a3adc2', r: 1.54, cov: 1.46, metal: true },
    Cu: { color: '#dc8a52', r: 1.32, cov: 1.32, metal: true },
    Na: { color: '#c3a2ea', r: 1.40, cov: 1.55, metal: true },
    I:  { color: '#9061cf', r: 1.45, cov: 1.39 },
    Br: { color: '#c0583f', r: 1.32, cov: 1.20 },
    Cl: { color: '#5cc07c', r: 1.18, cov: 1.02 },
    S:  { color: '#e7c64a', r: 1.15, cov: 1.05 },
    N:  { color: '#5584e6', r: 0.92, cov: 0.71 },
    O:  { color: '#e3584d', r: 0.88, cov: 0.66 },
    C:  { color: '#838c9e', r: 0.92, cov: 0.76 },
    H:  { color: '#e9ebf0', r: 0.56, cov: 0.31 }
  };
  const FALLBACK = { color: '#b9c0cc', r: 1.0, cov: 0.9 };
  const ORGANIC = new Set(['C', 'H', 'N', 'O', 'S']);
  const el = (s) => ELEMENTS[s] || FALLBACK;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const toast = (msg) => (window.siteToast ? window.siteToast(msg) : console.log(msg));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // ---------------------------------------------------------------- color utils
  function rgb(hex) {
    const h = hex.replace('#', '');
    const n = parseInt(h.length === 3 ? h.replace(/./g, '$&$&') : h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function parseColor(str) {
    str = (str || '').trim();
    if (str.startsWith('#')) return rgb(str);
    const m = str.match(/[\d.]+/g);
    return m ? m.slice(0, 3).map(Number) : [10, 16, 36];
  }
  const mix = (a, b, t) => [0, 1, 2].map((i) => Math.round(a[i] + (b[i] - a[i]) * t));
  const css = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;

  // ---------------------------------------------------------------- symmetry
  function parseOp(op) {
    // 'x+1/2, -y, z' -> rows of [cx, cy, cz, t]
    return op.toLowerCase().replace(/\s+/g, '').split(',').map((term) => {
      const row = [0, 0, 0, 0];
      const re = /([+-]?)(\d*\.?\d*(?:\/\d+)?)\*?([xyz]?)/g;
      let m;
      while ((m = re.exec(term)) && m[0] !== '') {
        const sign = m[1] === '-' ? -1 : 1;
        let num = 1;
        if (m[2]) num = m[2].includes('/') ? m[2].split('/').reduce((p, q) => Number(p) / Number(q)) : Number(m[2]);
        if (m[3]) row['xyz'.indexOf(m[3])] += sign * num;
        else row[3] += sign * num;
      }
      return row;
    });
  }
  const wrap = (v) => { v -= Math.floor(v); return v > 0.9999 ? 0 : v; };

  function fullCell(variant) {
    const base = variant.atoms.map((a) => [a[0], wrap(a[1]), wrap(a[2]), wrap(a[3])]);
    if (!variant.symops || !variant.symops.length) return base;
    const ops = variant.symops.map(parseOp);
    const out = [], seen = new Set();
    const q = (v) => Math.round(v * 250) % 250;
    for (const a of variant.atoms) {
      for (const R of ops) {
        const f = R.map((r) => wrap(r[0] * a[1] + r[1] * a[2] + r[2] * a[3] + r[3]));
        const k = `${a[0]}|${q(f[0])}|${q(f[1])}|${q(f[2])}`;
        if (seen.has(k)) continue;
        seen.add(k);
        out.push([a[0], f[0], f[1], f[2]]);
      }
    }
    return out;
  }

  const toCart = (f, c) => [
    f[0] * c[0][0] + f[1] * c[1][0] + f[2] * c[2][0],
    f[0] * c[0][1] + f[1] * c[1][1] + f[2] * c[2][1],
    f[0] * c[0][2] + f[1] * c[1][2] + f[2] * c[2][2]
  ];

  function bondKind(sa, sb, d) {
    const A = el(sa), B = el(sb);
    if (A.metal && B.metal) return sa === 'Cu' && sb === 'Cu' && d < 2.85 ? 2 : 0; // 2 = dashed cuprophilic
    if (sa === 'H' && sb === 'H') return 0;
    if ((sa === 'Pb' || sb === 'Pb') && d < 3.32) return 1;
    if ((sa === 'Cu' || sb === 'Cu') && d < 2.75) return 1;
    return d <= (A.cov + B.cov) * 1.2 ? 1 : 0;
  }

  // ---------------------------------------------------------------- geometry
  function buildModel(variant, extent, showH) {
    const cell = variant.cell;
    const atomsF = fullCell(variant).filter((a) => showH || a[0] !== 'H');
    const EPS = 0.015;
    // candidate images over a padded box
    const cand = [];
    const lo = [-1, -1, -1], hi = [extent[0], extent[1], extent[2]];
    for (let i = lo[0]; i <= hi[0]; i++)
      for (let j = lo[1]; j <= hi[1]; j++)
        for (let k = lo[2]; k <= hi[2]; k++)
          for (const a of atomsF) {
            const f = [a[1] + i, a[2] + j, a[3] + k];
            if (f[0] < -0.6 || f[1] < -0.6 || f[2] < -0.6 || f[0] > extent[0] + 0.6 || f[1] > extent[1] + 0.6 || f[2] > extent[2] + 0.6) continue;
            const core = f[0] >= -EPS && f[1] >= -EPS && f[2] >= -EPS && f[0] <= extent[0] + EPS && f[1] <= extent[1] + EPS && f[2] <= extent[2] + EPS;
            const p = toCart(f, cell);
            cand.push({ sym: a[0], x: p[0], y: p[1], z: p[2], core });
          }

    // spatial hash
    const G = 3.4, grid = new Map();
    const key = (x, y, z) => `${Math.floor(x / G)},${Math.floor(y / G)},${Math.floor(z / G)}`;
    cand.forEach((a, idx) => { const k = key(a.x, a.y, a.z); (grid.get(k) || grid.set(k, []).get(k)).push(idx); });
    const neighbours = (idx) => {
      const a = cand[idx], out = [];
      const gx = Math.floor(a.x / G), gy = Math.floor(a.y / G), gz = Math.floor(a.z / G);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) {
        const list = grid.get(`${gx + dx},${gy + dy},${gz + dz}`);
        if (!list) continue;
        for (const j of list) {
          if (j === idx) continue;
          const b = cand[j];
          const d = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
          if (d < 0.5 || d > 3.4) continue;
          const kind = bondKind(a.sym, b.sym, d);
          if (kind) out.push([j, kind]);
        }
      }
      return out;
    };

    // keep core atoms, their first coordination shell, then finish ligands
    const keep = new Set();
    cand.forEach((a, i) => { if (a.core) keep.add(i); });
    let frontier = [];
    for (const i of keep) for (const [j, kind] of neighbours(i)) if (kind === 1 && !keep.has(j)) { keep.add(j); frontier.push(j); }
    for (let round = 0; round < 8 && frontier.length; round++) {
      const next = [];
      for (const i of frontier) {
        if (!ORGANIC.has(cand[i].sym)) continue;
        for (const [j, kind] of neighbours(i))
          if (kind === 1 && !keep.has(j) && ORGANIC.has(cand[j].sym)) { keep.add(j); next.push(j); }
      }
      frontier = next;
    }

    const idxMap = new Map(), atoms = [];
    for (const i of keep) { idxMap.set(i, atoms.length); atoms.push(cand[i]); }
    const bonds = [];
    for (const i of keep)
      for (const [j, kind] of neighbours(i))
        if (j > i && keep.has(j)) bonds.push({ i: idxMap.get(i), j: idxMap.get(j), dashed: kind === 2 });

    // centre on the bounding box
    let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
    for (const a of atoms) { const p = [a.x, a.y, a.z]; for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], p[k]); mx[k] = Math.max(mx[k], p[k]); } }
    const c = mn.map((v, k) => (v + mx[k]) / 2);
    for (const a of atoms) { a.x -= c[0]; a.y -= c[1]; a.z -= c[2]; }

    const corners = [[0,0,0],[1,0,0],[0,1,0],[0,0,1],[1,1,0],[1,0,1],[0,1,1],[1,1,1]].map((f) => {
      const p = toCart(f, cell);
      return [p[0] - c[0], p[1] - c[1], p[2] - c[2]];
    });
    return { atoms, bonds, corners };
  }

  // principal axes: largest spread -> screen x, smallest -> depth
  function principalFrame(atoms) {
    const pts = atoms.filter((a) => a.sym !== 'H');
    const n = Math.max(1, pts.length);
    let m = [0, 0, 0];
    for (const a of pts) { m[0] += a.x; m[1] += a.y; m[2] += a.z; }
    m = m.map((v) => v / n);
    const C = [[0,0,0],[0,0,0],[0,0,0]];
    for (const a of pts) {
      const d = [a.x - m[0], a.y - m[1], a.z - m[2]];
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) C[i][j] += d[i] * d[j];
    }
    // Jacobi eigen-decomposition (3x3 symmetric)
    const V = [[1,0,0],[0,1,0],[0,0,1]], A = C.map((r) => r.slice());
    for (let sweep = 0; sweep < 24; sweep++) {
      let p = 0, q = 1;
      if (Math.abs(A[0][2]) > Math.abs(A[p][q])) { p = 0; q = 2; }
      if (Math.abs(A[1][2]) > Math.abs(A[p][q])) { p = 1; q = 2; }
      if (Math.abs(A[p][q]) < 1e-9) break;
      const th = 0.5 * Math.atan2(2 * A[p][q], A[q][q] - A[p][p]);
      const c = Math.cos(th), s = Math.sin(th);
      for (let k = 0; k < 3; k++) {
        const akp = A[k][p], akq = A[k][q];
        A[k][p] = c * akp - s * akq; A[k][q] = s * akp + c * akq;
      }
      for (let k = 0; k < 3; k++) {
        const apk = A[p][k], aqk = A[q][k];
        A[p][k] = c * apk - s * aqk; A[q][k] = s * apk + c * aqk;
      }
      for (let k = 0; k < 3; k++) {
        const vkp = V[k][p], vkq = V[k][q];
        V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq;
      }
    }
    const order = [0, 1, 2].sort((i, j) => A[j][j] - A[i][i]);
    const ex = order.map((o) => [V[0][o], V[1][o], V[2][o]]);
    // right-handed
    const cr = [ex[0][1]*ex[1][2]-ex[0][2]*ex[1][1], ex[0][2]*ex[1][0]-ex[0][0]*ex[1][2], ex[0][0]*ex[1][1]-ex[0][1]*ex[1][0]];
    if (cr[0]*ex[2][0] + cr[1]*ex[2][1] + cr[2]*ex[2][2] < 0) ex[2] = ex[2].map((v) => -v);
    return ex; // rows = screen axes in model coordinates
  }

  const matMul = (A, B) => A.map((r) => [0, 1, 2].map((j) => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
  const rotX = (t) => { const c = Math.cos(t), s = Math.sin(t); return [[1,0,0],[0,c,-s],[0,s,c]]; };
  const rotY = (t) => { const c = Math.cos(t), s = Math.sin(t); return [[c,0,s],[0,1,0],[-s,0,c]]; };

  // ---------------------------------------------------------------- sprites
  const FOG_LEVELS = 7;
  const spriteCache = new Map();
  function sprite(color, fogRGB, level) {
    const k = `${color}|${fogRGB.join(',')}|${level}`;
    if (spriteCache.has(k)) return spriteCache.get(k);
    const S = 96, cv = document.createElement('canvas');
    cv.width = cv.height = S;
    const g = cv.getContext('2d');
    const base = mix(rgb(color), fogRGB, level / (FOG_LEVELS - 1) * 0.8);
    const white = mix(base, [255, 255, 255], 0.78), dark = mix(base, [4, 6, 14], 0.62);
    const gr = g.createRadialGradient(S * 0.36, S * 0.32, S * 0.02, S * 0.5, S * 0.5, S * 0.5);
    gr.addColorStop(0, css(white));
    gr.addColorStop(0.22, css(mix(base, [255, 255, 255], 0.18)));
    gr.addColorStop(0.62, css(base));
    gr.addColorStop(1, css(dark));
    g.beginPath(); g.arc(S / 2, S / 2, S / 2 - 1.5, 0, Math.PI * 2);
    g.fillStyle = gr; g.fill();
    g.lineWidth = 2.2; g.strokeStyle = css(mix(base, [0, 0, 0], 0.7), 0.55); g.stroke();
    spriteCache.set(k, cv);
    return cv;
  }

  // ---------------------------------------------------------------- viewer
  const live = new Set();
  let ticking = false;
  function tick(t) {
    let any = false;
    for (const v of live) if (v.animating()) { v.draw(t); any = true; }
    ticking = any;
    if (any) requestAnimationFrame(tick);
  }
  const wake = () => { if (!ticking) { ticking = true; requestAnimationFrame(tick); } };

  function createViewer(canvas, series, init) {
    const state = Object.assign({ variantKey: series.defaultVariant, style: 'ball-stick', packing: false, showH: false, showCell: true }, series.defaults || {}, init || {});
    let model, base, fitR, user = init && init.user ? init.user : null;
    let swingOn = !reduceMotion, visible = false, idleSince = performance.now(), raf = 0, fog = [10, 16, 36];
    let dragging = false, lx = 0, ly = 0, t0 = performance.now();

    function readFog() {
      const v = getComputedStyle(canvas.parentElement).getPropertyValue('--view-fog');
      fog = parseColor(v || '#0b1226');
    }

    function rebuild(resetView) {
      const variant = series.variants[state.variantKey];
      const ext = state.packing ? (series.packing || [2, 1, 1]) : [1, 1, 1];
      model = buildModel(variant, ext, state.showH);
      if (!base || resetView) {
        const tilt = series.tilt || [0.3, -0.42];
        base = matMul(matMul(rotX(tilt[0]), rotY(tilt[1])), principalFrame(model.atoms));
        if (!user || resetView) user = [[1,0,0],[0,1,0],[0,0,1]];
      }
      // fit radius from the opening view, with headroom for the swing
      const R = matMul(user, base);
      let mx = 1, my = 1;
      for (const a of model.atoms) {
        const x = Math.abs(R[0][0] * a.x + R[0][1] * a.y + R[0][2] * a.z) + el(a.sym).r * 0.5;
        const y = Math.abs(R[1][0] * a.x + R[1][1] * a.y + R[1][2] * a.z) + el(a.sym).r * 0.5;
        mx = Math.max(mx, x); my = Math.max(my, y);
      }
      fitR = [mx * 1.08, my * 1.08];
      render();
    }

    function draw(now) {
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

      const swing = swingOn ? 0.28 * Math.sin(((now || performance.now()) - t0) / 26000 * Math.PI * 2) : 0;
      const R = matMul(matMul(rotY(swing), user), base);
      const zoom = state.zoom || 1;
      const scale = Math.min(W * 0.47 / fitR[0], H * 0.47 / fitR[1]) * zoom;
      const depth = Math.max(fitR[0], fitR[1]) * 2.6;
      const P = (x, y, z) => {
        const X = R[0][0] * x + R[0][1] * y + R[0][2] * z;
        const Y = R[1][0] * x + R[1][1] * y + R[1][2] * z;
        const Z = R[2][0] * x + R[2][1] * y + R[2][2] * z;
        const s = depth / (depth - Z);
        return { x: W / 2 + X * scale * s, y: H / 2 - Y * scale * s, z: Z, s };
      };

      const pa = model.atoms.map((a) => ({ ...P(a.x, a.y, a.z), sym: a.sym }));
      let zMin = Infinity, zMax = -Infinity;
      for (const p of pa) { if (p.z < zMin) zMin = p.z; if (p.z > zMax) zMax = p.z; }
      const span = Math.max(1e-3, zMax - zMin);
      const level = (z) => Math.max(0, Math.min(FOG_LEVELS - 1, Math.round((zMax - z) / span * (FOG_LEVELS - 1))));

      if (state.showCell) {
        const pc = model.corners.map((c) => P(c[0], c[1], c[2]));
        const edges = [[0,1,1],[0,2,2],[0,3,3],[1,4,0],[1,5,0],[2,4,0],[2,6,0],[3,5,0],[3,6,0],[4,7,0],[5,7,0],[6,7,0]];
        const axisCol = ['', '#e07a6a', '#6cc58a', '#7aa2f0'];
        ctx.lineWidth = 1;
        for (const [u, v, ax] of edges) {
          ctx.beginPath(); ctx.moveTo(pc[u].x, pc[u].y); ctx.lineTo(pc[v].x, pc[v].y);
          ctx.strokeStyle = ax ? axisCol[ax] : css(mix([200, 208, 230], fog, 0.45), 0.55);
          ctx.globalAlpha = ax ? 0.85 : 1;
          ctx.setLineDash(ax ? [] : [2, 4]); ctx.stroke();
        }
        ctx.setLineDash([]);
        ctx.globalAlpha = 0.9;
        ctx.font = '500 11px "Geist Mono", ui-monospace, monospace';
        ['a', 'b', 'c'].forEach((lab, i) => {
          const p = pc[i + 1], o = pc[0];
          const dx = p.x - o.x, dy = p.y - o.y, L = Math.hypot(dx, dy) || 1;
          ctx.fillStyle = axisCol[i + 1];
          ctx.fillText(lab, p.x + dx / L * 8 - 3, p.y + dy / L * 8 + 4);
        });
        ctx.globalAlpha = 1;
      }

      const style = state.style;
      const atomMul = style === 'space' ? 0.92 : style === 'stick' ? 0.17 : 0.34;
      const bondW = style === 'wire' ? 0.06 : style === 'stick' ? 0.17 : 0.1; // Å radius
      const items = [];
      if (style !== 'space') for (const b of model.bonds) items.push({ t: 0, z: (pa[b.i].z + pa[b.j].z) / 2 - 0.05, b });
      if (style !== 'wire') pa.forEach((p, i) => items.push({ t: 1, z: p.z, i }));
      items.sort((u, v) => u.z - v.z);

      ctx.lineCap = 'round';
      for (const it of items) {
        if (it.t === 1) {
          const p = pa[it.i], E = el(p.sym);
          const r = Math.max(1.6, E.r * atomMul * scale * p.s);
          ctx.drawImage(sprite(E.color, fog, level(p.z)), p.x - r, p.y - r, r * 2, r * 2);
          continue;
        }
        const a = pa[it.b.i], b = pa[it.b.j];
        const lv = level(it.z);
        const lw = Math.max(style === 'wire' ? 1.1 : 1.4, bondW * 2 * scale * (a.s + b.s) / 2);
        const ca = mix(rgb(el(a.sym).color), fog, lv / (FOG_LEVELS - 1) * 0.8);
        const cb = mix(rgb(el(b.sym).color), fog, lv / (FOG_LEVELS - 1) * 0.8);
        if (it.b.dashed) {
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.setLineDash([3, 4]); ctx.lineWidth = Math.max(1.2, lw * 0.6);
          ctx.strokeStyle = css(mix(rgb('#f0b48a'), fog, lv / FOG_LEVELS * 0.5)); ctx.stroke(); ctx.setLineDash([]);
          continue;
        }
        const mxp = (a.x + b.x) / 2, myp = (a.y + b.y) / 2;
        if (style !== 'wire') {
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.lineWidth = lw + 1.6; ctx.strokeStyle = css(mix(ca, [0, 0, 0], 0.72), 0.6); ctx.stroke();
        }
        ctx.lineWidth = lw;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mxp, myp); ctx.strokeStyle = css(ca); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(mxp, myp); ctx.lineTo(b.x, b.y); ctx.strokeStyle = css(cb); ctx.stroke();
        if (style !== 'wire' && lw > 2.4) {
          // specular stripe gives the bond a cylindrical read
          const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy) || 1;
          const ox = -dy / L * lw * 0.2, oy = dx / L * lw * 0.2;
          ctx.lineWidth = lw * 0.28;
          ctx.strokeStyle = 'rgba(255,255,255,0.22)';
          ctx.beginPath(); ctx.moveTo(a.x + ox, a.y + oy); ctx.lineTo(b.x + ox, b.y + oy); ctx.stroke();
        }
      }
    }

    const api = {
      state, series,
      animating: () => swingOn && visible && !document.hidden && !dragging,
      draw,
      render: () => { if (api.animating()) { wake(); return; } if (!raf) raf = requestAnimationFrame((t) => draw(t)); },
      rebuild: (reset) => rebuild(reset),
      reset: () => { state.zoom = (series.defaults && series.defaults.zoom) || 1; t0 = performance.now(); rebuild(true); },
      view: () => ({ user: user.map((r) => r.slice()) }),
      destroy: () => { live.delete(api); ro.disconnect(); io && io.disconnect(); }
    };
    const render = api.render;

    canvas.addEventListener('pointerdown', (e) => {
      dragging = true; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId);
      // fold the current swing into the user rotation so the drag starts where the eye is
      if (swingOn) {
        const swing = 0.28 * Math.sin((performance.now() - t0) / 26000 * Math.PI * 2);
        user = matMul(rotY(swing), user);
        swingOn = false;
      }
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY;
      user = matMul(matMul(rotY(dx * 0.01), rotX(dy * 0.01)), user);
      render();
    });
    const stop = () => { dragging = false; idleSince = performance.now(); };
    canvas.addEventListener('pointerup', stop);
    canvas.addEventListener('pointercancel', stop);
    canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      state.zoom = Math.min(3, Math.max(0.5, (state.zoom || 1) * (e.deltaY > 0 ? 0.92 : 1.08)));
      render();
    }, { passive: false });
    canvas.addEventListener('dblclick', () => { swingOn = !reduceMotion; api.reset(); wake(); });

    const ro = new ResizeObserver(() => { readFog(); render(); });
    ro.observe(canvas);
    let io = null;
    if ('IntersectionObserver' in window) {
      io = new IntersectionObserver((en) => { visible = en[0].isIntersecting; if (visible) { render(); wake(); } });
      io.observe(canvas);
    } else visible = true;
    live.add(api);
    readFog();
    rebuild(false);
    void idleSince;
    return api;
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
  window.addEventListener('themechange', () => { for (const v of live) { v.rebuild(false); } });

  // ---------------------------------------------------------------- controls
  function node(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function pill(label, on, cls = 'pill') {
    const b = node('button', cls + (on ? ' is-on' : ''), label);
    b.type = 'button';
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    return b;
  }
  const setOn = (b, on) => { b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); };

  function buildControls(container, series, viewer, compact) {
    container.innerHTML = '';
    const left = node('div', 'ctrl-group'), right = node('div', 'ctrl-group');
    const pack = pill(viewer.state.packing ? series.packingLabel : 'Cell 1×1', viewer.state.packing);
    pack.title = 'Toggle supercell packing';
    pack.addEventListener('click', () => {
      viewer.state.packing = !viewer.state.packing;
      pack.textContent = viewer.state.packing ? series.packingLabel : 'Cell 1×1';
      setOn(pack, viewer.state.packing);
      viewer.rebuild(false);
    });
    left.appendChild(pack);
    const styles = compact
      ? [['ball-stick', 'Ball'], ['stick', 'Stick'], ['space', 'VDW']]
      : [['ball-stick', 'Ball & stick'], ['stick', 'Stick'], ['space', 'Space-filling'], ['wire', 'Wireframe']];
    const btns = styles.map(([key, label]) => {
      const b = pill(label, viewer.state.style === key);
      b.addEventListener('click', () => { viewer.state.style = key; btns.forEach((x) => setOn(x, x === b)); viewer.render(); });
      left.appendChild(b);
      return b;
    });
    if (series.hasH) {
      const h = pill('H', viewer.state.showH);
      h.title = 'Show hydrogen atoms';
      h.addEventListener('click', () => { viewer.state.showH = !viewer.state.showH; setOn(h, viewer.state.showH); viewer.rebuild(false); });
      right.appendChild(h);
    }
    const box = pill('Cell', viewer.state.showCell);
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
      const b = pill(series.variants[k].label, viewer.state.variantKey === k, 'halide');
      b.addEventListener('click', () => {
        viewer.state.variantKey = k;
        btns.forEach((x) => setOn(x, x === b));
        if (subEl) subEl.textContent = series.variants[k].subtitle;
        viewer.rebuild(false);
      });
      container.appendChild(b);
      return b;
    });
  }

  // ---------------------------------------------------------------- CIF upload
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

    const lines = text.split(/\r?\n/).map((l) => l.trim());
    const loops = [];
    for (let i = 0; i < lines.length; i++) {
      if (lines[i].toLowerCase() !== 'loop_') continue;
      const cols = [], rows = [];
      let j = i + 1;
      while (j < lines.length && lines[j].startsWith('_')) cols.push(lines[j++].split(/\s+/)[0].toLowerCase());
      while (j < lines.length && lines[j] && !lines[j].startsWith('_') && lines[j].toLowerCase() !== 'loop_' && !lines[j].startsWith('#') && !lines[j].startsWith(';')) rows.push(lines[j++]);
      loops.push({ cols, rows });
    }
    const atomLoop = loops.find((l) => l.cols.includes('_atom_site_fract_x'));
    if (!atomLoop) return null;
    const { cols, rows } = atomLoop;
    const iSym = cols.indexOf('_atom_site_type_symbol'), iLab = cols.indexOf('_atom_site_label');
    const iX = cols.indexOf('_atom_site_fract_x'), iY = cols.indexOf('_atom_site_fract_y'), iZ = cols.indexOf('_atom_site_fract_z');
    const iOcc = cols.indexOf('_atom_site_occupancy'), iDis = cols.indexOf('_atom_site_disorder_group');
    const atoms = []; let hasH = false;
    for (const row of rows) {
      const p = row.split(/\s+/);
      if (p.length < cols.length) continue;
      if (iDis >= 0 && p[iDis] !== '.' && p[iDis] !== '1' && p[iDis] !== '?') continue; // keep the major part of disorder
      if (iOcc >= 0 && parseFloat(p[iOcc]) < 0.5 && iDis < 0) continue;
      let sym = (iSym >= 0 ? p[iSym] : p[iLab]).replace(/[^A-Za-z]/g, '');
      sym = sym.charAt(0).toUpperCase() + (sym.charAt(1) || '').toLowerCase();
      if (!ELEMENTS[sym]) sym = sym.charAt(0);
      if (sym === 'H') hasH = true;
      const f = [p[iX], p[iY], p[iZ]].map((v) => parseFloat(v.replace(/\(.*\)/, '')));
      if (f.every((v) => !Number.isNaN(v))) atoms.push([sym, f[0], f[1], f[2]]);
    }
    if (!atoms.length) return null;
    const opLoop = loops.find((l) => l.cols.some((cname) => cname === '_space_group_symop_operation_xyz' || cname === '_symmetry_equiv_pos_as_xyz'));
    let symops = null;
    if (opLoop) {
      symops = opLoop.rows.map((r) => {
        const q = r.match(/'([^']+)'|"([^"]+)"/);
        if (q) return q[1] || q[2];
        const t = r.split(/\s+/);
        return t[t.length - 1];
      }).filter((s) => /[xyz]/i.test(s));
    }
    const sg = (text.match(/^_(?:space_group_name_H-M_alt|symmetry_space_group_name_H-M)\s+'?([^'\n]+)'?/m) || [])[1];
    return {
      id: 'custom-' + Date.now(), title: fileName.replace(/\.cif$/i, ''), tag: sg ? sg.trim() : 'Local CIF', badge: `${atoms.length} sites`,
      packing: [2, 2, 2], packingLabel: '2×2×2', hasH,
      caption: 'Loaded locally in your browser; nothing is uploaded. Drag to rotate, scroll to zoom.', defaultVariant: 'CIF',
      variants: { CIF: { label: 'CIF', subtitle: `a=${a.toFixed(2)}, b=${b.toFixed(2)}, c=${c.toFixed(2)} Å${sg ? ' · ' + sg.trim() : ''}`, cell: [va, vb, [cx, cy, cz]], atoms, symops } }
    };
  }

  // ---------------------------------------------------------------- dialog
  const dlg = document.getElementById('struct-dialog');
  let dlgViewer = null;
  function openDialog(series, viewer) {
    if (!dlg) return;
    const sub = document.getElementById('struct-dlg-sub');
    document.getElementById('struct-dlg-title').textContent = series.title;
    sub.textContent = series.variants[viewer.state.variantKey].subtitle;
    if (dlgViewer) dlgViewer.destroy();
    dlg.showModal();
    const s = viewer.state;
    dlgViewer = createViewer(document.getElementById('struct-dlg-canvas'), series,
      { variantKey: s.variantKey, style: s.style, packing: s.packing, showH: s.showH, showCell: s.showCell, ...viewer.view() });
    buildHalides(document.getElementById('struct-dlg-halides'), series, dlgViewer, sub);
    buildControls(document.getElementById('struct-dlg-controls'), series, dlgViewer, false);
  }
  if (dlg) dlg.addEventListener('close', () => { if (dlgViewer) { dlgViewer.destroy(); dlgViewer = null; } });

  // ---------------------------------------------------------------- cards
  const grid = document.getElementById('structures-grid');
  const EXPAND = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M9.5 2.5h4v4M6.5 13.5h-4v-4M13.5 2.5 9 7M2.5 13.5 7 9"/></svg>';

  function addCard(series) {
    const card = node('article', 'crystal');
    card.innerHTML = `
      <div class="crystal__head">
        <div style="min-width:0">
          <h3 class="crystal__title">${esc(series.title)} <span class="crystal__tag">${esc(series.tag || '')}</span></h3>
          <p class="crystal__sub">${esc(series.variants[series.defaultVariant].subtitle)}</p>
        </div>
        <div class="crystal__tools">
          <div class="ctrl-group"></div>
          <button type="button" class="icon-btn" aria-label="Open ${esc(series.title)} in a larger 3D viewer" title="Larger view">${EXPAND}</button>
        </div>
      </div>
      <div class="crystal__view"><canvas aria-label="Interactive 3D view of ${esc(series.title)}. Drag to rotate, scroll to zoom, double-click to reset."></canvas></div>
      <div class="crystal__controls"></div>
      <p class="crystal__caption">${esc(series.caption)}</p>`;
    grid.appendChild(card);
    const viewer = createViewer(card.querySelector('canvas'), series);
    buildHalides(card.querySelector('.crystal__tools .ctrl-group'), series, viewer, card.querySelector('.crystal__sub'));
    buildControls(card.querySelector('.crystal__controls'), series, viewer, true);
    card.querySelector('.icon-btn').addEventListener('click', () => openDialog(series, viewer));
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
      if (!parsed) { toast('Could not read cell and fractional coordinates from this CIF.'); return; }
      const card = addCard(parsed);
      card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      toast(`Added ${parsed.title} to Crystal Structures`);
    };
    reader.readAsText(file);
    e.target.value = '';
  });
})();
