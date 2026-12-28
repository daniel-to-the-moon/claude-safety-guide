// Shared helpers. Everything is driven by one paused GSAP timeline so any frame can be rendered by seek(t).
const D = window.DATA;
gsap.defaults({ lazy: false, overwrite: false, ease: 'power2.out' });
gsap.config({ force3D: false });
// prog plugin: {prog:{f:(el,p)=>...}} calls f with the eased progress on every render (works under seek, no callbacks).
// GSAP calls function-valued vars itself, so callbacks are passed by id through a registry.
const PROGS = [];
gsap.registerPlugin({ name: 'prog', init(target, value) { this.t = target; this.fn = PROGS[value.id]; }, render(p, d) { d.fn(d.t, p); } });

const TL = gsap.timeline({ paused: true });
// immediateRender:false so a later fromTo never leaks its start values into earlier frames.
const _ft = TL.fromTo.bind(TL); TL.fromTo = (el, f, to, t) => _ft(el, f, Object.assign({ immediateRender: false }, to), t);
const C = { green: '#3DDC97', red: '#FF5A5F', amber: '#FFC857', blue: '#6EA8FE', paper: '#F4EBDD', ink: '#1B2233', claude: '#D97757', dim: '#8C97B2', bg: '#0B1126' };
const shot = n => D.shots[n - 1];
const S = n => shot(n).start, E = n => shot(n).start + shot(n).dur;
// W(n,'词',k): absolute time when the k-th occurrence of the word is spoken in shot n.
function W(n, word, k = 0, off = 0) {
  const s = shot(n); let i = -1;
  for (let j = 0; j <= k; j++) { i = s.text.indexOf(word, i + 1); if (i < 0) throw new Error('word "' + word + '" #' + k + ' not in shot ' + n); }
  return +(s.vo + s.ct[i] + off).toFixed(3);
}
const CUES = [];
function sfx(t, name, vol = 1, v = 0) { CUES.push({ t: +(+t).toFixed(3), name, vol, v }); }

const NS = 'http://www.w3.org/2000/svg';
const world = document.getElementById('world'), overlay = document.getElementById('overlay'), hud = document.getElementById('hud');
function sv(tag, attrs, parent, text) { const e = document.createElementNS(NS, tag); for (const k in attrs || {}) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; (parent || world).appendChild(e); return e; }
function h(tag, cls, parent, html, css) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; if (css) e.style.cssText = css; (parent || overlay).appendChild(e); return e; }
// node(): outer <g> is positioned, inner <g> is what we scale/fade. Draw content around (0,0).
function node(cx, cy, parent) { const g = sv('g', { transform: `translate(${cx},${cy})` }, parent); const i = sv('g', {}, g); gsap.set(i, { autoAlpha: 0, svgOrigin: '0 0' }); return { g, i, x: cx, y: cy }; }
function txt(parent, x, y, s, size, fill, o = {}) { return sv('text', Object.assign({ x, y, 'font-size': size, fill, 'text-anchor': o.anchor || 'middle', 'font-family': o.mono ? "'SF Mono',Menlo,monospace" : "'PingFang SC',sans-serif", 'font-weight': o.w || 700, 'dominant-baseline': 'central' }, o.attrs || {}), parent, s); }

// timeline primitives
function show(el, t, d = 0.35, from = {}, to = {}) { TL.fromTo(el, Object.assign({ autoAlpha: 0 }, from), Object.assign({ autoAlpha: 1, duration: d, ease: 'power2.out' }, to), t); }
function hide(el, t, d = 0.3, to = {}) { TL.to(el, Object.assign({ autoAlpha: 0, duration: d, ease: 'power2.in' }, to), t); }
function pop(el, t, o = {}) { TL.fromTo(el, { autoAlpha: 0, scale: o.from == null ? 0.4 : o.from }, { autoAlpha: 1, scale: o.to || 1, duration: o.d || 0.5, ease: o.ease || 'back.out(2.2)' }, t); }
function unpop(el, t, d = 0.25) { TL.to(el, { autoAlpha: 0, scale: 0.5, duration: d, ease: 'back.in(2)' }, t); }
function pulse(el, t, s = 1.18, d = 0.36) { TL.to(el, { scale: s, duration: d * 0.4, ease: 'power2.out' }, t).to(el, { scale: 1, duration: d * 0.6, ease: 'elastic.out(1,0.5)' }, t + d * 0.4); }
function prog(el, t, d, f, ease = 'none') { PROGS.push(f); TL.to(el, { prog: { id: PROGS.length - 1 }, duration: d, ease }, t); }
function typeText(el, text, t, d) { prog(el, t, d, (e, p) => { e.textContent = text.slice(0, Math.round(p * text.length)); }); }
function count(el, to, t, d, fmt) { prog(el, t, d, (e, p) => { e.textContent = (fmt || (v => Math.round(v).toLocaleString('en-US')))(to * p); }, 'power2.out'); }
function draw(path, t, d, ease = 'power2.inOut') { const L = path.getTotalLength(); path.style.strokeDasharray = L; path.style.strokeDashoffset = L; TL.fromTo(path, { strokeDashoffset: L, autoAlpha: 1 }, { strokeDashoffset: 0, duration: d, ease }, t); }
function shake(t, amp = 22, d = 0.5) { const el = document.getElementById('shake'); prog(el, t, d, (e, p) => { const k = (1 - p) * amp, w = p * d * 46; e.style.transform = `translate(${(Math.sin(w * 1.7) * k).toFixed(2)}px,${(Math.cos(w * 2.3) * k).toFixed(2)}px)`; }); }
function flash(t, a = 0.5, d = 0.4, id = 'flash') { TL.fromTo('#' + id, { opacity: a }, { opacity: 0, duration: d, ease: 'power2.out' }, t); }
// ring burst at svg point
function ring(x, y, t, color = C.amber, r = 70, parent) { const c = sv('circle', { cx: x, cy: y, r: 8, fill: 'none', stroke: color, 'stroke-width': 6 }, parent || FX); gsap.set(c, { autoAlpha: 0 }); TL.fromTo(c, { autoAlpha: 0.95, attr: { r: 8 }, strokeWidth: 7 }, { autoAlpha: 0, attr: { r }, strokeWidth: 1, duration: 0.6, ease: 'power2.out' }, t); }
function sparks(x, y, t, color = C.amber, n = 10, R = 90, parent) { for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2 + (i % 2) * 0.3, len = R * (0.6 + ((i * 37) % 10) / 20); const l = sv('line', { x1: x, y1: y, x2: x, y2: y, stroke: color, 'stroke-width': 4, 'stroke-linecap': 'round' }, parent || FX); gsap.set(l, { autoAlpha: 0 }); TL.fromTo(l, { autoAlpha: 1, attr: { x1: x + Math.cos(a) * 10, y1: y + Math.sin(a) * 10, x2: x + Math.cos(a) * 22, y2: y + Math.sin(a) * 22 } }, { autoAlpha: 0, attr: { x1: x + Math.cos(a) * len, y1: y + Math.sin(a) * len, x2: x + Math.cos(a) * (len + 4), y2: y + Math.sin(a) * (len + 4) }, duration: 0.5, ease: 'power3.out' }, t); } }

// ---------- HUD ----------
const CHAPTERS = [[1, 3, '号没了'], [4, 8, '一封信怎么走'], [9, 15, '哪里会出事'], [16, 18, '我怎么堵'], [19, 19, '凭什么信']];
(function hudBuild() {
  const pg = document.getElementById('prog');
  CHAPTERS.forEach(([a, b, name], i) => {
    const seg = h('i', '', pg), bar = h('b', '', seg), t0 = S(a), t1 = i === CHAPTERS.length - 1 ? D.total : E(b);
    TL.fromTo(bar, { scaleX: 0 }, { scaleX: 1, duration: t1 - t0, ease: 'none' }, t0);
    const chip = h('div', 'chip', hud, `<em>0${i + 1}</em>${name}`);
    show(chip, t0 + 0.05, 0.4, { x: -24 }, { x: 0 }); if (i < CHAPTERS.length - 1) hide(chip, t1 - 0.25, 0.25, { x: 24 });
  });
  D.shots.forEach(s => s.subs.forEach(u => {
    const e = h('div', 'sub', hud, `<span>${u.text}</span>`), t0 = s.vo + u.t0 - 0.04, t1 = s.vo + u.t1;
    TL.fromTo(e, { autoAlpha: 0, y: 14 }, { autoAlpha: 1, y: 0, duration: 0.14, ease: 'power2.out' }, t0);
    TL.to(e, { autoAlpha: 0, duration: 0.08 }, Math.max(t0 + 0.2, t1 - 0.06));
  }));
})();
const KEY = /(IPv4|IPv6|IP|DNS|WebRTC|系统代理|运营商|隧道|出口|回落|防火墙)/g;
function caption(n, t, o = {}) {
  const e = h('div', 'cap', hud, (o.text || shot(n).caption).replace(/　/g, '<br>').replace(KEY, '<b>$1</b>') + '<u></u>');
  e.dataset.n = n; const u = e.querySelector('u'), end = o.end || E(n); t = Math.min(t, end - 1.5);
  TL.fromTo(e, { autoAlpha: 0, y: 40, scale: 0.92 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.5, ease: 'back.out(1.8)' }, t);
  TL.fromTo(u, { scaleX: 0 }, { scaleX: 1, duration: 0.45, ease: 'power3.out' }, t + 0.18);
  TL.to(e, { autoAlpha: 0, y: -20, duration: 0.28, ease: 'power2.in' }, end - 0.3);
  sfx(t, o.sfx || 'caption', 0.8); return e;
}
function corner(text, t0, t1) { const e = h('div', 'corner', hud, text); show(e, t0, 0.3); hide(e, t1 - 0.3, 0.3); return e; }

function css(str) { const e = document.createElement('style'); e.textContent = str; document.head.appendChild(e); }
function setText(el, t, text) { prog(el, t, 0.001, (e, p) => { if (p > 0) e.textContent = text; }); }
function colorTo(el, t, props, d = 0.25) { TL.to(el, Object.assign({ duration: d }, props), t); }
const TOPG = () => window._top || (window._top = sv('g', {}, world));
