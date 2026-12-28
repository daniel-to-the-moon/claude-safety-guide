// The cast: Q-version characters on a flat dark stage. Everything is built from a few primitives plus a face.
Object.assign(C, { green: '#34D9A0', red: '#FF6B7A', amber: '#FFC857', ink: '#1B1C2A', paper: '#FBF1E2', claude: '#D97757', panel: '#2A2C42' });
const cam = sv('g', {}); gsap.set(cam, { svgOrigin: '0 0' });
const L_route = sv('g', {}, cam), L_tun = sv('g', {}, cam), L_node = sv('g', {}, cam), L_let = sv('g', {}, cam), L_tunF = sv('g', {}, cam), L_tag = sv('g', {}, cam), FX = sv('g', {}, cam);
sv('defs', {}, world).innerHTML = '<filter id="blur" filterUnits="userSpaceOnUse" x="560" y="960" width="480" height="440"><feGaussianBlur stdDeviation="14"/></filter><filter id="blurS" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="14"/></filter><clipPath id="capClip"><circle cx="223" cy="142" r="57"/></clipPath>';
const tw = (s, fs) => [...s].reduce((a, c) => a + (c.charCodeAt(0) > 0x2E7F ? fs : fs * 0.6), 0);

// ---- actors: g = position, b = idle bob, i = what gets scaled / faded ----
const ACT = [];
function actor(x, y, amp = 4, parent) { const g = sv('g', { transform: `translate(${x},${y})` }, parent || L_node), b = sv('g', {}, g), i = sv('g', {}, b); gsap.set(i, { autoAlpha: 0, svgOrigin: '0 0' }); const a = { g, b, i, x, y, amp }; if (amp) ACT.push(a); return a; }
function jump(a, t, hgt = 26) { TL.to(a.i, { y: -hgt, duration: 0.14, ease: 'power2.out' }, t); TL.to(a.i, { y: 0, duration: 0.36, ease: 'bounce.out' }, t + 0.14); }
// ---- faces: eyes (blink) + mouth, one group per mood ----
const MOODS = {
  // default look: heavy half-closed eyes glancing sideways, a lopsided smirk and one raised brow (cheeky, not cute)
  happy: s => [[-1, 1].map(d => `<path d="M${d * s - s * .14} 0 a${s * .4} ${s * .4} 0 0 0 ${s * .8} 0Z"/><path d="M${d * s - s * .62} 0 H${d * s + s * .7}" stroke-width="${s * .22}"/>`).join(''), `<path d="M${-s * .55} ${s * 1.15} Q${s * .25} ${s * 1.5} ${s * .9} ${s * .95}"/><path d="M${s * .4} ${-s * .7} L${s * 1.6} ${-s * 1.05}"/>`],
  // the plain face, for the one character that is not up to anything
  calm: s => [`<circle cx="${-s}" r="${s * .22}"/><circle cx="${s}" r="${s * .22}"/>`, `<path d="M${-s * .4} ${s * .74} Q0 ${s * .96} ${s * .4} ${s * .74}"/>`],
  shock: s => [`<circle cx="${-s}" r="${s * .36}"/><circle cx="${s}" r="${s * .36}"/>`, `<ellipse cy="${s * .9}" rx="${s * .26}" ry="${s * .36}" fill="currentColor" stroke="none"/><path d="M${-s * 1.45} ${-s * .8} L${-s * .6} ${-s * .98} M${s * .6} ${-s * .98} L${s * 1.45} ${-s * .8}"/>`],
  sad: s => [`<path d="M${-s * 1.5} 0 H${-s * .5} M${s * .5} 0 H${s * 1.5}" stroke-width="${s * .21}"/><circle cx="${-s}" cy="${s * .2}" r="${s * .2}"/><circle cx="${s}" cy="${s * .2}" r="${s * .2}"/>`, `<path d="M${-s * .5} ${s * 1.0} Q${-s * .2} ${s * .7} 0 ${s * .92} Q${s * .25} ${s * 1.12} ${s * .5} ${s * .86}"/>`],
  // the "you can't do anything about me" face: a wink, one cocked brow and an open lopsided grin
  sly: s => [`<path fill="none" d="M${-s * 1.55} ${-s * .1} Q${-s} ${s * .4} ${-s * .45} ${-s * .1}"/><path d="M${s * .86} 0 a${s * .4} ${s * .4} 0 0 0 ${s * .8} 0Z"/><path d="M${s * .38} 0 H${s * 1.7}" stroke-width="${s * .22}"/><path d="M${s * .4} ${-s * .7} L${s * 1.6} ${-s * 1.15}"/>`, `<path d="M${-s * .75} ${s * 1.2} Q${s * .15} ${s * 1.4} ${s * .8} ${s * 1.05} Q${s * .8} ${s * 1.9} ${s * .05} ${s * 1.88} Q${-s * .55} ${s * 1.8} ${-s * .75} ${s * 1.2}Z" fill="currentColor"/>`],
  sleep: s => [`<path d="M${-s * 1.5} 0 H${-s * .5} M${s * .5} 0 H${s * 1.5}" stroke-width="${s * .21}"/>`, `<ellipse cy="${s * .95}" rx="${s * .2}" ry="${s * .16}" fill="currentColor" stroke="none"/>`],
  angry: s => [`<circle cx="${-s}" cy="${s * .15}" r="${s * .24}"/><circle cx="${s}" cy="${s * .15}" r="${s * .24}"/><path d="M${-s * 1.5} ${-s * .6} L${-s * .5} ${-s * .2} M${s * 1.5} ${-s * .6} L${s * .5} ${-s * .2}"/>`, `<path d="M${-s * .45} ${s * .95} H${s * .45}"/>`],
};
function face(p, x, y, s, col, moods = ['happy', 'shock']) {
  const g = sv('g', { transform: `translate(${x},${y})`, color: col }, p), m = {};
  moods.forEach((kk, i) => { const [k, dr] = kk.split(':'), [e, mo] = MOODS[dr || k](s); m[k] = sv('g', { fill: 'currentColor', stroke: 'currentColor', 'stroke-width': s * 0.17, 'stroke-linecap': 'round' }, g); m[k].innerHTML = `<g class="eyes" stroke-width="${e.includes('<path') ? s * 0.17 : 0}">${e}</g><g fill="none">${mo}</g>`; gsap.set(m[k], { autoAlpha: i ? 0 : 1 }); });
  return { set(t, k) { Object.keys(m).forEach(q => TL.to(m[q], { autoAlpha: q === k ? 1 : 0, duration: 0.01 }, t)); } };
}
// speech bubble: one line, pops over a character
function bubble(x, y, text, t0, t1, o = {}) { const n = node(x, y, FX), w = tw(text, 34) + 50, c = o.col || '#fff', tx = Math.max(32 - w / 2, Math.min(w / 2 - 32, o.tx || 0));
  sv('path', { d: 'M-11 30 L0 54 L15 30Z', fill: c, transform: `translate(${tx},0)` }, n.i);
  sv('rect', { x: -w / 2, y: -33, width: w, height: 66, rx: 33, fill: c }, n.i); txt(n.i, 0, 1, text, 34, o.ink || C.ink, { w: 800 });
  pop(n.i, t0, { d: 0.35 }); unpop(n.i, t1, 0.2); sfx(t0, 'pop', 0.5); return n; }
// the one label style for professional terms
function tag(x, y, text, parent, wx, wy) { const n = node(x, y, parent || L_tag), w = tw(text, 30) + 40;
  sv('rect', { x: -w / 2, y: -21, width: w, height: 50, rx: 13, fill: '#C48A1E' }, n.i); sv('rect', { x: -w / 2, y: -27, width: w, height: 50, rx: 13, fill: C.amber }, n.i); txt(n.i, 0, -1, text, 30, C.ink, { w: 900 });
  n.wx = wx == null ? x : wx; n.wy = wy == null ? y : wy; return n; }
function tagIn(n, t) { pop(n.i, t, { ease: 'back.out(2.6)' }); ring(n.wx, n.wy, t, C.amber, 90); sfx(t, 'ding', 0.9); }

// ---- routes ----
function route(d) { const p = sv('path', { d, fill: 'none', stroke: '#6A6E8C', 'stroke-width': 7, 'stroke-linecap': 'round', 'stroke-dasharray': '0.1 20' }, L_route); gsap.set(p, { autoAlpha: 0 }); return p; }
const R = { direct: route('M 540 1120 L 540 730'), toIsp: route('M 392 1250 L 262 1250 Q 180 1250 180 1168'), isp: route('M 180 836 C 180 760 205 700 262 690'),
  tun: route('M 688 1250 L 818 1250 Q 900 1250 900 1168 L 900 1096'), exit: route('M 900 836 C 900 760 875 700 818 690') };
R.tun.setAttribute('stroke', 'none');
// ---- tunnel: a sealed green pipe that can be revealed and broken in the middle ----
const tunB = sv('g', {}, L_tun), tunF = sv('g', {}, L_tunF); gsap.set([tunB, tunF], { autoAlpha: 0 });
const tp = (p, st, w, ex) => sv('path', Object.assign({ d: R.tun.getAttribute('d'), fill: 'none', stroke: st, 'stroke-width': w }, ex || {}), p);
const tunGlow = tp(tunB, C.green, 92, { filter: 'url(#blur)', opacity: 0.4 }), tunParts = [tp(tunB, '#17805F', 78), tp(tunB, '#102A33', 56), tp(tunF, 'rgba(52,217,160,.22)', 56)];
const tunFlow = tp(tunF, '#9DF5D4', 4, { 'stroke-dasharray': '10 26' }), TLEN = tunParts[0].getTotalLength();
const BRK = tunParts[0].getPointAtLength(TLEN * 0.62), brk = node(BRK.x, BRK.y, FX); sv('circle', { r: 30, fill: C.red }, brk.i); sv('path', { d: 'M-12 -12 L12 12 M12 -12 L-12 12', stroke: '#fff', 'stroke-width': 8, 'stroke-linecap': 'round' }, brk.i);
function tunSet(a, g) { const d = a < 1 ? `${a * TLEN} ${TLEN * 2}` : `${TLEN * 0.62 - g} ${2 * g} ${TLEN}`, off = a < 1 || g > 1, dead = a >= 1 && g > 1; tunParts.forEach(p => { p.style.strokeDasharray = d; }); tunParts[0].style.stroke = dead ? '#6E7290' : '#17805F'; tunParts[1].style.stroke = dead ? '#2A2C42' : '#102A33'; tunParts[2].style.opacity = dead ? 0 : 1; tunGlow.style.opacity = dead ? 0 : off ? 0.12 : 0.4; tunFlow.style.opacity = off ? 0 : 0.8; }
tunSet(1, 0);
function tunGap(t, d, from, to, ease = 'power3.out') { prog(tunB, t, d, (e, p) => tunSet(1, from + (to - from) * p), ease); }

// ---- the computer ----
const pc = actor(540, 1240, 4); (g => {
  sv('ellipse', { cx: 0, cy: 134, rx: 170, ry: 13, fill: '#000', opacity: 0.28 }, g);
  sv('rect', { x: -24, y: 86, width: 48, height: 30, fill: '#6C74C9' }, g); sv('rect', { x: -90, y: 110, width: 180, height: 22, rx: 11, fill: '#8189E0' }, g);
  pc.hands = [-1, 1].map(d => sv('circle', { cx: d * 156, cy: 30, r: 22, fill: '#A9B1FF' }, g));
  sv('rect', { x: -150, y: -112, width: 300, height: 204, rx: 36, fill: '#A9B1FF' }, g);
  sv('path', { d: 'M96 -112 H114 A36 36 0 0 1 150 -76 V56 A36 36 0 0 1 114 92 H96Z', fill: '#8E96EE' }, g);
  sv('rect', { x: -126, y: -90, width: 236, height: 150, rx: 22, fill: '#20223A' }, g);
  pc.faceG = sv('g', {}, g); pc.face = face(pc.faceG, -8, -30, 28, '#BFEFFF', ['happy', 'shock', 'sad', 'sly', 'sleep']);
  pc.vm = sv('g', { transform: 'translate(-8,-15)' }, g);
  sv('circle', { cx: 127, cy: 72, r: 6, fill: C.green }, g); txt(g, 0, 152, '你的电脑', 25, '#C9CBE0', { w: 700 });
})(pc.i);
// the logo's capsule + pixel creature, reused as the "small room" (VM) and on the end card
function cabinIcon(p, s) { const g = sv('g', { transform: `scale(${s}) translate(-223,-116)` }, p), cap = sv('rect', { x: 163, y: 30, width: 120, height: 172, rx: 60, fill: '#E3F2FD', stroke: '#F2F9FE', 'stroke-width': 2 }, g), cr = sv('g', { fill: '#CC7B5E' }, g);
  cr.innerHTML = '<rect x="182" y="92" width="82" height="54"/><rect x="172" y="113" width="102" height="21"/><rect x="190" y="146" width="12" height="12"/><rect x="208" y="146" width="12" height="12"/><rect x="228" y="146" width="12" height="12"/><rect x="244" y="146" width="12" height="12"/><rect x="196" y="104" width="10" height="11" fill="#20496B"/><rect x="240" y="104" width="10" height="11" fill="#20496B"/>';
  const sea = sv('path', { d: 'M184 164 Q223 142 262 164 L262 202 L184 202Z', fill: '#91D1F8', 'clip-path': 'url(#capClip)' }, g); return { g, cap, cr, sea }; }
const vm = cabinIcon(pc.vm, 0.78); gsap.set([vm.cap, vm.cr, vm.sea], { autoAlpha: 0 });

// ---- Claude and the tray of letters it has received ----
const claude = actor(540, 455, 5); (g => {
  sv('ellipse', { cx: 0, cy: 124, rx: 132, ry: 12, fill: '#000', opacity: 0.28 }, g);
  sv('rect', { x: -128, y: -112, width: 256, height: 226, rx: 70, fill: C.paper }, g);
  sv('path', { d: 'M62 -112 A70 70 0 0 1 128 -42 V44 A70 70 0 0 1 62 114Z', fill: '#EBDAC0' }, g);
  for (let k = 0; k < 6; k++) sv('rect', { x: -5, y: -30, width: 10, height: 60, rx: 5, fill: C.claude, transform: `translate(0,-58) rotate(${k * 30})` }, g);
  claude.face = face(g, 0, 6, 22, '#4A2E26', ['happy:calm', 'shock', 'sad']);
  txt(g, 0, 80, 'Claude', 38, '#4A2E26', { w: 700, attrs: { 'font-family': "Georgia,'Times New Roman',serif" } });
})(claude.i);
pc.tilt = 2.2;
const trayG = sv('g', {}, L_node); gsap.set(trayG, { autoAlpha: 0 });
sv('rect', { x: 250, y: 610, width: 580, height: 150, rx: 26, fill: C.panel }, trayG); txt(trayG, 540, 634, 'Claude 收到的信', 24, '#C9CBE0', { w: 700 });
const tray = []; for (let k = 0; k < 6; k++) { sv('rect', { x: 268 + k * 92, y: 654, width: 84, height: 94, rx: 12, fill: '#1B1C2A' }, trayG);
  const n = node(310 + k * 92, 690, L_tag), g = n.i; sv('rect', { x: -30, y: -22, width: 60, height: 42, rx: 8, fill: C.paper }, g); sv('path', { d: 'M-30 -16 L0 4 L30 -16', fill: 'none', stroke: '#E2D2B8', 'stroke-width': 4, 'stroke-linecap': 'round' }, g);
  n.bar = sv('rect', { x: -30, y: 12, width: 60, height: 8, rx: 4, fill: C.green }, g); n.t = txt(g, 0, 40, '出口', 26, C.green, { w: 800 }); tray.push(n); }
function trayAdd(k, t, home) { const n = tray[k], c = home ? C.red : C.green; TL.to([n.bar, n.t], { fill: c, duration: 0.01 }, t - 0.02); setText(n.t, t - 0.02, home ? '你家' : '出口'); pop(n.i, t, { d: 0.35 }); sfx(t, home ? 'warn' : 'ok', 0.7, k); }
function trayClear(ks, t) { ks.forEach(k => unpop(tray[k].i, t, 0.2)); }

// ---- two mailboxes: the ISP (red) and the exit (green) ----
function mailbox(x, y, col, dk, moods) { const n = actor(x, y, 3), g = n.i;
  sv('ellipse', { cx: 0, cy: 142, rx: 100, ry: 11, fill: '#000', opacity: 0.28 }, g); sv('rect', { x: -16, y: 96, width: 32, height: 46, fill: dk }, g);
  sv('path', { d: 'M-82 100 V-28 A82 82 0 0 1 82 -28 V100Z', fill: col }, g); sv('path', { d: 'M34 -103 A82 82 0 0 1 82 -28 V100 H34Z', fill: dk, opacity: 0.4 }, g);
  sv('rect', { x: -92, y: 90, width: 184, height: 22, rx: 11, fill: dk }, g); sv('rect', { x: -48, y: -56, width: 96, height: 18, rx: 9, fill: '#1B1C2A', opacity: 0.8 }, g);
  n.face = face(g, 0, -6, 17, '#1B1C2A', moods || ['happy', 'shock', 'sly']); return n; }
const isp = mailbox(180, 950, '#FF6B7A', '#B93A52'), exitN = mailbox(900, 950, '#34D9A0', '#14805F', ['happy:calm', 'shock', 'sly']); isp.tilt = 2;
// the computer's shrug: both hands up, palms out
function pcShrug(t0, t1) { pc.hands.forEach((hd, k) => { TL.to(hd, { y: -150, x: (k ? 1 : -1) * 30, duration: 0.22, ease: 'back.out(2.5)' }, t0); TL.to(hd, { y: 0, x: 0, duration: 0.25, ease: 'power2.inOut' }, t1); }); }
const T_isp = tag(0, 58, '运营商', isp.b, 180, 1008), T_exit = tag(0, 58, '出口', exitN.b, 900, 1008), T_tun = tag(790, 1330, '隧道'), T_fb = tag(104, 1264, '回落'), T_vm = tag(540, 1084, '虚拟机'), T_fw = tag(180, 1274, '防火墙');
// ---- door plates ----
function plate(y, label, addr) { const n = node(200, y, L_tag); sv('rect', { x: -140, y: -25, width: 280, height: 50, rx: 12, fill: C.panel }, n.i); txt(n.i, -122, 1, label, 23, C.amber, { anchor: 'start', w: 800, mono: true }); txt(n.i, -48, 1, addr, 24, '#fff', { anchor: 'start', w: 600, mono: true });
  n.strike = sv('line', { x1: -132, y1: 0, x2: 132, y2: 0, stroke: C.red, 'stroke-width': 7, 'stroke-linecap': 'round' }, n.i); gsap.set(n.strike, { autoAlpha: 0 }); return n; }
const P4 = plate(1336, 'IPv4', '203.0.113.5'), P6 = plate(1394, 'IPv6', '2001:db8::5');
// ---- firewall: a grumpy brick wall on the road to the ISP ----
const wall = actor(180, 1190, 0, L_tag); (g => { sv('rect', { x: -100, y: -42, width: 200, height: 84, rx: 12, fill: '#F08A5D' }, g);
  sv('path', { d: 'M-100 -14H100M-100 14H100M-50 -42V-14M0 -42V-14M50 -42V-14M-75 -14V14M-25 -14V14M25 -14V14M75 -14V14M-50 14V42M0 14V42M50 14V42', stroke: '#B9502F', 'stroke-width': 5, fill: 'none' }, g);
  wall.face = face(g, 0, -6, 15, '#3A160B', ['angry']); })(wall.i);
// ---- the address book ----
const book = actor(850, 1160, 4); (g => { sv('ellipse', { cx: 0, cy: 96, rx: 110, ry: 10, fill: '#000', opacity: 0.28 }, g);
  sv('rect', { x: -100, y: -84, width: 200, height: 172, rx: 18, fill: '#7FA8FF' }, g); sv('rect', { x: -100, y: -84, width: 34, height: 172, rx: 14, fill: '#5A82DD' }, g); sv('rect', { x: -52, y: 46, width: 136, height: 26, rx: 8, fill: '#fff' }, g);
  txt(g, 16, 59, '地址簿', 25, '#3A4F8A', { w: 800 }); book.face = face(g, 16, -22, 20, '#1E2B55', ['happy:calm']);
  sv('path', { d: 'M-22 -22 a18 18 0 1 0 36 0 a18 18 0 1 0 -36 0 M18 -22 a18 18 0 1 0 36 0 a18 18 0 1 0 -36 0 M14 -22 h4', fill: 'none', stroke: '#1E2B55', 'stroke-width': 5 }, g); })(book.i);
const T_dns = tag(16, -118, 'DNS', book.b, 866, 1042);

// ---- letters: little envelopes with a face and feet ----
function letter(col = C.green) { const n = actor(-300, -300, 0, L_let), g = n.i;
  n.glow = sv('circle', { r: 60, fill: col, opacity: 0.3, filter: 'url(#blurS)' }, g);
  [-1, 1].forEach(d => sv('rect', { x: d * 20 - 6, y: 28, width: 12, height: 15, rx: 6, fill: '#CDBB9E' }, g));
  sv('rect', { x: -48, y: -33, width: 96, height: 66, rx: 12, fill: C.paper }, g); sv('path', { d: 'M-48 -27 L0 -8 L48 -27', fill: 'none', stroke: '#E2D2B8', 'stroke-width': 5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
  n.stripe = sv('rect', { x: -48, y: 22, width: 96, height: 11, rx: 5.5, fill: col }, g); n.face = face(g, 0, 2, 12, '#5B4636', ['happy:calm', 'shock']);
  n.chip = sv('g', {}, g); gsap.set(n.chip, { autoAlpha: 0, svgOrigin: '0 0' }); n.chipR = sv('rect', { x: -60, y: -90, width: 120, height: 46, rx: 13, fill: col }, n.chip); n.chipT = txt(n.chip, 0, -66, '', 27, C.ink, { w: 800 });
  const put = (e, x, y) => e.setAttribute('transform', `translate(${x.toFixed(2)},${y.toFixed(2)})`);
  n.along = (path, t, d, o = {}) => { const Lg = path.getTotalLength(), a = o.from || 0, b = o.to == null ? 1 : o.to, hop = o.hop == null ? 9 : o.hop; prog(n.g, t, d, (e, p) => { const q = path.getPointAtLength((a + (b - a) * p) * Lg); put(e, q.x, q.y - Math.abs(Math.sin(p * d * 9)) * hop); }, o.ease || 'power1.inOut'); return n; };
  n.move = (x0, y0, x1, y1, t, d, ease = 'power2.inOut') => { prog(n.g, t, d, (e, p) => put(e, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p - Math.abs(Math.sin(p * d * 9)) * 7), ease); return n; };
  n.color = (t, c) => { TL.to([n.stripe, n.glow, n.chipR], { fill: c, duration: 0.2 }, t); return n; };
  n.setChip = (t, text, c) => { const w = tw(text, 27) + 30; n.chipR.setAttribute('x', -w / 2); n.chipR.setAttribute('width', w); n.chipR.setAttribute('fill', c || col); n.chipT.textContent = text; TL.fromTo(n.chip, { autoAlpha: 0, scale: 0.5 }, { autoAlpha: 1, scale: 1, duration: 0.3, ease: 'back.out(2.4)' }, t); return n; };
  n.in = (t, d = 0.25) => { pop(n.i, t, { d, from: 0.2 }); return n; }; n.out = (t, d = 0.16) => { TL.to(n.i, { autoAlpha: 0, scale: 0.3, duration: d, ease: 'power2.in' }, t); return n; };
  return n; }
function sendTunnel(t, o = {}) { const l = letter(), d1 = o.d1 || 1.0, d2 = o.d2 || 0.7; l.in(t).along(R.tun, t, d1, { hop: 0, to: 0.9 }).along(R.exit, t + d1 + 0.1, d2).out(t + d1 + 0.1 + d2 - 0.15); if (o.chip) l.setChip(t + 0.1, o.chip); return { l, arrive: t + d1 + 0.1 + d2 }; }
function sendIsp(t, o = {}) { const l = letter(C.red), d1 = o.d1 || 0.9, d2 = o.d2 || 0.7; l.in(t).along(R.toIsp, t, d1).along(R.isp, t + d1 + 0.1, d2).out(t + d1 + 0.1 + d2 - 0.15); if (o.chip) l.setChip(t + 0.1, o.chip); return { l, arrive: t + d1 + 0.1 + d2 }; }

// ---- camera + idle life (bob, blink, flow in the tunnel) ----
function dim(t, a, d = 0.4) { TL.to(cam, { opacity: a, duration: d, ease: 'power2.inOut' }, t); }
function camTo(t, d, scale, fx, fy, tx = 540, ty = 860) { TL.to(cam, { scale, x: tx - fx * scale, y: ty - fy * scale, duration: d, ease: 'power3.inOut' }, t); }
let EYES = null;
prog(L_node, 0, D.total, (e, p) => { const t = p * D.total; ACT.forEach((a, k) => a.b.setAttribute('transform', `translate(0,${(Math.sin(t * 2.3 + k * 1.7) * a.amp).toFixed(2)}) rotate(${(Math.sin(t * 1.3 + k * 2.1) * (a.tilt || 0)).toFixed(2)})`));
  EYES = EYES || [...document.querySelectorAll('.eyes')]; const bl = (t % 3.7) < 0.13 ? 0.12 : 1; EYES.forEach(x => x.setAttribute('transform', `scale(1,${bl})`)); pc.hands.forEach((hd, k) => hd.setAttribute('cy', (30 + Math.sin(t * 4.6 + k * 2.2) * 7).toFixed(2))); tunFlow.style.strokeDashoffset = (-t * 80).toFixed(1); });
