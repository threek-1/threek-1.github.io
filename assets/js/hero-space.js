/* Hero · deep particle space
   - Title built from particles: scatter like star dust under the pointer,
     drift back into the letterforms when it leaves.
   - Background: parallax star dust + the experimental PbCu(mna)I lattice
     (reused from STRUCTURE_SERIES) turning slowly in the distance.
   - Music box: a restrained, Debussy-coloured tine voice synthesised with
     Web Audio, played only while the pointer moves across the title.
   Everything is slow and eased; prefers-reduced-motion gets a still frame. */
(() => {
  'use strict';

  const hero = document.querySelector('.hero-space');
  // palette hooks (overridable per theme in CSS)
  const PAL = {};
  function readPalette() {
    const cs = getComputedStyle(hero);
    const v = (k, d) => (cs.getPropertyValue(k).trim() || d);
    PAL.calm = v('--hs-p-calm', 'rgb(226,232,255)');
    PAL.hot = v('--hs-p-hot', 'rgb(196,182,255)');
    PAL.star1 = v('--hs-star-1', '#d9defc');
    PAL.star2 = v('--hs-star-2', '#9aa6d8');
    PAL.bond = v('--hs-bond', 'rgb(150,168,240)');
    PAL.bondCu = v('--hs-bond-cu', 'rgb(240,170,120)');
    PAL.light = v('--hs-mode', 'dark') === 'light';
    PAL.atomShade = parseFloat(v('--hs-atom-shade', '1')) || 1;
  }
  readPalette();
  if (!hero) return;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const DPR = Math.min(window.devicePixelRatio || 1, 2);
  const TAU = Math.PI * 2;

  const wrap = hero.querySelector('.hs-title-wrap');
  const h1 = hero.querySelector('.hs-title');
  const tcv = hero.querySelector('.hs-title-canvas');
  const bcv = hero.querySelector('.hs-bg');
  if (!wrap || !h1 || !tcv || !bcv || !tcv.getContext) return;
  const tctx = tcv.getContext('2d');
  const bctx = bcv.getContext('2d');

  /* ------------------------------------------------------------------ */
  /* Pointer                                                             */
  /* ------------------------------------------------------------------ */
  const pointer = { x: -1e4, y: -1e4, px: -1e4, py: -1e4, speed: 0, inHero: false, nx: 0.5, ny: 0.5 };
  const eased = { nx: 0.5, ny: 0.5 };

  function onMove(e) {
    const r = hero.getBoundingClientRect();
    pointer.inHero = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    pointer.nx = (e.clientX - r.left) / r.width;
    pointer.ny = (e.clientY - r.top) / r.height;
    const c = tcv.getBoundingClientRect();
    pointer.x = e.clientX - c.left;
    pointer.y = e.clientY - c.top;
    Sound.onPointer(e.clientX, e.clientY);
  }
  function onLeave() { pointer.x = pointer.y = -1e4; pointer.inHero = false; }
  window.addEventListener('pointermove', onMove, { passive: true });
  document.documentElement.addEventListener('pointerleave', onLeave);
  window.addEventListener('blur', onLeave);
  hero.addEventListener('touchend', onLeave, { passive: true });

  /* ------------------------------------------------------------------ */
  /* Music box                                                           */
  /* ------------------------------------------------------------------ */
  const Sound = (() => {
    const btn = hero.querySelector('.hs-sound');
    const label = btn && btn.querySelector('.hs-sound-label');
    const AC = window.AudioContext || window.webkitAudioContext;
    let ctx = null, bus = null, master = null;
    let state = 'armed';             // armed → on ⇄ off
    let voices = 0, count = 0, idx = 9;
    let lastT = 0, lastX = null, lastY = null, travel = 0;

    try { if (localStorage.getItem('hs-sound') === 'off') state = 'off'; } catch (_) {}

    // D-flat Lydian, Db3 … Db6: the raised 4th gives the floating, unresolved colour
    const SEMIS = [0, 2, 4, 6, 7, 9, 11];
    const ROOT = 138.59; // Db3
    const SCALE = [];
    for (let o = 1; o <= 3; o++) for (const s of SEMIS) SCALE.push(ROOT * Math.pow(2, o - 1 + s / 12));
    SCALE.push(ROOT * 8);
    const LOW = 7; // melody lives from Db4 upward
    const BASS = [ROOT, ROOT * Math.pow(2, -5 / 12), ROOT * Math.pow(2, -3 / 12)]; // Db3, Ab2, Bb2

    function render() {
      if (!btn) return;
      btn.setAttribute('aria-pressed', state === 'on' ? 'true' : 'false');
      label.textContent = state === 'on' ? 'Sound on' : state === 'off' ? 'Sound off' : 'Sound · click anywhere to enable';
    }

    function impulse(sec) {
      const len = Math.floor(ctx.sampleRate * sec);
      const buf = ctx.createBuffer(2, len, ctx.sampleRate);
      for (let ch = 0; ch < 2; ch++) {
        const d = buf.getChannelData(ch);
        for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3.4);
      }
      return buf;
    }

    function init() {
      if (ctx || !AC) return !!ctx;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0;
      const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 5600; lp.Q.value = 0.3;
      const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 70;
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -26; comp.knee.value = 18; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.4;
      const dry = ctx.createGain(); dry.gain.value = 0.5;
      const verb = ctx.createConvolver(); verb.buffer = impulse(4.2);
      const wet = ctx.createGain(); wet.gain.value = 0.75;
      bus = ctx.createGain();
      bus.connect(dry); bus.connect(verb); verb.connect(wet);
      dry.connect(hp); wet.connect(hp); hp.connect(lp); lp.connect(comp); comp.connect(master); master.connect(ctx.destination);
      return true;
    }

    function setLevel(on) {
      if (!ctx) return;
      master.gain.cancelScheduledValues(ctx.currentTime);
      master.gain.setTargetAtTime(on ? 0.16 : 0, ctx.currentTime, on ? 0.4 : 0.15);
    }

    // one music-box tine: inharmonic partials of a clamped bar, each with its own decay
    const PARTIALS = [[1, 1, 2.8], [2.756, 0.2, 1.1], [5.404, 0.06, 0.5], [8.933, 0.02, 0.28]];
    function tine(freq, vel, pan, when) {
      if (voices > 14) return;
      const t = when || ctx.currentTime + 0.01;
      const out = ctx.createGain(); out.gain.value = vel;
      let node = out;
      if (ctx.createStereoPanner) { const p = ctx.createStereoPanner(); p.pan.value = pan; out.connect(p); node = p; }
      node.connect(bus);
      voices++;
      let longest = 0;
      for (const [ratio, amp, decay] of PARTIALS) {
        const f = freq * ratio;
        if (f > 12000) continue;
        const o = ctx.createOscillator();
        o.type = 'sine';
        o.frequency.value = f * (1 + (Math.random() - 0.5) * 0.0016);
        const g = ctx.createGain();
        const d = decay * (freq < 300 ? 1.6 : 1);
        g.gain.setValueAtTime(0.0001, t);
        g.gain.linearRampToValueAtTime(amp, t + 0.006);
        g.gain.exponentialRampToValueAtTime(0.0001, t + d);
        o.connect(g); g.connect(out);
        o.start(t); o.stop(t + d + 0.05);
        if (d > longest) { longest = d; o.onended = () => { voices--; out.disconnect(); }; }
      }
    }

    function play(nx) {
      // melody moves stepwise toward the pointer's position: lyrical, never jumpy
      const span = SCALE.length - 1 - LOW;
      const target = LOW + Math.round(Math.min(1, Math.max(0, nx)) * span);
      const diff = target - idx;
      idx += diff === 0 ? (Math.random() < 0.5 ? -1 : 1) : Math.sign(diff) * Math.min(Math.abs(diff), Math.random() < 0.7 ? 1 : 2);
      idx = Math.min(SCALE.length - 1, Math.max(LOW, idx));
      count++;
      const pan = (nx - 0.5) * 0.7;
      const vel = 0.32 + Math.random() * 0.12;
      const now = ctx.currentTime + 0.01;
      tine(SCALE[idx], vel, pan, now);
      if (count % 5 === 0 && idx - 2 >= LOW) tine(SCALE[idx - 2], vel * 0.45, pan, now + 0.045); // parallel third, slightly rolled
      if (count % 8 === 1) tine(BASS[(count >> 3) % BASS.length], 0.26, 0, now + 0.02);             // a low pedal now and then
    }

    function enable() {
      if (!init()) return;
      if (ctx.state === 'suspended') ctx.resume();
      state = 'on'; setLevel(true); render();
      try { localStorage.setItem('hs-sound', 'on'); } catch (_) {}
    }
    function disable() {
      state = 'off'; setLevel(false); render();
      try { localStorage.setItem('hs-sound', 'off'); } catch (_) {}
    }

    if (btn) {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (state === 'on') disable(); else enable();
      });
    }
    // browsers only allow audio after a gesture: the first click or key press arms it
    const firstGesture = () => {
      window.removeEventListener('pointerdown', firstGesture, true);
      window.removeEventListener('keydown', firstGesture, true);
      if (state === 'armed') enable();
    };
    window.addEventListener('pointerdown', firstGesture, true);
    window.addEventListener('keydown', firstGesture, true);

    document.addEventListener('visibilitychange', () => {
      if (!ctx) return;
      if (document.hidden) ctx.suspend(); else if (state === 'on') ctx.resume();
    });

    render();

    return {
      onPointer(cx, cy) {
        if (state !== 'on' || !ctx) return;
        const r = h1.getBoundingClientRect();
        const pad = r.height * 0.15;
        if (cx < r.left - pad || cx > r.right + pad || cy < r.top - pad || cy > r.bottom + pad) { lastX = null; return; }
        if (lastX !== null) travel += Math.hypot(cx - lastX, cy - lastY);
        lastX = cx; lastY = cy;
        const now = performance.now();
        if (travel > 34 && now - lastT > 190) {
          travel = 0; lastT = now;
          play((cx - r.left) / r.width);
        }
      }
    };
  })();

  /* ------------------------------------------------------------------ */
  /* Particle title                                                      */
  /* ------------------------------------------------------------------ */
  const PAD = 90;
  let TW = 0, TH = 0, N = 0, fontPx = 100;
  let X, Y, VX, VY, TX, TY, SZ, PH, HEAT;
  let introStart = 0;

  function sampleTitle() {
    const r = wrap.getBoundingClientRect();
    const cs = getComputedStyle(h1);
    fontPx = parseFloat(cs.fontSize);
    TW = Math.ceil(r.width + PAD * 2);
    TH = Math.ceil(r.height + PAD * 2);
    tcv.style.width = TW + 'px'; tcv.style.height = TH + 'px';
    tcv.style.left = -PAD + 'px'; tcv.style.top = -PAD + 'px';
    tcv.width = Math.round(TW * DPR); tcv.height = Math.round(TH * DPR);
    tctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const off = document.createElement('canvas');
    off.width = TW; off.height = TH;
    const o = off.getContext('2d', { willReadFrequently: true });
    o.font = `${cs.fontWeight} ${fontPx}px ${cs.fontFamily}`;
    if ('letterSpacing' in o) o.letterSpacing = cs.letterSpacing;
    o.textBaseline = 'alphabetic';
    o.fillStyle = '#fff';
    const text = cs.textTransform === 'uppercase' ? h1.textContent.trim().toUpperCase() : h1.textContent.trim();
    const m = o.measureText(text);
    const asc = m.actualBoundingBoxAscent, desc = m.actualBoundingBoxDescent;
    const baseline = PAD + (r.height - (asc + desc)) / 2 + asc;
    o.fillText(text, PAD, baseline);

    const data = o.getImageData(0, 0, TW, TH).data;
    const gap = fontPx > 130 ? 2.35 : fontPx > 90 ? 2.1 : fontPx > 60 ? 1.8 : 1.5;
    const pts = [];
    for (let y = 0; y < TH; y += gap) {
      for (let x = 0; x < TW; x += gap) {
        const jx = x + (Math.random() - 0.5) * gap * 0.6;
        const jy = y + (Math.random() - 0.5) * gap * 0.6;
        const i = ((jy | 0) * TW + (jx | 0)) * 4 + 3;
        if (data[i] > 140) pts.push(jx, jy);
      }
    }
    const n = pts.length / 2;
    const old = { N, X, Y, VX, VY };
    N = n;
    X = new Float32Array(n); Y = new Float32Array(n); VX = new Float32Array(n); VY = new Float32Array(n);
    TX = new Float32Array(n); TY = new Float32Array(n); SZ = new Float32Array(n); PH = new Float32Array(n); HEAT = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      TX[i] = pts[i * 2]; TY[i] = pts[i * 2 + 1];
      SZ[i] = (fontPx > 90 ? 1.0 : 0.8) + Math.random() * Math.random() * 1.3;
      PH[i] = Math.random() * TAU;
      if (old.N && i < old.N) { X[i] = old.X[i]; Y[i] = old.Y[i]; VX[i] = old.VX[i]; VY[i] = old.VY[i]; }
      else if (reduceMotion) { X[i] = TX[i]; Y[i] = TY[i]; }
      else {
        // begin as loose dust spread around the word
        const a = Math.random() * TAU, d = (0.35 + Math.random()) * TW * 0.5;
        X[i] = TW / 2 + Math.cos(a) * d; Y[i] = TH / 2 + Math.sin(a) * d * 0.45;
      }
    }
  }

  function stepTitle(t, dt) {
    const intro = reduceMotion ? 1 : Math.min(1, (t - introStart) / 3200);
    const ease = intro * intro * (3 - 2 * intro);
    const K = 0.0026 + 0.0112 * ease;      // gentle spring back to the glyph
    const DAMP = 0.9;
    const R = Math.max(70, fontPx * 0.8);
    const R2 = R * R;
    const mx = pointer.x, my = pointer.y;
    const pdx = mx - pointer.px, pdy = my - pointer.py;
    const spd = Math.min(40, Math.hypot(pdx, pdy));
    pointer.speed += (spd - pointer.speed) * 0.2;
    pointer.px = mx; pointer.py = my;
    const push = reduceMotion ? 0 : 1.3 + Math.min(1.6, pointer.speed / 14);
    const k = Math.min(2, dt);

    for (let i = 0; i < N; i++) {
      const breathe = Math.sin(t * 0.0006 + PH[i]) * 0.35;
      let ax = (TX[i] + breathe - X[i]) * K;
      let ay = (TY[i] + Math.cos(t * 0.0005 + PH[i]) * 0.35 - Y[i]) * K;
      const dx = X[i] - mx, dy = Y[i] - my;
      const d2 = dx * dx + dy * dy;
      if (d2 < R2 && d2 > 0.01) {
        const d = Math.sqrt(d2);
        let f = 1 - d / R; f = f * f * push;
        ax += (dx / d) * f - (dy / d) * f * 0.55;   // outward + a soft swirl
        ay += (dy / d) * f + (dx / d) * f * 0.55;
        ax += (Math.random() - 0.5) * f * 0.6;
        ay += (Math.random() - 0.5) * f * 0.6;
      }
      VX[i] = (VX[i] + ax * k) * DAMP;
      VY[i] = (VY[i] + ay * k) * DAMP;
      X[i] += VX[i] * k; Y[i] += VY[i] * k;
      const v = Math.abs(VX[i]) + Math.abs(VY[i]);
      HEAT[i] += (Math.min(1, v / 3) - HEAT[i]) * 0.06;
    }
  }

  function drawTitle(t) {
    tctx.clearRect(0, 0, TW, TH);
    tctx.globalCompositeOperation = PAL.light ? 'source-over' : 'lighter';
    const intro = reduceMotion ? 1 : Math.min(1, (t - introStart) / 2400);
    // calm particles: cool white
    tctx.fillStyle = PAL.calm;
    for (let i = 0; i < N; i++) {
      if (HEAT[i] > 0.18) continue;
      tctx.globalAlpha = intro * (0.74 + 0.26 * Math.sin(t * 0.0011 + PH[i] * 3));
      const s = SZ[i];
      tctx.fillRect(X[i] - s / 2, Y[i] - s / 2, s, s);
    }
    // disturbed particles: drift toward a faint lavender, like dust catching light
    tctx.fillStyle = PAL.hot;
    for (let i = 0; i < N; i++) {
      if (HEAT[i] <= 0.18) continue;
      tctx.globalAlpha = intro * (0.6 + 0.4 * HEAT[i]);
      const s = SZ[i] * (1 + HEAT[i] * 0.6);
      tctx.fillRect(X[i] - s / 2, Y[i] - s / 2, s, s);
    }
    tctx.globalAlpha = 1;
    tctx.globalCompositeOperation = 'source-over';
  }

  /* ------------------------------------------------------------------ */
  /* Background: star dust + PbCu(mna)I lattice                           */
  /* ------------------------------------------------------------------ */
  let BW = 0, BH = 0, stars = [], atoms = [], bonds = [], latR = 1;

  const EL = {
    Pb: { r: 2.7, c: [236, 240, 255] },
    Cu: { r: 2.3, c: [232, 150, 96] },
    I:  { r: 2.5, c: [178, 146, 255] },
    S:  { r: 1.7, c: [246, 222, 140] },
    O:  { r: 1.3, c: [236, 128, 120] },
    N:  { r: 1.3, c: [130, 170, 245] },
    C:  { r: 1.1, c: [150, 164, 200] }
  };
  function bondCut(a, b) {
    const k = a < b ? a + '-' + b : b + '-' + a;
    switch (k) {
      case 'I-Pb': return 3.5;
      case 'O-Pb': return 2.9;
      case 'Pb-S': return 3.3;
      case 'Cu-S': return 2.45;
      case 'Cu-I': return 2.9;
      case 'Cu-N': return 2.2;
      case 'Cu-Cu': return 2.8;   // the cuprophilic Cu···Cu contact
      default:
        if ('CNOS'.includes(a) && 'CNOS'.includes(b)) return 1.9;
        return 0;
    }
  }

  function buildLattice() {
    const series = (typeof STRUCTURE_SERIES !== 'undefined') ? STRUCTURE_SERIES : null;
    const s = series && series.find((x) => x.id === 'pbcu');
    const v = s && s.variants && s.variants.I;
    if (!v) return;
    const cell = v.cell;
    const reps = [9, 2, 1];
    const list = [];
    for (let i = 0; i < reps[0]; i++) for (let j = 0; j < reps[1]; j++) for (let k = 0; k < reps[2]; k++) {
      for (const a of v.atoms) {
        if (a[0] === 'H') continue;
        const f = [a[1] + i, a[2] + j, a[3] + k];
        list.push({
          e: a[0],
          x: f[0] * cell[0][0] + f[1] * cell[1][0] + f[2] * cell[2][0],
          y: f[0] * cell[0][1] + f[1] * cell[1][1] + f[2] * cell[2][1],
          z: f[0] * cell[0][2] + f[1] * cell[1][2] + f[2] * cell[2][2]
        });
      }
    }
    let cx = 0, cy = 0, cz = 0;
    for (const a of list) { cx += a.x; cy += a.y; cz += a.z; }
    cx /= list.length; cy /= list.length; cz /= list.length;
    latR = 1;
    for (const a of list) { a.x -= cx; a.y -= cy; a.z -= cz; latR = Math.max(latR, Math.hypot(a.x, a.y, a.z)); }
    const bl = [];
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
      const cut = bondCut(list[i].e, list[j].e);
      if (!cut) continue;
      const dx = list[i].x - list[j].x, dy = list[i].y - list[j].y, dz = list[i].z - list[j].z;
      const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 < cut * cut && d2 > 0.25) bl.push(i, j, list[i].e === 'Cu' && list[j].e === 'Cu' ? 1 : 0);
    }
    atoms = list;
    bonds = bl;
  }

  function sizeBackground() {
    const r = hero.getBoundingClientRect();
    BW = r.width; BH = r.height;
    bcv.width = Math.round(BW * DPR); bcv.height = Math.round(BH * DPR);
    bctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    const count = Math.round(Math.min(420, (BW * BH) / 4200));
    stars = [];
    for (let i = 0; i < count; i++) {
      const z = Math.random();
      stars.push({ x: Math.random(), y: Math.random(), z, s: 0.4 + z * 1.3, ph: Math.random() * TAU, tw: 0.3 + Math.random() * 0.9 });
    }
  }

  const proj = [];
  function drawBackground(t) {
    bctx.clearRect(0, 0, BW, BH);
    const ox = (eased.nx - 0.5), oy = (eased.ny - 0.5);

    // star dust, three depths, drifting very slowly
    for (const s of stars) {
      const drift = reduceMotion ? 0 : t * 0.0000035 * (0.3 + s.z);
      let x = ((s.x - drift) % 1 + 1) % 1;
      const px = x * BW - ox * 26 * s.z;
      const py = s.y * BH - oy * 18 * s.z;
      const a = (0.18 + 0.5 * s.z) * (0.6 + 0.4 * Math.sin(t * 0.0006 * s.tw + s.ph));
      bctx.globalAlpha = a;
      bctx.fillStyle = s.z > 0.82 ? PAL.star1 : PAL.star2;
      bctx.beginPath(); bctx.arc(px, py, s.s * 0.6, 0, TAU); bctx.fill();
    }
    bctx.globalAlpha = 1;
    if (!atoms.length) return;

    // lattice: rotate about the chain axis (a), tilt it across the frame, perspective + depth fog
    const narrow = BW < 900;
    const cxs = narrow ? BW * 0.5 : BW * 0.7;
    const cys = narrow ? BH * 0.2 : BH * 0.42;
    const scale = Math.min(BW * (narrow ? 0.95 : 0.5), BH * 0.95) / (latR * 2);
    const spin = (reduceMotion ? 0.8 : t * (TAU / 150000)) + ox * 0.35;
    const tilt = -0.42 + oy * 0.12;
    const cs = Math.cos(spin), sn = Math.sin(spin), ct = Math.cos(tilt), st = Math.sin(tilt);
    const yaw = 0.38, cyw = Math.cos(yaw), syw = Math.sin(yaw);
    const focal = latR * 3.2;
    const base = narrow ? 0.26 : 0.46;

    for (let i = 0; i < atoms.length; i++) {
      const a = atoms[i];
      // spin about x (chain axis)
      let y1 = a.y * cs - a.z * sn, z1 = a.y * sn + a.z * cs, x1 = a.x;
      // yaw about y for some depth along the chain
      let x2 = x1 * cyw + z1 * syw, z2 = -x1 * syw + z1 * cyw;
      // tilt about z so the chain runs diagonally
      let x3 = x2 * ct - y1 * st, y3 = x2 * st + y1 * ct;
      const p = focal / (focal + z2);
      const fog = Math.min(1, Math.max(0, 0.5 - z2 / (latR * 1.6)));
      const q = proj[i] || (proj[i] = {});
      q.x = cxs + x3 * scale * p; q.y = cys + y3 * scale * p; q.p = p; q.f = fog; q.z = z2; q.i = i;
    }

    bctx.lineWidth = 0.8;
    const BUCKETS = 5;
    for (let kind = 0; kind < 2; kind++) {
      bctx.strokeStyle = kind ? PAL.bondCu : PAL.bond;
      for (let k = 0; k < BUCKETS; k++) {
        bctx.beginPath();
        let any = false;
        for (let b = 0; b < bonds.length; b += 3) {
          if (bonds[b + 2] !== kind) continue;
          const A = proj[bonds[b]], B = proj[bonds[b + 1]];
          const f = (A.f + B.f) * 0.5;
          if (Math.min(BUCKETS - 1, (f * BUCKETS) | 0) !== k) continue;
          bctx.moveTo(A.x, A.y); bctx.lineTo(B.x, B.y); any = true;
        }
        if (!any) continue;
        bctx.globalAlpha = base * ((k + 0.5) / BUCKETS) * (kind ? 0.8 : 0.34);
        bctx.stroke();
      }
    }

    const order = proj.slice(0, atoms.length).sort((m, n) => n.z - m.z);
    for (const q of order) {
      const el = EL[atoms[q.i].e] || EL.C;
      const r = el.r * q.p * (narrow ? 0.85 : 1);
      bctx.globalAlpha = base * (0.25 + 0.75 * q.f);
      const k = PAL.atomShade;
      bctx.fillStyle = `rgb(${el.c[0] * k | 0},${el.c[1] * k | 0},${el.c[2] * k | 0})`;
      bctx.beginPath(); bctx.arc(q.x, q.y, r, 0, TAU); bctx.fill();
      if (atoms[q.i].e === 'Pb' || atoms[q.i].e === 'Cu') {
        bctx.globalAlpha = base * 0.18 * q.f;
        bctx.beginPath(); bctx.arc(q.x, q.y, r * 3.2, 0, TAU); bctx.fill();
      }
    }
    bctx.globalAlpha = 1;
  }

  /* ------------------------------------------------------------------ */
  /* Status tag clock                                                    */
  /* ------------------------------------------------------------------ */
  const clock = hero.querySelector('[data-hs-clock]');
  let clockFmt = null;
  try { clockFmt = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }); } catch (_) {}
  function tickClock() { if (clock && clockFmt) clock.textContent = clockFmt.format(new Date()); }
  tickClock();
  setInterval(tickClock, 1000);

  /* ------------------------------------------------------------------ */
  /* Loop, visibility, resize                                            */
  /* ------------------------------------------------------------------ */
  let running = false, visible = true, raf = 0, last = 0;

  function frame(t) {
    raf = 0;
    if (!running) return;
    const dt = last ? (t - last) / 16.667 : 1;
    last = t;
    eased.nx += (pointer.nx - eased.nx) * 0.02;
    eased.ny += (pointer.ny - eased.ny) * 0.02;
    stepTitle(t, dt);
    drawTitle(t);
    drawBackground(t);
    raf = requestAnimationFrame(frame);
  }
  function start() {
    if (running || reduceMotion) return;
    running = true; last = 0;
    raf = requestAnimationFrame(frame);
  }
  function stop() { running = false; if (raf) cancelAnimationFrame(raf); raf = 0; }
  function sync() { (visible && !document.hidden) ? start() : stop(); }

  function stillFrame() {
    const t = performance.now();
    stepTitle(t, 1); drawTitle(t); drawBackground(t);
  }

  let resizeTimer = 0;
  function relayout() {
    sizeBackground();
    sampleTitle();
    if (reduceMotion) stillFrame();
  }

  async function boot() {
    try { await document.fonts.load(`600 ${parseFloat(getComputedStyle(h1).fontSize)}px "Geist"`); } catch (_) {}
    buildLattice();
    sizeBackground();
    sampleTitle();
    introStart = performance.now();
    hero.classList.add('is-live');

    if ('IntersectionObserver' in window) {
      new IntersectionObserver((entries) => { visible = entries[0].isIntersecting; sync(); }, { threshold: 0 }).observe(hero);
    }
    document.addEventListener('visibilitychange', sync);
    if ('ResizeObserver' in window) {
      let lastW = hero.clientWidth;
      new ResizeObserver(() => {
        if (Math.abs(hero.clientWidth - lastW) < 2 && tcv.width) { sizeBackground(); if (reduceMotion) stillFrame(); return; }
        lastW = hero.clientWidth;
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(relayout, 160);
      }).observe(hero);
    }
    if (reduceMotion) stillFrame(); else sync();
  }

  boot();
})();
