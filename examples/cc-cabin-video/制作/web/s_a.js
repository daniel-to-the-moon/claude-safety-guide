// Shots 1-8: hook, then the normal path of a letter (IP, IPv4/IPv6, DNS, ISP, tunnel, exit).
css(`
.qm{font:900 130px/1 var(--zh);color:var(--amber);text-shadow:0 8px 0 #C48A1E}
.env{left:60px;width:960px;height:250px;border-radius:30px;background:var(--paper);box-shadow:0 12px 0 #C9B594,0 40px 80px rgba(0,0,0,.5)}
.env .l{position:absolute;left:54px;top:26px;font:800 34px var(--zh);color:#6B5038}
.env .v{position:absolute;left:52px;top:88px;font:800 92px/1 var(--mono);color:#3D2A22;letter-spacing:-3px;height:104px;border-bottom:12px solid var(--amber);white-space:nowrap}
.env .pill{position:absolute;left:690px;top:126px;font-size:60px;padding:16px 30px;transform:rotate(-6deg)}
.env .stp{position:absolute;right:40px;top:26px;width:80px;height:96px;border-radius:10px;background:#D97757;padding:11px}
.env .stp b{display:block;height:100%;border-radius:5px;background:#F2B79F}
.note{left:0;right:0;text-align:center;font:800 44px var(--zh);color:var(--soft)}
.bigp{left:60px;width:960px;height:220px;border-radius:30px;background:var(--panel);box-shadow:0 12px 0 #14151F}
.bigp .pill{position:absolute;left:40px;top:34px;font-family:var(--mono)}
.bigp .a{position:absolute;left:186px;top:30px;font:800 64px/1 var(--mono);white-space:nowrap}
.bigp .n{position:absolute;left:42px;bottom:30px;font:700 34px var(--zh);color:var(--soft);white-space:nowrap}
.bigp .n b{color:var(--amber);font:800 40px var(--mono)}
.bigp .n.m{font:600 31px var(--mono)}
.bigp .stampR{position:absolute;right:30px;top:20px;font-size:52px;padding:10px 20px;border-width:8px;letter-spacing:3px}
.bigp .stampR.g{color:var(--green);border-color:var(--green)}
`);
const pcSay = (text, t0, t1, x = 540, tx = 0) => bubble(x, 1070, text, t0, t1, { tx });
const claudeSay = (text, t0, t1) => bubble(540, 288, text, t0, t1);
(function shots1to3() {
  // --- 1: the hook. Close on the computer, the real ban notice slams down.
  gsap.set(cam, { scale: 1.7, x: 540 - 540 * 1.7, y: 1000 - 1240 * 1.7 }); gsap.set(pc.i, { autoAlpha: 1 });
  const once = h('div', 'note', overlay, '一个平平无奇的下午…', 'top:430px;font-size:56px'); gsap.set(once, { autoAlpha: 1 }); hide(once, W(1, '啪') - 0.45, 0.2, { y: -30 });
  bubble(540, 1078, '写代码中～', 0.05, W(1, '啪') - 0.15);
  const tP = W(1, '啪') - 0.02, toast = h('div', 'shot', overlay, '<img src="assets/ban-toast.png">', 'left:60px;top:470px;width:960px');
  TL.fromTo(toast, { autoAlpha: 1, y: -760, rotation: -7 }, { y: 0, rotation: -2, duration: 0.2, ease: 'power4.in' }, tP - 0.2);
  shake(tP, 26, 0.55); flash(tP, 0.5, 0.35); flash(tP, 0.35, 0.6, 'tint'); sfx(tP - 0.2, 'whoosh', 0.7); sfx(tP, 'impact', 1); pc.face.set(tP, 'shock'); jump(pc, tP, 34);
  corner('截图来源：GitHub anthropics/claude-code #26825', tP + 0.2, E(1));
  const st1 = h('div', 'stampR', overlay, '号没了', 'left:540px;top:646px'), tS = W(1, '号没了');
  TL.fromTo(st1, { autoAlpha: 0, scale: 2.6, rotation: -30 }, { autoAlpha: 1, scale: 1, rotation: -10, duration: 0.2, ease: 'power4.in' }, tS); shake(tS + 0.2, 12, 0.3); sfx(tS + 0.2, 'stamp', 1);
  caption(1, tS + 0.5);
  // --- 2: appeal refused
  const t2 = S(2); hide([toast, st1], t2 - 0.1, 0.25, { y: -200 }); camTo(t2 - 0.1, 0.6, 1.15, 540, 1240, 540, 1190);
  const dec = h('div', 'shot', overlay, '<img src="assets/final-decision.png">', 'left:60px;top:300px;width:960px;height:720px');
  show(dec, t2 + 0.1, 0.45, { y: 120, rotation: 3 }, { y: 0, rotation: 0, ease: 'back.out(1.4)' }); sfx(t2 + 0.1, 'paper', 0.9);
  corner('截图来源：GitHub anthropics/claude-code #119884', t2 + 0.4, E(2));
  const st2 = h('div', 'stampR', overlay, '申诉被拒', 'left:330px;top:700px'), tR = W(2, '被拒');
  TL.fromTo(st2, { autoAlpha: 0, scale: 2.6, rotation: -30 }, { autoAlpha: 1, scale: 1, rotation: -8, duration: 0.2, ease: 'power4.in' }, tR); shake(tR + 0.2, 16, 0.35); sfx(tR + 0.2, 'stamp', 1); pc.face.set(tR + 0.2, 'sad');
  const tQ = W(2, '到底') - 0.05, qs = [[190, 1060, -16], [770, 1040, 14], [830, 1210, 24]].map(([x, y, r], i) => { const q = h('div', 'qm', overlay, '？', `left:${x}px;top:${y}px`); TL.fromTo(q, { autoAlpha: 0, scale: 0.2, rotation: r - 40 }, { autoAlpha: 1, scale: 1, rotation: r, duration: 0.35, ease: 'back.out(2.6)' }, tQ + i * 0.16); sfx(tQ + i * 0.16, 'question', 0.8, i); return q; });
  caption(2, W(2, '干了啥') + 0.25);
  // --- 3: the gap. A letter with "my home" on it sneaks out of the computer.
  const t3 = S(3); hide([dec, st2], t3 - 0.1, 0.3, { y: -160 }); hide(qs, t3 - 0.1, 0.2, { scale: 0.3 }); camTo(t3 - 0.1, 0.8, 1, 0, 0, 0, 0); pc.face.set(t3 + 0.2, 'happy');
  const tC = W(3, '查到') - 0.1; pop(claude.i, tC, { d: 0.5 }); jump(claude, tC + 0.2); sfx(tC, 'pop', 0.9);
  const tB = W(3, '背着') - 0.25, tA = W(3, '寄信') + 0.1, sneak = letter(C.red); pc.face.set(tB, 'sly'); pcSay('嘘…', tB + 0.1, tA - 0.4, 655);
  sneak.setChip(tB + 0.35, '寄件地址：我家'); sneak.in(tB).along(R.direct, tB, tA - tB, { hop: 16, ease: 'none' }); for (let k = 0; k < 6; k++) sfx(tB + 0.3 + k * (tA - tB - 0.3) / 6, 'step', 0.6, k);
  claude.face.set(tA, 'shock'); jump(claude, tA, 18); claudeSay('咦，谁家的信？', tA + 0.05, E(3) - 0.5); caption(3, tA + 0.35);
  sneak.out(E(3) - 0.35); claude.face.set(E(3) - 0.2, 'happy'); pc.face.set(E(3) - 0.2, 'happy');
})();
(function shots4to8() {
  // --- 4: a letter and its return address = IP
  const t4 = S(4), tSay = W(4, '说一句话') - 0.4; pcSay('帮我写个函数', tSay, W(4, '寄出') - 0.1);
  const tL = W(4, '寄出') - 0.1, l = letter('#A9B1FF'); l.in(tL).along(R.direct, tL, 0.9, { to: 0.27 }); jump(pc, tL, 14); sfx(tL, 'pop', 0.8);
  const tE = W(4, '信封') - 0.2, env = h('div', 'env', overlay, '<div class="l">寄件地址</div><div class="v"></div><span class="pill">IP</span><div class="stp"><b></b></div>', 'top:640px');
  show(env, tE, 0.45, { y: 140, scale: 0.7 }, { y: 0, scale: 1, ease: 'back.out(1.5)' }); sfx(tE, 'paper', 0.9);
  const v = env.querySelector('.v'), ipb = env.querySelector('.pill'); gsap.set(ipb, { autoAlpha: 0 });
  const tT = W(4, '寄件地址') - 0.1; typeText(v, '203.0.113.5', tT, 0.9); for (let k = 0; k < 9; k++) sfx(tT + k * 0.1, 'type', 0.8, k);
  claudeSay('不写？回信找不到你', W(4, '不然') - 0.1, W(4, '这个地址') - 0.2); TL.fromTo(env, { x: 0 }, { x: 14, duration: 0.07, yoyo: true, repeat: 5 }, W(4, '不然') - 0.1); sfx(W(4, '不然') - 0.1, 'wobble', 0.8);
  const tI = W(4, 'IP') - 0.08; TL.fromTo(ipb, { autoAlpha: 0, scale: 2.6 }, { autoAlpha: 1, scale: 1, duration: 0.3, ease: 'back.out(2.2)' }, tI); sfx(tI, 'ding', 1); caption(4, tI + 0.5);
  const tO = W(4, 'Claude', 1) - 0.3; hide(env, tO, 0.3, { y: 200, scale: 0.3 }); l.setChip(tO + 0.3, 'IP：203.0.113.5', '#A9B1FF').along(R.direct, tO + 0.3, 1.0, { from: 0.27 });
  const tK = W(4, '只认') - 0.1; claudeSay('不认人，只认 IP', tK, E(4) - 0.3); jump(claude, tK, 16); l.out(E(4) - 0.3);
  // --- 5: two generations, two door plates
  const t5 = S(5); corner('示例地址为文档保留地址', t5 + 0.5, E(5));
  const p4 = h('div', 'bigp', overlay, '<span class="pill">IPv4</span><div class="a">203.0.113.5</div><div class="n">全世界约 <b>0</b> 亿个</div><div class="stampR">抢光了</div>', 'top:620px');
  const p6 = h('div', 'bigp', overlay, '<span class="pill">IPv6</span><div class="a">2001:db8::5</div><div class="n m"></div><div class="stampR g">用不完</div>', 'top:866px');
  gsap.set(p4.querySelector('.n'), { autoAlpha: 0 }); show(p4.querySelector('.n'), W(5, '四十多亿') - 0.3, 0.2);
  const t4a = W(5, '老的') - 0.15; show(p4, t4a, 0.45, { x: -200 }, { x: 0, ease: 'back.out(1.4)' }); sfx(t4a, 'whoosh', 0.7);
  count(p4.querySelector('b'), 43, W(5, '四十多亿') - 0.2, 0.9, x => Math.round(x)); sfx(W(5, '四十多亿') - 0.2, 'counter', 0.9);
  const s4 = p4.querySelector('.stampR'), tG = W(5, '抢光') + 0.05; gsap.set(s4, { autoAlpha: 0 }); TL.fromTo(s4, { autoAlpha: 0, scale: 2.4 }, { autoAlpha: 1, scale: 1, duration: 0.18, ease: 'power4.in' }, tG); shake(tG + 0.18, 12, 0.3); sfx(tG + 0.18, 'stamp', 1);
  const t6a = W(5, '新的') - 0.15; show(p6, t6a, 0.45, { x: 200 }, { x: 0, ease: 'back.out(1.4)' }); sfx(t6a, 'whoosh', 0.7);
  const tLg = W(5, '长得多') - 0.1; typeText(p6.querySelector('.n'), '= 2001:0db8:0000:0000:0000:0000:0000:0005', tLg, 1.0); for (let k = 0; k < 10; k++) sfx(tLg + k * 0.1, 'type', 0.7, k);
  const x6 = p6.querySelector('.stampR'), tU = W(5, '用不完'); gsap.set(x6, { autoAlpha: 0 }); TL.fromTo(x6, { autoAlpha: 0, scale: 2.4 }, { autoAlpha: 1, scale: 1, duration: 0.18, ease: 'power4.in' }, tU); sfx(tU + 0.18, 'stamp', 0.8); sfx(tU + 0.2, 'shimmer', 0.9);
  const tN = W(5, '现在') - 0.2; hide(p4, tN, 0.35, { x: -340, y: 640, scale: 0.3 }); hide(p6, tN + 0.06, 0.35, { x: -340, y: 460, scale: 0.3 });
  const tPl = W(5, '两个都') - 0.1; [P4, P6].forEach((p, i) => { pop(p.i, tPl + i * 0.22, { ease: 'back.out(2.4)' }); sfx(tPl + i * 0.22, 'clack', 0.9, i); }); const tPp = W(5, '两块门牌'); pulse(P4.i, tPp, 1.06); pulse(P6.i, tPp + 0.15, 1.06); ring(200, 1365, tPp, C.amber, 180);
  caption(5, tPp + 0.7);
  const tS5 = W(5, '寄信用') - 0.1; pc.face.set(W(5, '自己挑') - 0.1, 'sly'); pcSay('我挑，你别管', W(5, '自己挑') - 0.1, W(5, 'Claude') - 0.2, 760, -70); pcShrug(W(5, '自己挑') - 0.05, W(5, 'Claude') - 0.3);
  ['IPv4', 'IPv6'].forEach((s, i) => { const q = letter('#A9B1FF'), tt = W(5, i ? '不跟' : '自己挑') - 0.2; q.setChip(tt + 0.1, s, '#A9B1FF').in(tt).along(R.direct, tt, 1.3).out(tt + 1.3 - 0.15); sfx(tt, 'pop', 0.7, i); sfx(tt + 1.25, 'ok', 0.7, i); });
  const tCl = W(5, '两种都收') - 0.1; claudeSay('两种都收～', tCl, E(5) - 0.25); jump(claude, tCl, 18); pc.face.set(E(5) - 0.2, 'happy');
  // --- 6: DNS, the address book
  const tBk = W(6, '查一下') - 0.3; pcSay('Claude 住哪儿？', W(6, '电脑') - 0.1, W(6, '查的') - 0.2); pop(book.i, tBk, { d: 0.5 }); jump(book, tBk + 0.25, 22); sfx(tBk, 'pop', 0.9);
  const tF = W(6, '住哪儿') + 0.3; bubble(866, 950, '翻翻翻…找到啦', tF, W(6, 'DNS') - 0.3); for (let k = 0; k < 4; k++) sfx(tF + k * 0.12, 'paper', 0.5, k);
  const tD = W(6, 'DNS') - 0.08; tagIn(T_dns, tD); caption(6, tD + 0.3); unpop(book.i, E(6) - 0.3, 0.25); unpop(T_dns.i, E(6) - 0.3, 0.2);
  // --- 7: ISP, tunnel, exit
  const t7 = S(7); show(trayG, t7 + 0.15, 0.4, { y: 30 }, { y: 0 });
  const tIs = W(7, '楼下') - 0.2; pop(isp.i, tIs, { d: 0.5 }); jump(isp, tIs + 0.25, 24); sfx(tIs, 'pop', 0.9); show([R.toIsp, R.isp], tIs + 0.3, 0.4);
  const tGo = W(7, '寄走') - 0.5, a1 = sendIsp(tGo); sfx(tGo, 'whoosh', 0.5); a1.l.setChip(W(7, '你家') - 0.3, 'IP：你家', C.red); trayAdd(0, a1.arrive - 0.05, true);
  tagIn(T_isp, W(7, '运营商') - 0.05);
  const tTu = W(7, '网络代理') - 0.15; TL.to([tunB, tunF], { autoAlpha: 1, duration: 0.2 }, tTu); prog(tunB, tTu, 1.0, (e, p) => tunSet(p, 0), 'power2.inOut'); sfx(tTu, 'tunnel', 1);
  const tEx = tTu + 0.8; jump(exitN, W(7, '转寄站') - 0.1, 18); pop(exitN.i, tEx, { d: 0.5 }); jump(exitN, tEx + 0.25, 24); sfx(tEx, 'pop', 0.9); show(R.exit, tEx + 0.3, 0.4);
  const tIn = W(7, '钻进') - 0.2, tOut = W(7, '出口') + 0.3, a2 = letter(); a2.in(tIn).along(R.tun, tIn, W(7, '转寄站') + 0.3 - tIn, { hop: 0, to: 0.9 }).along(R.exit, tOut, 0.7).out(tOut + 0.55); sfx(tIn, 'whoosh', 0.6); trayAdd(1, tOut + 0.65);
  tagIn(T_tun, W(7, '隧道') - 0.05); tagIn(T_exit, W(7, '出口') - 0.05);
  const tCh = W(7, '换成') - 1.2, a3 = sendTunnel(tCh, { d1: 0.9, d2: 0.7 }); a3.l.setChip(tCh + 1.05, 'IP：出口', C.green); trayAdd(2, a3.arrive - 0.05); caption(7, W(7, '出口', 1) + 0.45);
  // --- 8: when all is well, every letter carries the exit's IP
  const t8 = S(8); trayClear([0, 1, 2], t8 - 0.1); sfx(t8 - 0.1, 'swipe', 0.6); isp.face.set(t8, 'sly');
  for (let k = 0; k < 6; k++) { const a = sendTunnel(W(8, '一切') - 0.2 + k * 0.5, { d1: 0.7, d2: 0.5 }); trayAdd(k, a.arrive - 0.05); }
  caption(8, W(8, '一个样') + 0.3); const tW = W(8, '稳得很') - 0.05; claudeSay('稳～', tW, E(8) - 0.25); jump(claude, tW, 22); jump(exitN, tW + 0.1, 16);
})();
