// Shots 9-15: where it most likely went wrong, what I did about it, why believe it, end card with the logo.
css(`
#help{left:60px;top:300px;width:960px;border-radius:30px;overflow:hidden;background:#FAF9F5;padding:26px 34px 30px;box-shadow:0 14px 0 #10111A,0 40px 80px rgba(0,0,0,.5)}
#help img{display:block;width:100%}
#help .hl{position:absolute;border-radius:10px;mix-blend-mode:multiply;transform-origin:0 50%}
.why{top:880px;width:460px;height:236px;border-radius:26px;padding:24px 30px}
.why i{display:inline-block;font:800 24px/1 var(--zh);font-style:normal;padding:7px 14px;border-radius:10px}
.why h3{font:900 62px/1.1 var(--zh);margin-top:14px}
.why p{font:700 34px/1.3 var(--zh);margin-top:10px}
#w2{left:560px;background:var(--amber);color:var(--ink);box-shadow:0 10px 0 var(--amberD)}
#w2 i{background:var(--ink);color:var(--amber)}
#w1{left:60px;background:#4B4F7A;box-shadow:0 10px 0 #10111A}
#w1 i{background:#2A2C42;color:#E4E1FF}
#chk{left:290px;top:786px;width:500px;height:222px;border-radius:24px;background:#fff;box-shadow:0 10px 0 #10111A,0 30px 60px rgba(0,0,0,.5);color:var(--ink);overflow:hidden}
#chk .bar{height:52px;background:#E4E6F2;font:700 24px/52px var(--zh);padding-left:22px;color:#5B5F7A}
#chk .big{font:900 46px/1 var(--zh);margin:20px 0 0 26px;white-space:nowrap}
#chk .big b{color:#12A873}
#chk .pill{position:absolute;left:26px;top:148px;font-size:28px;padding:11px 16px}
.l12{left:0;right:0;text-align:center;font:900 96px/1.2 var(--zh);white-space:nowrap}
.l12.s{font-size:60px;color:var(--soft)}
.l12 b{color:var(--amber)}
.cell{width:300px;height:176px;border-radius:24px;background:var(--panel);box-shadow:0 8px 0 #14151F;padding:20px 24px}
.cell i{font:800 30px var(--mono);font-style:normal;color:#8A8EAD}
.cell p{font:800 38px/1.15 var(--zh);margin-top:14px;white-space:nowrap}
.cell em{position:absolute;right:20px;top:18px;width:46px;height:46px;border-radius:23px;background:#3B3E5C;font:900 30px/46px var(--zh);font-style:normal;text-align:center;color:var(--ink)}
.cell u{position:absolute;inset:0;border-radius:24px;box-shadow:inset 0 0 0 6px var(--green);opacity:0}
.cell u.r{box-shadow:inset 0 0 0 8px var(--red);background:rgba(255,107,122,.14)}
.panel{left:40px;width:1000px;border-radius:26px;background:#12131C;box-shadow:0 12px 0 #0B0C14,0 40px 80px rgba(0,0,0,.5)}
.panel .bar{position:relative;height:64px;border-radius:26px 26px 0 0;background:var(--panel);display:flex;align-items:center;padding:0 22px;font:600 24px var(--mono);color:#D6D8EA;white-space:nowrap}
.panel .bar s{width:15px;height:15px;border-radius:8px;margin-right:9px;background:#6A6E8C}
.panel .body{padding:14px 0 16px}
.ln{position:relative;font:500 23px/33px var(--mono);color:#F0EEFF;white-space:pre;padding:0 24px 0 74px;height:33px}
.ln s{position:absolute;left:0;width:54px;text-align:right;color:#7C80A0;text-decoration:none}
.ln.cm{color:#B9BCD6}
.ln mark{position:absolute;inset:0;background:rgba(255,200,87,.18);box-shadow:inset 7px 0 0 var(--amber);transform-origin:0 50%;transform:scaleX(0)}
.ln .tg{position:absolute;right:24px;top:2px;font:900 23px/29px var(--zh);color:var(--ink);background:var(--amber);border-radius:8px;padding:0 11px}
.ln.tl{display:flex;color:#E4E1FF;padding-left:26px}
.ln.tl em{flex:1;margin:0 16px 13px;border-bottom:3px dotted #4B4F7A}
.ln.tl b{color:var(--green)}
.ln.t2{font-size:25px;height:35px;line-height:35px;padding-left:28px}
.ln.t2 b{color:var(--green)}.ln.t2.bad,.ln.t2.bad b{color:var(--red)}
.chipB{position:absolute;right:16px;top:8px;height:48px;border-radius:12px;padding:0 16px;white-space:nowrap;font:900 26px/48px var(--zh);color:var(--ink);background:var(--amber)}
.chipB b{font:900 34px var(--mono);margin-right:8px}
.chipB.g{background:var(--green);color:#06281C}
.sum{border-top:2px solid var(--panel);margin-top:10px;padding:16px 26px 4px;font:700 30px var(--mono);display:flex;justify-content:space-between;align-items:center}
.sum b{color:#06281C;background:var(--green);border-radius:12px;padding:4px 22px;font-size:34px}
.why15{left:0;right:0;text-align:center;font:900 120px var(--zh)}
#logo{left:140px;top:330px;width:800px;height:590px;border-radius:44px;background:#20496B;box-shadow:0 14px 0 #14304A,0 40px 90px rgba(0,0,0,.55);text-align:center}
#logo svg{position:absolute;left:300px;top:44px;width:200px;height:290px;overflow:visible}
#logo h1{position:absolute;left:0;right:0;top:356px;font:900 104px/1 var(--zh);color:#F2F9FE;letter-spacing:2px}
#logo p{position:absolute;left:0;right:0;top:490px;font:700 32px/1 var(--zh);color:#A9C2D6;letter-spacing:5px}
#cta{left:0;right:0;top:1010px;text-align:center;font:800 60px var(--zh)}
#cmt{left:120px;top:1124px;width:840px;height:160px;border-radius:40px;background:#fff;box-shadow:0 10px 0 #C9CBE0,0 30px 80px rgba(0,0,0,.5)}
#cmt .tx{position:absolute;left:44px;top:32px;font:900 80px/96px var(--zh);color:var(--ink);white-space:nowrap;letter-spacing:2px}
#cmt .cur{display:inline-block;width:6px;height:80px;background:#D97757;vertical-align:-10px;margin-left:8px}
#cmt .send{position:absolute;right:28px;top:40px;width:150px;height:80px;border-radius:40px;background:#D97757;color:#fff;font:800 36px/80px var(--zh);text-align:center}
#scope{left:90px;right:90px;top:1350px;text-align:center;font:600 30px/1.5 var(--zh);color:#C9CBE0}
`);
(function shots9to12() {
  // --- 9: the three published reasons (real page) -> location -> IP
  const t9 = S(9); pc.face.set(t9 + 0.1, 'sad'); pcSay('我号呢？', t9 + 0.15, W(9, '官方') - 0.4);
  const tO = W(9, '官方') - 0.3; dim(tO, 0, 0.3); pc.face.set(tO + 0.3, 'happy');
  const k = 892 / HELP.w, card = h('div', '', overlay, '<img src="assets/help-m.png">'); card.id = 'help';
  const hls = HELP.tight.map((rs, i) => { const a = rs.slice(1), x0 = Math.min(...a.map(r => r.x)), x1 = Math.max(...a.map(r => r.x + r.w)), e = h('div', 'hl', card, '', `left:${34 + (x0 - 5) * k}px;top:${26 + (a[0].y - 3) * k}px;width:${(x1 - x0 + 10) * k}px;height:${(a[0].h + 6) * k}px;background:${i === 1 ? 'rgba(255,200,87,.62)' : 'rgba(124,111,230,.30)'}`); gsap.set(e, { scaleX: 0 }); return e; });
  show(card, tO + 0.1, 0.5, { y: 90, scale: 0.94 }, { y: 0, scale: 1, ease: 'power3.out' }); sfx(tO + 0.1, 'whoosh', 0.7);
  corner('来源：support.claude.com · Safeguards warnings and appeals', tO + 0.4, E(9));
  [[0, W(9, '反复') - 0.05], [2, W(9, '违反', 1) - 0.05], [1, W(9, '还有') - 0.05]].forEach(([i, t]) => { TL.to(hls[i], { scaleX: 1, duration: 0.35, ease: 'power3.out' }, t); sfx(t, 'swipe', 0.7, i); });
  const w1 = h('div', 'why', overlay, '<i>第 1、3 条</i><h3>你做了什么</h3><p>干没干，心里有数</p>'); w1.id = 'w1'; const w2 = h('div', 'why', overlay, '<i>第 2 条</i><h3>你在哪儿</h3><p>可能压根不知道</p>'); w2.id = 'w2';
  const p1 = w1.querySelector('p'), p2 = w2.querySelector('p'); gsap.set([p1, p2], { autoAlpha: 0 });
  [[w1, W(9, '反复') + 0.35], [w2, W(9, '还有') + 0.35]].forEach(([e, t], i) => { show(e, t, 0.4, { y: 60 }, { y: 0, ease: 'back.out(1.6)' }); sfx(t, 'pop', 0.8, i); });
  show(p1, W(9, '前两类') - 0.1, 0.3, { y: 14 }, { y: 0 }); sfx(W(9, '前两类') - 0.1, 'tick', 0.8);
  const tB = W(9, '只有') - 0.1; show(p2, tB, 0.3, { y: 14 }, { y: 0 }); sfx(tB, 'ding', 0.9); TL.fromTo(hls[1], { scaleY: 1 }, { scaleY: 1.25, duration: 0.2, yoyo: true, repeat: 1 }, tB);
  TL.fromTo(w2, { rotation: 0 }, { rotation: -2.5, duration: 0.09, yoyo: true, repeat: 5 }, W(9, '压根') - 0.05); sfx(W(9, '压根') - 0.05, 'warn', 0.8);
  const env = h('div', 'env', overlay, '<div class="l">寄件地址</div><div class="v">203.0.113.5</div><span class="pill">IP</span><div class="stp"><b></b></div>', 'top:1166px'), ipb = env.querySelector('.pill'); gsap.set(ipb, { autoAlpha: 0 });
  const tL = W(9, '压根') + 0.5; show(env, tL, 0.45, { y: 80 }, { y: 0, ease: 'back.out(1.5)' }); sfx(tL, 'paper', 0.8);
  const tI = W(9, 'IP') - 0.08; TL.fromTo(ipb, { autoAlpha: 0, scale: 2.4 }, { autoAlpha: 1, scale: 1, duration: 0.3, ease: 'back.out(2.2)' }, tI); sfx(tI, 'ding', 1); caption(9, tI + 0.3);
  hide([card, w1, w2, env], E(9) - 0.35, 0.3, { y: -50 }); dim(E(9) - 0.3, 1);
  // --- 10: the tunnel drops for a few seconds; the letter turns around and takes the ISP
  const t10 = S(10); trayClear([5], t10 + 0.1);
  const tF = W(10, '隧道') - 0.05; TL.to([tunB, tunF], { opacity: 0.4, duration: 0.07, yoyo: true, repeat: 5 }, tF); sfx(tF, 'flicker', 0.8);
  const tZ = W(10, '睡一觉') - 0.15; pc.face.set(tZ, 'sleep'); pcSay('Zzz…', tZ, W(10, '换个') - 0.1); pc.face.set(W(10, '换个') - 0.05, 'happy'); pcSay('换个 Wi-Fi', W(10, '换个'), W(10, '线路') - 0.05);
  const tJ = W(10, '抖一下') - 0.2; TL.to([tunB, tunF], { x: 7, duration: 0.05, yoyo: true, repeat: 7 }, tJ); sfx(tJ, 'wobble', 0.9);
  const tBr = W(10, '断') - 0.05; tunGap(tBr, 0.3, 0, 44); sparks(BRK.x, BRK.y, tBr, C.red, 10, 90); pop(brk.i, tBr + 0.1, { d: 0.3 }); unpop(brk.i, E(10) - 0.45, 0.2); sfx(tBr, 'break', 1); shake(tBr, 14, 0.4); flash(tBr, 0.25, 0.5, 'tint'); exitN.face.set(tBr, 'shock'); jump(exitN, tBr, 16);
  const tLt = W(10, '这几秒') - 0.1, l = letter(), tSt = tLt + 0.8; l.in(tLt).along(R.tun, tLt, 0.8, { to: 0.3, hop: 0, ease: 'power1.out' }); sfx(tLt, 'pop', 0.7);
  l.face.set(tSt, 'shock'); jump(l, tSt, 16); bubble(760, 1100, '断了？！', tSt, W(10, '而是') - 0.2, { tx: 27 }); sfx(tSt, 'bounce', 0.8);
  const tBk = W(10, '而是') - 0.15, tGo = W(10, '改走') - 0.15, tAt = W(10, '运营商') + 0.25; l.along(R.tun, tBk, tGo - tBk - 0.05, { from: 0.3, to: 0, hop: 0 });
  l.color(tGo, C.red).along(R.toIsp, tGo, tAt - tGo); l.setChip(tAt - 0.2, 'IP：你家', C.red); sfx(tGo, 'whoosh', 0.6); isp.face.set(tAt, 'happy'); jump(isp, tAt, 14);
  const tN = W(10, '告诉') - 0.3; pc.face.set(tN, 'sly'); pcSay('又没人问我～', tN, W(10, '这叫') - 0.1); pcShrug(tN + 0.05, W(10, '这叫') - 0.2);
  tagIn(T_fb, W(10, '回落') - 0.05); caption(10, W(10, '回落') + 0.45, { end: W(10, '同一个') + 0.2 });
  const tUp = W(10, '于是') - 0.1, tAr = W(10, '冒出') + 0.2; l.along(R.isp, tUp, tAr - tUp).out(tAr - 0.12); trayAdd(5, tAr, true);
  claude.face.set(tAr, 'shock'); jump(claude, tAr, 22); claudeSay('这封…是谁的？', tAr + 0.1, E(10) - 0.35); ring(770, 690, tAr, C.red, 110); flash(tAr, 0.2, 0.5, 'tint');
  claude.face.set(W(10, '尴尬') - 0.05, 'sad'); pc.face.set(W(10, '尴尬'), 'sad');
  tunGap(E(10) - 0.4, 0.3, 44, 0, 'power2.inOut'); [pc, claude, exitN].forEach(a => a.face.set(E(10) - 0.15, 'happy'));
  // --- 11: IPv6 never entered the tunnel
  const t11 = S(11); trayClear(ALL, t11); pulse(P4.i, t11 + 0.3, 1.06); pulse(P6.i, t11 + 0.5, 1.06);
  const v4 = (t, slot) => { const a = sendTunnel(t, { chip: 'IPv4', d1: 0.9, d2: 0.6 }); trayAdd(slot, a.arrive - 0.05); };
  const v6 = (t, slot) => { const q = letter(); q.setChip(t + 0.1, 'IPv6'); q.in(t).along(R.tun, t, 0.35, { to: 0.13, hop: 0 }); sfx(t + 0.35, 'bounce', 0.9); q.face.set(t + 0.35, 'shock');
    q.along(R.tun, t + 0.4, 0.3, { from: 0.13, to: 0, hop: 0 }).color(t + 0.7, C.red).along(R.toIsp, t + 0.75, 0.8).along(R.isp, t + 1.65, 0.6).out(t + 2.1); trayAdd(slot, t + 2.2, true); };
  v4(W(11, '只运') - 0.3, 0); v6(W(11, 'IPv6') - 0.2, 1); v4(W(11, '而你') - 0.4, 2); v6(W(11, '看到') - 0.2, 3); v4(W(11, '你以为') - 0.2, 4); v6(W(11, '其实') - 0.2, 5);
  const chk = blCard('ip6', 296, { crop: 140, url: 'browserleaks.com/ip' }), tCk = W(11, '检测') - 0.25; show(chk, tCk, 0.4, { y: -50 }, { y: 0, ease: 'back.out(1.4)' }); sfx(tCk, 'pop', 0.8); TL.to(claude.i, { autoAlpha: 0, duration: 0.2 }, tCk); TL.to(claude.i, { autoAlpha: 1, duration: 0.2 }, E(11) - 0.3);
  corner('示例画面：真实页面的版式，地址是示例地址', tCk + 0.3, E(11));
  const tOn = W(11, '只是') - 0.1; chk.mark('IP Address', C.green, '你看的这行 ✓', tOn); sfx(tOn, 'ding', 0.9);
  const tHm = W(11, '其实') - 0.1; chk.mark('IPv6 Address', C.red, '这行是你家的', tHm); sfx(tHm, 'warn', 0.8);
  const tTh = W(11, '你以为') - 0.1; pcSay('稳得很～', tTh, W(11, '其实') + 0.3); pc.face.set(tTh, 'sly'); pcShrug(tTh + 0.05, W(11, '其实') + 0.2); pc.face.set(E(11) - 0.1, 'happy'); caption(11, W(11, '运营商', 1) + 0.3);
  hide(chk, E(11) - 0.35, 0.3, { y: -40 });
  // --- 12: honest line
  const t12 = S(15); dim(t12, 0, 0.35);
  const ls = [['我没法证明', '', 640], ['号栽在哪个口子上', '', 760], ['但这些口子', 's', 960], ['我<b>查得到、堵得上</b>', 's', 1050]].map(([s, c, y]) => h('div', 'l12 ' + c, overlay, s, `top:${y}px`));
  show(ls[0], W(15, '我没法') - 0.1, 0.35, { y: 30 }, { y: 0 }); sfx(W(15, '我没法') - 0.1, 'soft', 0.8); show(ls[1], W(15, '我的号') - 0.1, 0.35, { y: 30 }, { y: 0 }); sfx(W(15, '我的号') - 0.1, 'low', 0.7);
  show(ls[2], W(15, '但') - 0.1, 0.35, { y: 30 }, { y: 0 }); show(ls[3], W(15, '查得到') - 0.1, 0.4, { y: 30 }, { y: 0 }); sfx(W(15, '查得到') - 0.1, 'ding', 0.8); caption(15, W(15, '堵得上') + 0.3);
  hide(ls, E(15) - 0.3, 0.25, { y: -30 });
})();
(function shots13to15() {
  // --- 13: the small room (VM) and the firewall
  const t13 = S(17); dim(t13, 1, 0.4); trayClear(ALL, t13 + 0.1);
  const tV = W(17, '单独') - 0.2; TL.to(pc.faceG, { autoAlpha: 0, duration: 0.2 }, tV); TL.fromTo(vm.cap, { autoAlpha: 0, scale: 0.3, transformOrigin: '50% 50%' }, { autoAlpha: 1, scale: 1, duration: 0.4, ease: 'back.out(2)' }, tV + 0.1); sfx(tV + 0.1, 'glass', 0.9);
  const tD = W(17, '关进') - 0.1; TL.fromTo(vm.cr, { autoAlpha: 1, y: -300 }, { y: 0, duration: 0.55, ease: 'bounce.out' }, tD); TL.to(vm.sea, { autoAlpha: 1, duration: 0.3 }, tD + 0.45); sfx(tD, 'drop', 0.9); sfx(tD + 0.5, 'lock', 0.8); jump(pc, tD + 0.3, 12);
  tagIn(T_vm, W(17, '虚拟机') - 0.05);
  const tW = W(17, '防火墙') - 0.05; TL.fromTo(wall.i, { autoAlpha: 1, y: -620 }, { y: 0, duration: 0.28, ease: 'power4.in' }, tW - 0.28); shake(tW, 18, 0.45); sfx(tW - 0.28, 'whoosh', 0.6); sfx(tW, 'thud', 1); isp.face.set(tW, 'shock'); jump(isp, tW, 20); unpop(T_fb.i, tW - 0.2, 0.2);
  tagIn(T_fw, tW + 0.3); const tS = W(17, '焊死') - 0.1; sparks(84, 1190, tS, C.amber, 12, 90); sparks(276, 1190, tS + 0.15, C.amber, 10, 80); sfx(tS, 'weld', 1);
  const tT = W(17, '默认') - 0.2, l = letter('#A9B1FF'), tHit = tT + 0.6; l.in(tT).along(R.toIsp, tT, 0.6, { to: 0.3, ease: 'power1.in' }); l.face.set(tHit, 'shock'); shake(tHit, 8, 0.25); sfx(tHit, 'clang', 0.9); pulse(wall.i, tHit, 1.08);
  l.along(R.toIsp, tHit + 0.05, 0.5, { from: 0.3, to: 0, ease: 'power2.out' }); const tTn = W(17, '只能') - 0.1;
  l.color(tTn, C.green).along(R.tun, tTn, 1.0, { hop: 0 }).along(R.exit, tTn + 1.1, 0.7).out(tTn + 1.65); l.face.set(tTn, 'happy'); sfx(tTn, 'whoosh', 0.6); trayAdd(0, tTn + 1.75);
  const t6 = W(17, '封掉') - 0.25; TL.fromTo(P6.strike, { autoAlpha: 1, scaleX: 0, transformOrigin: '0% 50%' }, { scaleX: 1, duration: 0.25, ease: 'power3.out' }, t6); TL.to(P6.i, { opacity: 0.5, duration: 0.3 }, t6 + 0.2); sfx(t6, 'slash', 0.9);
  const tBw = W(17, '浏览器') - 0.15, tHop = W(17, '的话') + 0.1, tSm = W(17, '它和') - 0.05, aB = sendTunnel(tSm, { chip: '登录', d1: 0.8, d2: 0.5 }); caption(17, W(17, '封掉') + 0.4, { end: tBw - 0.1 });
  pop(web.i, tBw, { d: 0.4 }); sfx(tBw, 'pop', 0.9); bubble(380, 930, '我也进屋', tBw + 0.15, tHop - 0.05); TL.to(web.i, { x: 152, y: 195, scale: 0.2, duration: 0.5, ease: 'back.in(1.6)' }, tHop); TL.to(web.i, { autoAlpha: 0, duration: 0.1 }, tHop + 0.45); sfx(tHop + 0.45, 'drop', 0.8); jump(pc, tHop + 0.5, 12); sfx(tSm, 'whoosh', 0.5); trayAdd(1, aB.arrive - 0.05);
  // --- 14: nine checks before every launch
  const t14 = S(18); dim(t14, 0, 0.35);
  const names = ['主机密钥', '虚拟机状态', '严格 SSH', '共享目录', '保护服务', '隧道出口', '出口 IPv4', 'IPv6 已封', 'Claude Code'];
  const cells = names.map((s, i) => { const e = h('div', 'cell', overlay, `<i>0${i + 1}</i><p>${s}</p><em></em><u></u>`, `left:${60 + (i % 3) * 330}px;top:${310 + Math.floor(i / 3) * 204}px`); show(e, t14 + 0.15 + i * 0.05, 0.3, { y: 40 }, { y: 0, ease: 'back.out(1.6)' }); sfx(t14 + 0.15 + i * 0.05, 'tick', 0.5, i); return e; });
  const tp = h('div', 'panel', overlay, '<div class="bar"><s></s><s></s><s></s><span>python3 launcher.py check</span></div><div class="body"></div>', 'top:942px;height:410px'), body = tp.querySelector('.body'), ttl = tp.querySelector('.bar span');
  show(tp, t14 + 0.5, 0.4, { y: 60 }, { y: 0 }); corner('终端内容：启动器在模拟环境下的实际输出', t14 + 0.6, E(18));
  const fmt = s => s.replace(/^\[(ok|blocked)\]/, '<b>[$1]</b>').replace(/（.*/, ''), mk = (par, s, c) => { const e = h('div', 'ln t2 ' + (c || ''), par, fmt(s)); gsap.set(e, { autoAlpha: 0 }); return e; };
  const body2 = h('div', 'body', tp, '', 'position:absolute;left:0;right:0;top:64px'), run1 = D.passed.filter(x => x.startsWith('[ok]')).map(s => mk(body, s));
  const tA = W(18, '九道') - 0.2, tB = W(18, '封没封') + 0.35, tAt = i => tA + i * (tB - tA) / 9;
  cells.forEach((c, i) => { const tt = tAt(i) + 0.1; TL.to(c.querySelector('u'), { opacity: 1, duration: 0.15 }, tt); TL.to(c.querySelector('em'), { backgroundColor: C.green, duration: 0.15 }, tt); setText(c.querySelector('em'), tt, '✓'); TL.fromTo(c, { scale: 1 }, { scale: 1.05, duration: 0.1, yoyo: true, repeat: 1 }, tt); sfx(tt, 'ok', 0.7, i); TL.to(run1[i], { autoAlpha: 1, duration: 0.1 }, tt); });
  const tX = W(18, '有一项') - 0.1, c7 = cells[6]; hide(run1, tX - 0.05, 0.1); setText(ttl, tX, '模拟：出口 IP 对不上');
  [7, 8].forEach(i => { TL.to(cells[i].querySelector('u'), { opacity: 0, duration: 0.15 }, tX); TL.to(cells[i].querySelector('em'), { backgroundColor: '#3B3E5C', duration: 0.15 }, tX); setText(cells[i].querySelector('em'), tX, ''); TL.to(cells[i], { opacity: 0.45, duration: 0.2 }, tX); });
  const u7 = c7.querySelector('u'); TL.to(u7, { boxShadow: 'inset 0 0 0 8px #FF6B7A', backgroundColor: 'rgba(255,107,122,.16)', duration: 0.15 }, tX); TL.to(c7.querySelector('em'), { backgroundColor: C.red, duration: 0.15 }, tX); setText(c7.querySelector('em'), tX, '✕');
  TL.fromTo(c7, { x: 0 }, { x: 12, duration: 0.06, yoyo: true, repeat: 7 }, tX); sfx(tX, 'buzz', 1); shake(tX, 12, 0.35); flash(tX, 0.25, 0.5, 'tint');
  D.blocked.filter(x => /^\[|^launch/.test(x)).concat(['退出码 ' + D.blocked.find(x => x.startsWith('EXIT_CODE')).split('=')[1]]).forEach((s, i) => { const bad = i >= 6, e = mk(body2, s, bad ? 'bad' : ''), tt = bad ? tX + 0.2 + (i - 6) * 0.22 : tX + 0.05; TL.to(e, { autoAlpha: 1, duration: 0.12 }, tt); if (bad) sfx(tt, 'alarm', 0.6, i); });
  caption(18, W(18, '今天') - 0.1, { sfx: 'stamp' });
  hide(cells.concat(tp), E(18) - 0.3, 0.25, { y: -40 });
  // --- 15: why believe it; plug the holes; end card
  const t15 = S(19);
  const why = h('div', 'why15', overlay, '凭什么信我？', 'top:640px'), why2 = h('div', 'why15', overlay, '别信我。', 'top:820px;color:var(--amber)');
  TL.fromTo(why, { autoAlpha: 0, scale: 0.6 }, { autoAlpha: 1, scale: 1, duration: 0.4, ease: 'back.out(2)' }, W(19, '凭什么') - 0.05); sfx(W(19, '凭什么') - 0.05, 'question', 0.9);
  const tNo = W(19, '别信我') - 0.05; TL.to(why, { color: '#6A6E8C', duration: 0.3 }, tNo); TL.fromTo(why2, { autoAlpha: 0, scale: 2.2 }, { autoAlpha: 1, scale: 1, duration: 0.22, ease: 'power4.in' }, tNo); shake(tNo + 0.22, 14, 0.35); sfx(tNo + 0.22, 'impact', 0.8);
  const tR = W(19, '规则') - 0.25; hide([why, why2], tR, 0.25, { y: -60 });
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;'), cw = ch => ch.charCodeAt(0) > 0x2E7F ? 1.667 : 1, cols = s => [...s].reduce((a, c) => a + cw(c), 0), MAX = 63;
  const wrap = s => { if (cols(s) <= MAX) return [s]; const ind = s.match(/^ */)[0], cm = s.trim().startsWith('#'), cuts = [];
    if (cm) { for (let i = 0; i < s.length; i++) if ('；。'.includes(s[i])) cuts.push(i + 1); } else ['meta l4proto', 'th dport', 'ct state', 'counter'].forEach(q => { let i = s.indexOf(' ' + q); while (i > ind.length) { cuts.push(i + 1); i = s.indexOf(' ' + q, i + 1); } });
    const ok = cuts.filter(i => cols(s.slice(0, i)) <= MAX).sort((x, y) => y - x)[0]; return ok ? [s.slice(0, ok).replace(/ +$/, ''), ...wrap(ind + (cm ? '  ' : '    ') + s.slice(ok))] : [s]; };
  const iDrop = D.nft.findIndex(s => s.includes('policy drop')), iAcc = D.nft.findIndex(s => s.includes('"tailscale0" meta nfproto ipv4 accept'));
  const nft = h('div', 'panel', overlay, `<div class="bar"><s></s><s></s><s></s>host/ubuntu/egress-guard.nft<div class="chipB"><b>${D.nft.length}</b>行 · 全部公开</div></div><div class="body"></div>`, 'top:300px'), nb = nft.querySelector('.body'), rows = [];
  D.nft.forEach((s, i) => wrap(s).forEach((r, j) => { const e = h('div', 'ln' + (s.trim().startsWith('#') ? ' cm' : ''), nb, `<mark></mark><s>${j ? '↳' : i + 1}</s>${esc(r)}${!j && i === iDrop ? '<span class="tg">默认全部拒绝</span>' : !j && i === iAcc ? '<span class="tg">只放行隧道</span>' : ''}`); e.style.opacity = 0; rows.push([e, i]); }));
  show(nft, tR + 0.1, 0.4, { y: 80 }, { y: 0, ease: 'power3.out' }); sfx(tR + 0.1, 'whoosh', 0.6);
  const tA2 = tR + 0.3, tB2 = W(19, '二十行') + 0.3; rows.forEach(([e], q) => { const tt = tA2 + q * (tB2 - tA2) / rows.length; TL.to(e, { opacity: 1, duration: 0.08 }, tt); if (q % 2 === 0) sfx(tt, 'type', 0.5, q); });
  const chip1 = nft.querySelector('.chipB'); gsap.set(chip1, { autoAlpha: 0 }); TL.fromTo(chip1, { autoAlpha: 0, scale: 2 }, { autoAlpha: 1, scale: 1, duration: 0.3, ease: 'back.out(2.2)' }, tB2); sfx(tB2, 'ding', 0.9);
  const mark = (i, tt) => { const [e] = rows.find(r => r[1] === i), tg = e.querySelector('.tg'); gsap.set(tg, { autoAlpha: 0 }); TL.to(e.querySelector('mark'), { scaleX: 1, duration: 0.3, ease: 'power3.out' }, tt); TL.fromTo(tg, { autoAlpha: 0, x: 30 }, { autoAlpha: 1, x: 0, duration: 0.3 }, tt + 0.1); sfx(tt, 'swipe', 0.7); };
  mark(iDrop, W(19, '全部公开') - 0.05); mark(iAcc, W(19, '自己读') - 0.1);
  const tests = h('div', 'panel', overlay, `<div class="bar"><s></s><s></s><s></s>python3 -m unittest discover -s tests -v<div class="chipB g"><b>${D.tests.length}</b>项 · 全部通过</div></div><div class="body">${D.tests.slice(-3).map(s => `<div class="ln tl"><span>${s.replace(' ... ok', '')}</span><em></em><b>ok</b></div>`).join('')}<div class="sum"><span>${D.ran}</span><b>OK</b></div></div>`, 'top:1224px');
  const tTs = W(19, '还有') - 0.15; show(tests, tTs, 0.4, { y: 80 }, { y: 0, ease: 'power3.out' }); sfx(tTs, 'scroll', 0.7);
  const chip2 = tests.querySelector('.chipB'), tPs = W(19, '全部通过') - 0.05; gsap.set(chip2, { autoAlpha: 0 }); TL.fromTo(chip2, { autoAlpha: 0, scale: 2 }, { autoAlpha: 1, scale: 1, duration: 0.3, ease: 'back.out(2.2)' }, tPs); sfx(tPs, 'ok', 1); sfx(tPs + 0.14, 'ok', 1, 2);
  // back to the stage: plug the holes one by one
  const tBk = W(19, '封号规则') - 0.4; hide([nft, tests], tBk, 0.3, { y: -60 }); dim(tBk + 0.2, 1, 0.5); trayClear(ALL, tBk);
  const tEnd = W(19, '想要') - 0.25, chk = (x, y, tt, i) => { const n = node(x, y, FX); sv('circle', { r: 30, fill: C.green }, n.i); sv('path', { d: 'M-14 1 L-4 11 L15 -10', fill: 'none', stroke: '#06281C', 'stroke-width': 7, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, n.i); pop(n.i, tt, { ease: 'back.out(3)' }); ring(x, y, tt, C.green, 100); sfx(tt, 'plug', 1, i); hide(n.i, tEnd - 0.1, 0.3); };
  chk(322, 1180, W(19, '一个', 0) - 0.03, 0); chk(374, 1394, W(19, '一个', 1) - 0.03, 1); chk(960, 1170, W(19, '堵上') - 0.03, 2);
  const tG = W(19, '尽量') - 0.2; for (let q = 0; q < 3; q++) { const a = sendTunnel(tG + q * 0.5, { d1: 0.75, d2: 0.5 }); trayAdd(q, a.arrive - 0.05); }
  caption(19, W(19, '堵上') + 0.4, { end: tEnd + 0.2 });
  // end card: the logo, then the comment keyword
  dim(tEnd, 0, 0.5);
  const logo = h('div', '', overlay, '<h1>CC Cabin</h1><p>Claude Code 座舱 · 安全隔离</p>'); logo.id = 'logo'; const ic = cabinIcon(sv('svg', { viewBox: '-62 -90 124 180' }, logo), 1);
  TL.fromTo(logo, { autoAlpha: 0, scale: 0.8, y: 60 }, { autoAlpha: 1, scale: 1, y: 0, duration: 0.5, ease: 'back.out(1.6)' }, tEnd + 0.2); sfx(tEnd + 0.2, 'shimmer', 0.9);
  TL.fromTo(ic.cr, { y: -200 }, { y: 0, duration: 0.6, ease: 'bounce.out' }, tEnd + 0.45); sfx(tEnd + 0.45, 'drop', 0.8); TL.fromTo(ic.cr, { y: 0 }, { y: -10, duration: 0.18, yoyo: true, repeat: 5, ease: 'sine.inOut' }, tEnd + 1.6);
  const c1 = h('div', '', overlay, '想要完整做法？评论区留'); c1.id = 'cta'; const tK = W(19, '评论区') - 0.1; show(c1, tK, 0.4, { y: 30 }, { y: 0 }); sfx(tK, 'whoosh', 0.6);
  const cm = h('div', '', overlay, '<div class="tx"><span></span><i class="cur"></i></div><div class="send">发送</div>'); cm.id = 'cmt';
  TL.fromTo(cm, { autoAlpha: 0, scale: 0.7, y: 40 }, { autoAlpha: 1, scale: 1, y: 0, duration: 0.45, ease: 'back.out(1.8)' }, tK + 0.2); sfx(tK + 0.2, 'pop', 0.9);
  const sp = cm.querySelector('.tx span'), word = 'CC 座舱', tTy = W(19, 'CC') - 0.05, tTe = W(19, '座舱') + 0.45;
  prog(sp, tTy, tTe - tTy, (e, p) => { e.textContent = word.slice(0, Math.round(p * word.length)); }); for (let q = 0; q < 5; q++) sfx(tTy + q * (tTe - tTy) / 5, 'key', 0.8, q);
  prog(cm.querySelector('.cur'), tK, D.total - tK, (e, p) => { e.style.opacity = (Math.floor(p * (D.total - tK) / 0.45) % 2) ? 0 : 1; });
  const send = cm.querySelector('.send'); TL.fromTo(send, { scale: 1 }, { scale: 0.86, duration: 0.1, yoyo: true, repeat: 1 }, tTe + 0.3); sfx(tTe + 0.3, 'send', 1); flash(tTe + 0.35, 0.18, 0.5);
  const sc = h('div', '', overlay, '仅适用于本人位于 Claude 支持地区、<br>使用本人账号和已授权网络的用户'); sc.id = 'scope'; show(sc, tK + 0.5, 0.5);
  sfx(tTe + 0.4, 'outro', 1); TL.fromTo('#black', { opacity: 0 }, { opacity: 1, duration: 0.6, ease: 'power2.in' }, D.total - 0.6);
})();
