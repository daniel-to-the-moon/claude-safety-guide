// Shots 12-14 (system proxy vs the terminal, WebRTC, login) and 16 (a rule list vs a room with one door).
css(`
.notice{left:283px;top:780px;width:514px;height:92px;border-radius:20px;background:var(--paper);box-shadow:0 8px 0 #C9B594;color:#3D2A22;font:900 35px/1 var(--zh);display:flex;align-items:center;justify-content:center;gap:12px;white-space:nowrap}
.notice .pill{font-size:25px;padding:10px 14px;box-shadow:0 4px 0 var(--amberD)}
.row1{left:285px;top:772px;width:510px;height:112px;border-radius:20px;background:#fff;color:var(--ink);box-shadow:0 8px 0 #10111A;font:800 38px/56px var(--zh);padding:22px 26px 0;white-space:nowrap}
.row1 small{position:absolute;left:26px;top:4px;font:700 22px/30px var(--zh);color:#6A6E8C}
.row1 b{float:right;color:#D63A4C;font-weight:900}
.lst{left:60px;width:960px;border-radius:26px;background:var(--panel);box-shadow:0 12px 0 #14151F;padding:22px 32px 18px}
.lst h4{font:900 44px/62px var(--zh)}
.lst h4 em{font-style:normal;color:var(--amber)}
.lst p{font:800 42px/76px var(--zh);white-space:nowrap;display:flex;align-items:center}
.lst p i{font:800 29px/46px var(--zh);font-style:normal;width:96px;text-align:center;border-radius:10px;margin-right:18px;background:#4B4F7A}
.lst p i.w{background:#7FC8FF;color:var(--ink)}
.lst p i.t{background:var(--green);color:#06281C}
.lst p span{margin-left:auto;font-weight:900}
.lst p .g{color:var(--green)}
.lst p .r{color:var(--red)}
.bl{position:absolute;left:60px;width:960px;border-radius:24px;background:#fff;box-shadow:0 14px 0 #10111A}
.bl .url{position:absolute;left:0;right:0;top:0;height:58px;border-radius:24px 24px 0 0;background:#E4E6EE;color:#3A3D55;font:700 26px/58px var(--mono);text-align:center}
.bl .in{position:absolute;left:0;right:0;top:58px;bottom:0;overflow:hidden;border-radius:0 0 24px 24px}
.bl img{position:absolute;left:0;width:960px}
.blm{position:absolute;left:8px;right:8px;border:6px solid;border-radius:12px;box-sizing:border-box}
.blm span{position:absolute;right:10px;top:50%;margin-top:-24px;font:900 27px/48px var(--zh);color:#10111A;padding:0 16px;border-radius:10px;white-space:nowrap}
.trn{position:absolute;left:60px;right:60px;top:1368px;text-align:center;font:900 44px/1.3 var(--zh);white-space:nowrap}
.trn b{color:var(--red)}
#room{left:0;right:0;top:520px;height:640px;text-align:center}
#room svg{position:absolute;left:420px;top:0;width:240px;height:348px;overflow:visible}
#room h2{position:absolute;left:0;right:0;top:410px;font:900 80px/1.25 var(--zh)}
#room h2 b{color:var(--amber)}
`);
const ALL = [0, 1, 2, 3, 4, 5];
// A close-up of a real page (assets/bl-*.png, made by tools/blreal.js) with rows that can be circled one by one.
function blCard(name, top, o = {}) { const b = BL[name], k = 960 / BL.w, y0 = o.crop || 0, U = 58, e = h('div', 'bl', overlay, `<div class="url">${o.url}</div><div class="in"><img src="assets/bl-${name}.png" style="top:${-y0 * k}px"></div>`, `top:${top}px;height:${U + (b.h - y0) * k}px`);
  e.mark = (key, col, label, t) => { const r = b.r.find(x => x.k === key) || b.r.find(x => x.k.includes(key)), m = h('div', 'blm', e, label ? `<span style="background:${col}">${label}</span>` : '', `top:${U + (r.y - y0) * k - 5}px;height:${r.h * k + 8}px;border-color:${col}`); gsap.set(m, { autoAlpha: 0 }); TL.fromTo(m, { autoAlpha: 0, scale: 1.06 }, { autoAlpha: 1, scale: 1, duration: 0.25, ease: 'back.out(2)' }, t); return m; };
  return e; }
// three small characters: the browser, the terminal, and the browser's built-in phone (WebRTC)
const web = actor(380, 1030, 3); (g => {
  sv('ellipse', { cx: 0, cy: 60, rx: 60, ry: 8, fill: '#000', opacity: 0.28 }, g); sv('circle', { r: 54, fill: '#7FC8FF' }, g);
  sv('path', { d: 'M20 -50 A54 54 0 0 1 20 50 A70 70 0 0 0 20 -50Z', fill: '#5AA6E0' }, g);
  web.face = face(g, -4, -4, 15, '#12305A', ['happy:calm', 'shock', 'sly']); txt(g, 0, 78, '浏览器', 25, '#C9CBE0', { w: 700 });
})(web.i);
const cli = actor(700, 1030, 3); (g => {
  sv('ellipse', { cx: 0, cy: 60, rx: 66, ry: 8, fill: '#000', opacity: 0.28 }, g); sv('rect', { x: -62, y: -50, width: 124, height: 100, rx: 18, fill: '#4B4F7A' }, g);
  sv('rect', { x: -54, y: -28, width: 108, height: 70, rx: 10, fill: '#12131C' }, g); [-44, -30, -16].forEach(x => sv('circle', { cx: x, cy: -39, r: 4.5, fill: '#A9ADC8' }, g));
  cli.face = face(g, 0, 2, 13, '#34D9A0', ['happy', 'sly', 'shock']); cli.tilt = 3; txt(g, 0, 78, '终端', 25, '#C9CBE0', { w: 700 });
})(cli.i);
const tel = actor(540, 972, 3); (g => { g = sv('g', { transform: 'scale(.86)' }, g);
  sv('rect', { x: -6, y: -72, width: 12, height: 30, rx: 6, fill: '#E08A3C' }, g); sv('rect', { x: -34, y: -52, width: 68, height: 104, rx: 16, fill: '#FFB86B' }, g);
  sv('rect', { x: -24, y: -40, width: 48, height: 58, rx: 8, fill: '#3D2A22' }, g); tel.face = face(g, 0, -14, 9, '#FFE3BF', ['happy', 'sly']); tel.tilt = 4; sv('circle', { cx: 0, cy: 34, r: 8, fill: '#E08A3C' }, g);
})(tel.i);
const T_rtc = tag(540, 1062, 'WebRTC');
(function shots12to14() {
  // --- 12: the system proxy is a notice; the browser obeys, the terminal does not read it
  const t12 = S(12); trayClear(ALL, t12 + 0.1); unpop(T_fb.i, t12 + 0.1, 0.2);
  const tW = W(12, '浏览器') - 0.1, tC = W(12, '终端') - 0.1; pop(web.i, tW, { d: 0.45 }); sfx(tW, 'pop', 0.9); pop(cli.i, tC, { d: 0.45 }); sfx(tC, 'pop', 0.9, 1);
  const nt = h('div', 'notice', overlay, '告示：寄信请走隧道<span class="pill">系统代理</span>'), pl = nt.querySelector('.pill'); gsap.set(pl, { autoAlpha: 0 });
  const tN = W(12, '告示') - 0.25; show(nt, tN, 0.4, { y: -60, rotation: -4 }, { y: 0, rotation: 0, ease: 'back.out(1.8)' }); sfx(tN, 'paper', 0.9);
  const tS = W(12, '系统代理') - 0.05; TL.fromTo(pl, { autoAlpha: 0, scale: 2.2 }, { autoAlpha: 1, scale: 1, rotation: 5, duration: 0.3, ease: 'back.out(2.2)' }, tS); sfx(tS, 'ding', 0.9);
  const tY = W(12, '照办') - 0.3, a = sendTunnel(tY + 0.2, { chip: '浏览器', d1: 0.9, d2: 0.6 }); jump(web, tY, 18); bubble(380, 930, '收到！', tY, tY + 1.3); trayAdd(0, a.arrive - 0.05);
  const tX = W(12, '不看') - 0.25; cli.face.set(tX, 'sly'); bubble(650, 930, '啥告示？没看见～', tX, W(12, '官方') - 0.2, { tx: 50 }); sfx(tX, 'mute', 0.8);
  const tG = W(12, '直接') - 0.5, b = sendIsp(tG, { chip: '终端', d1: 0.9, d2: 0.6 }); sfx(tG, 'whoosh', 0.5); trayAdd(1, b.arrive - 0.05, true); claude.face.set(b.arrive, 'shock'); jump(claude, b.arrive, 16);
  caption(12, W(12, '运营商') + 0.2); hide(nt, E(12) - 0.3, 0.25, { y: -40 }); claude.face.set(E(12) - 0.1, 'happy'); cli.face.set(E(12) - 0.1, 'happy');
  // --- 13: WebRTC, the browser's built-in phone
  const t13 = S(13); trayClear([0, 1], t13 + 0.1);
  const tP = W(13, 'WebRTC') - 0.15; pop(tel.i, tP, { d: 0.45 }); jump(web, tP, 14); sfx(tP, 'pop', 0.9); tagIn(T_rtc, tP + 0.2);
  const tR = W(13, '电话') - 0.1; TL.fromTo(tel.i, { rotation: 0 }, { rotation: 9, duration: 0.07, yoyo: true, repeat: 7 }, tR); sfx(tR, 'alarm', 0.7); sfx(tR + 0.3, 'alarm', 0.7, 1);
  const tQ = W(13, '我在外面') - 0.1, tSo = W(13, '于是') - 0.1, tA = W(13, '报出') - 0.1, tK = W(13, '实测') - 0.1;
  bubble(540, 846, '我在外面是啥地址？', tQ, tSo - 0.1); const s = sendTunnel(tSo, { chip: 'IP：出口', d1: 0.9, d2: 0.6 }); trayAdd(0, s.arrive - 0.05);
  bubble(540, 846, '喂？我是 你家 IP', tA, tK - 0.15, { col: C.red }); tel.face.set(tA, 'sly'); web.face.set(tA, 'shock'); ring(540, 972, tA, C.red, 130); flash(tA, 0.2, 0.5, 'tint'); sfx(tA, 'warn', 0.9);
  const ck = blCard('webrtc', 290, { url: 'browserleaks.com/webrtc' }), tBack = W(13, '至于') - 0.25; dim(tK, 0, 0.3); show(ck, tK + 0.15, 0.45, { y: 80 }, { y: 0, ease: 'power3.out' }); sfx(tK + 0.15, 'whoosh', 0.7);
  corner('实测画面：浏览器只设了代理 · 地址已换成示例地址', tK + 0.4, tBack);
  const tRed = W(13, '标了红') - 0.1; ck.mark("doesn't match", C.red, '', tRed); sfx(tRed, 'buzz', 0.9); shake(tRed, 8, 0.3);
  const trn = h('div', 'trn', overlay, '页面的结论：WebRTC 的 IP <b>≠</b> 网页看到的 IP'); gsap.set(trn, { autoAlpha: 0 }); show(trn, tRed + 0.3, 0.3, { y: 20 }, { y: 0 }); hide(trn, tBack, 0.25);
  const tPu = W(13, 'WebRTC 的') - 0.05; ck.mark('Public IP Address', C.red, 'WebRTC 报的', tPu); sfx(tPu, 'warn', 0.8);
  const tVw = W(13, '网页看到') - 0.05; ck.mark('IPv4 Address', C.green, '网页看到的', tVw); sfx(tVw, 'ok', 0.8);
  caption(13, W(13, '开视频会议') + 1.0, { end: tK - 0.1 }); hide(ck, tBack, 0.3, { y: -60 }); dim(tBack + 0.1, 1, 0.3); unpop(tel.i, E(13) - 0.3, 0.2); unpop(T_rtc.i, E(13) - 0.3, 0.2); web.face.set(E(13) - 0.1, 'happy');
  // --- 14: logging in opens a web page; it leaves through whichever browser opened it
  const t14 = S(14); trayClear([0], t14 + 0.1);
  const tL = W(14, 'Claude Code') - 0.1; bubble(680, 930, '先登录一下', tL, W(14, '弹出') - 0.2, { tx: 20 }); jump(cli, tL, 14); sfx(tL, 'blip', 0.8);
  const tB = W(14, '弹出') - 0.1; bubble(400, 930, '点这里授权', tB, W(14, '就算') - 0.2, { col: C.amber, tx: -20 }); jump(web, tB, 18); sfx(tB, 'ding', 0.8);
  const x = sendTunnel(W(14, '就算') - 0.1, { chip: '终端', d1: 0.9, d2: 0.6 }); trayAdd(0, x.arrive - 0.05);
  const tI = W(14, '登录这一下') + 0.2, y = sendIsp(tI, { chip: '登录', d1: 1.0, d2: 0.7 }); sfx(tI, 'whoosh', 0.5); trayAdd(1, y.arrive - 0.05, true);
  const tE = W(14, '同一个账号') - 0.05; claude.face.set(tE, 'shock'); jump(claude, tE, 20); claudeSay('同一个人？', tE, E(14) - 0.35); ring(402, 690, tE, C.red, 100);
  caption(14, W(14, '两个 IP') + 0.2); [web, cli].forEach(c => unpop(c.i, E(14) - 0.3, 0.2)); claude.face.set(E(14) - 0.1, 'happy');
})();
(function shot16() {
  const t = S(16), row = (p, i, tt, s) => { gsap.set(p, { autoAlpha: 0 }); TL.fromTo(p, { autoAlpha: 0, x: -30 }, { autoAlpha: 1, x: 0, duration: 0.25 }, tt); sfx(tt, s, 0.6, i); };
  const rc = h('div', 'lst', overlay, '<h4>前面讲过的<em>口子</em></h4>' + [['w', '网页', 'WebRTC 报出你家的 IP'], ['w', '网页', '登录授权页走了别的路'], ['t', '终端', '不看系统代理，直走运营商'], ['', '都有', '隧道断开，信回落'], ['', '都有', 'IPv6 没进隧道']].map(([c, k, s]) => `<p><i class="${c}">${k}</i>${s}</p>`).join(''), 'top:300px');
  show(rc, t + 0.15, 0.4, { y: 60 }, { y: 0, ease: 'power3.out' }); sfx(t + 0.15, 'whoosh', 0.6); [...rc.querySelectorAll('p')].forEach((p, i) => row(p, i, t + 0.4 + i * 0.16, 'tick'));
  const rl = h('div', 'lst', overlay, '<h4>代理规则 = 一张<em>名单</em></h4>' + [['claude.ai', '隧道', 'g'], ['api.anthropic.com', '隧道', 'g'], ['没写到的地址', '运营商', 'r'], ['不看名单的程序', '运营商', 'r'], ['代理软件退出', '名单作废', 'r']].map(([a, b, c]) => `<p>${a}<span class="${c}">→ ${b}</span></p>`).join(''), 'top:818px');
  const tM = W(16, '名单') - 0.2; show(rl, tM, 0.4, { y: 60 }, { y: 0, ease: 'power3.out' }); sfx(tM, 'paper', 0.8);
  const ps = [...rl.querySelectorAll('p')], at = [W(16, '名单上') - 0.1, W(16, '名单上') + 0.25, W(16, '没写到') - 0.1, W(16, '哪个程序') - 0.1, W(16, '一退出') - 0.1]; ps.forEach((p, i) => row(p, i, at[i], i < 2 ? 'ok' : 'warn'));
  TL.fromTo(ps[2], { scale: 1 }, { scale: 1.04, duration: 0.12, yoyo: true, repeat: 1 }, W(16, '漏一条') - 0.05);
  const tR = W(16, '换了个思路') - 0.15; hide([rc, rl], tR, 0.3, { y: -60 });
  const rm = h('div', '', overlay, '<h2>一间只有<b>一个门</b>的小屋</h2>'); rm.id = 'room'; const ic = cabinIcon(sv('svg', { viewBox: '-62 -90 124 180' }, rm), 1);
  TL.fromTo(rm, { autoAlpha: 0, scale: 0.8 }, { autoAlpha: 1, scale: 1, duration: 0.45, ease: 'back.out(1.7)' }, tR + 0.25); sfx(tR + 0.25, 'glass', 0.9);
  gsap.set(ic.cr, { autoAlpha: 0 }); const tD = W(16, '直接') - 0.1; TL.fromTo(ic.cr, { autoAlpha: 1, y: -200 }, { y: 0, duration: 0.55, ease: 'bounce.out' }, tD); sfx(tD, 'drop', 0.8);
  caption(16, W(16, '小屋') + 0.2); hide(rm, E(16) - 0.3, 0.25, { scale: 0.6 });
})();
