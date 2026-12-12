/* Page behaviour: header, nav scroll-spy, research tabs, news filters,
   lightbox and dialogs, copy-to-clipboard, toast. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  // ---------------------------------------------------------------- toast
  const toastEl = $('#toast');
  let toastTimer = 0;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('is-on'), 2600);
  }
  window.siteToast = toast;

  // ---------------------------------------------------------------- header
  const header = $('#site-header');
  const menuBtn = $('#menu-btn');
  const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 24);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  function setMenu(open) {
    header.classList.toggle('menu-open', open);
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  }
  menuBtn.addEventListener('click', () => setMenu(!header.classList.contains('menu-open')));
  $$('#primary-nav a').forEach((a) => a.addEventListener('click', () => setMenu(false)));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && header.classList.contains('menu-open')) { setMenu(false); menuBtn.focus(); } });
  document.addEventListener('click', (e) => { if (header.classList.contains('menu-open') && !header.contains(e.target)) setMenu(false); });

  // ---------------------------------------------------------------- scroll-spy
  const navLinks = $$('#primary-nav a');
  const sections = navLinks.map((a) => $(a.getAttribute('href'))).filter(Boolean);
  if ('IntersectionObserver' in window) {
    const seen = new Map();
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => seen.set(e.target.id, e.isIntersecting));
      const current = sections.find((s) => seen.get(s.id));
      navLinks.forEach((a) => a.classList.toggle('is-active', !!current && a.getAttribute('href') === '#' + current.id));
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach((s) => io.observe(s));
  }

  // ---------------------------------------------------------------- research tabs
  const tabs = $$('.theme-tab');
  function selectTab(tab, focus) {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      const panel = document.getElementById(t.getAttribute('aria-controls'));
      if (panel) panel.hidden = !on;
    });
    if (focus) tab.focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => selectTab(t));
    t.addEventListener('keydown', (e) => {
      let j = null;
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') j = (i + 1) % tabs.length;
      else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') j = 0;
      else if (e.key === 'End') j = tabs.length - 1;
      if (j !== null) { e.preventDefault(); selectTab(tabs[j], true); }
    });
  });

  // ---------------------------------------------------------------- news
  const LIMIT = 6;
  const items = $$('#news-list .news-item');
  const moreBtn = $('#news-more');
  let filter = 'all', expanded = false;
  function applyNews() {
    let shown = 0, matched = 0;
    items.forEach((li) => {
      const match = filter === 'all' || li.dataset.cat === filter;
      if (match) matched++;
      const visible = match && (expanded || filter !== 'all' || shown < LIMIT);
      if (visible) shown++;
      li.hidden = !visible;
    });
    if (moreBtn) {
      moreBtn.parentElement.hidden = filter !== 'all' || items.length <= LIMIT;
      moreBtn.textContent = expanded ? 'Show fewer' : `Show all ${items.length} news items`;
      moreBtn.setAttribute('aria-expanded', expanded ? 'true' : 'false');
    }
  }
  $$('.filters [data-filter]').forEach((b, _, all) => b.addEventListener('click', () => {
    filter = b.dataset.filter;
    all.forEach((x) => x.setAttribute('aria-pressed', x === b ? 'true' : 'false'));
    applyNews();
  }));
  if (moreBtn) moreBtn.addEventListener('click', () => { expanded = !expanded; applyNews(); });
  applyNews();

  // ---------------------------------------------------------------- dialogs
  function closeDialog(d) { if (d.open) d.close(); }
  $$('dialog').forEach((d) => {
    d.addEventListener('click', (e) => { if (e.target === d) closeDialog(d); }); // backdrop
    $$('[data-close]', d).forEach((b) => b.addEventListener('click', () => closeDialog(d)));
  });
  $$('[data-open]').forEach((b) => b.addEventListener('click', () => {
    const d = document.getElementById(b.dataset.open);
    if (d) d.showModal();
  }));

  // ---------------------------------------------------------------- research figures (SVG, loaded when visible)
  const svgCache = new Map();
  function loadSvg(el) {
    const url = el.dataset.svg;
    if (!url || el.dataset.loaded) return Promise.resolve();
    el.dataset.loaded = '1';
    if (!svgCache.has(url)) svgCache.set(url, fetch(url).then((r) => (r.ok ? r.text() : '')).catch(() => ''));
    return svgCache.get(url).then((txt) => { if (txt) el.innerHTML = txt; else delete el.dataset.loaded; });
  }
  const svgEls = $$('[data-svg]');
  if ('IntersectionObserver' in window) {
    const fio = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { fio.unobserve(e.target); loadSvg(e.target); }
    }), { rootMargin: '600px 0px' });
    svgEls.forEach((el) => fio.observe(el));
  } else svgEls.forEach(loadSvg);

  // ---------------------------------------------------------------- lightbox
  const lb = $('#lightbox-dialog');
  const lbImg = $('#lb-img');
  const lbSvg = document.createElement('div');
  lbSvg.className = 'lightbox__svg';
  lbImg.after(lbSvg);
  $$('[data-lb-node]').forEach((b) => b.addEventListener('click', async () => {
    $('#lb-tag').textContent = b.dataset.lbTag || '';
    $('#lb-title').textContent = b.dataset.lbTitle || '';
    $('#lb-caption').textContent = b.dataset.lbCaption || '';
    const holder = b.querySelector('[data-svg]');
    if (holder) await loadSvg(holder);
    const svg = b.querySelector('svg');
    lbSvg.replaceChildren(svg ? svg.cloneNode(true) : document.createTextNode(''));
    lbImg.hidden = true;
    lbSvg.classList.add('is-on');
    lb.showModal();
  }));
  $$('[data-lightbox]').forEach((b) => b.addEventListener('click', () => {
    lbImg.hidden = false;
    lbSvg.classList.remove('is-on');
    lbSvg.replaceChildren();
    $('#lb-tag').textContent = b.dataset.lbTag || '';
    $('#lb-title').textContent = b.dataset.lbTitle || '';
    $('#lb-caption').textContent = b.dataset.lbCaption || '';
    lbImg.src = b.dataset.lightbox;
    lbImg.alt = b.dataset.lbCaption || b.dataset.lbTitle || '';
    lbImg.classList.toggle('is-figure', b.hasAttribute('data-lb-figure'));
    lb.showModal();
  }));
  lb.addEventListener('close', () => { lbImg.removeAttribute('src'); });

  // ---------------------------------------------------------------- copy
  async function copy(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      toast(label || 'Copied');
    } catch (_) {
      toast('Copy failed. Please select the text manually.');
    }
  }
  $$('[data-copy]').forEach((b) => b.addEventListener('click', () => copy(b.dataset.copy, b.dataset.copyLabel)));
  $$('[data-copy-from]').forEach((b) => b.addEventListener('click', () => {
    const src = document.getElementById(b.dataset.copyFrom);
    if (src) copy(src.textContent, b.dataset.copyLabel);
  }));

})();
