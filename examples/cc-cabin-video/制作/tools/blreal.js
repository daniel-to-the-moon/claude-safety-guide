// A real run: this Mac's Chromium with ONLY --proxy-server set (SOCKS through the VM), opening the real browserleaks pages.
// The page's own script produces every row. Afterwards the two real addresses are replaced by documentation-reserved ones
// and the location rows are hidden. Prints comparisons only, never the real addresses.
const { chromium } = require('playwright-core'); const fs = require('fs');
const EXE = process.env.HOME + '/.hermes/tools/chromium-1208/chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const EXIT = '198.51.100.7', HOME4 = '203.0.113.5', out = process.argv[2], port = process.argv[3];
(async () => {
  const b = await chromium.launch({ executablePath: EXE, headless: true, args: ['--headless=new', '--proxy-server=socks5://127.0.0.1:' + port] }); const meta = {};
  for (const page of ['webrtc', 'ip']) {
    const ctx = await b.newContext({ viewport: { width: 430, height: 1400 }, deviceScaleFactor: 3 }), p = await ctx.newPage();
    // the IPv6 probe cannot succeed here (IPv6 is blocked in the VM); fail it at once instead of waiting for its timeout
    await p.route(u => u.href.includes('/api/iso_code') || u.hostname.startsWith('['), r => r.abort('addressunreachable'));
    await p.goto('https://browserleaks.com/' + page, { waitUntil: 'domcontentloaded', timeout: 60000 });
    for (let i = 0; i < 40; i++) { await p.waitForTimeout(1000); if (await p.evaluate(pg => { const t = [...document.querySelectorAll('table tr')].find(t => t.children[0] && t.children[0].innerText.trim() === 'Public IP Address'); return !!t && /\d/.test(t.children[1].innerText) && (pg === 'ip' || !!document.querySelector('#rtc-leak') && document.querySelector('#rtc-leak').innerText.trim().length > 0); }, page)) break; }
    meta[page] = await p.evaluate(({ page, EXIT, HOME4, DIRECT }) => {
      const V4 = /\b(?:\d{1,3}\.){3}\d{1,3}\b/g, rows = [...document.querySelectorAll('table tr')], key = t => t.children[0] ? t.children[0].innerText.trim().replace(/\s*:$/, '') : '', row = k => rows.find(t => key(t) === k), ips = s => s.match(V4) || [];
      const remote = ips(row(page === 'ip' ? 'IP Address' : 'IPv4 Address').children[1].innerText)[0], pub = [...new Set(rows.filter(t => key(t) === 'Public IP Address').flatMap(t => ips(t.children[1].innerText)))];
      const facts = { webrtcEqualsDirectAddress: pub.length ? pub.every(x => x === DIRECT) : null, remoteFound: !!remote, webrtcPublicCount: pub.length, webrtcDiffersFromRemote: pub.length ? pub.every(x => x !== remote) : null, verdict: [...document.querySelectorAll('#rtc-leak, .rtc-leak-tr')].map(e => e.innerText.trim()).join(' / '), ipv6Cell: row('IPv6 Address') ? row('IPv6 Address').children[1].innerText.trim() : null };
      const fix = s => s.replace(V4, m => m === remote ? EXIT : HOME4);
      let on = true, sec = ''; rows.forEach(t => { const k = key(t); if (t.classList.contains('thead')) sec = k; if (['Session Description', 'DNS Leak Test'].some(x => k.startsWith(x))) on = false; if (!on || sec === 'IP Address Location' || k === 'Hostname') t.style.display = 'none'; });
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) n.nodeValue = fix(n.nodeValue);
      document.querySelectorAll('img.flag-icon').forEach(e => { e.style.display = 'none'; e.removeAttribute('title'); e.alt = ''; }); document.querySelectorAll('a').forEach(a => { a.removeAttribute('href'); a.removeAttribute('title'); });
      const vis = rows.filter(t => t.style.display !== 'none' && t.offsetHeight), last = vis[vis.length - 1].getBoundingClientRect(), R = [];
      vis.forEach(t => { const r = t.getBoundingClientRect(); R.push({ k: key(t) || t.innerText.trim().slice(0, 40), y: Math.round(r.top + window.scrollY), h: Math.round(r.height), c: t.className }); });
      const stray = ips(document.body.innerText).filter(x => x !== EXIT && x !== HOME4).length;
      return { H: Math.ceil(last.bottom + window.scrollY + 5), R, facts, stray, text: vis.map(t => [...t.children].map(c => c.innerText.replace(/\s+/g, ' ').trim()).join(' | ')) };
    }, { page, EXIT, HOME4, DIRECT: process.env.DIRECT_ADDR || '' });
    await p.screenshot({ path: `${out}/bl-${page}.png`, clip: { x: 0, y: 0, width: 430, height: meta[page].H } });
    if (page === 'ip') { // CONSTRUCTED variant: this machine has no IPv6 route, so the IPv6 row is filled in by hand with an example address
      meta.ip6 = await p.evaluate(({ EXIT, HOME6 }) => { const rows = [...document.querySelectorAll('table tr')], key = t => t.children[0] ? t.children[0].innerText.trim().replace(/\s*:$/, '') : '', row = k => rows.find(t => key(t) === k);
        const c = row('IPv6 Address').children[1]; c.className = row('IP Address').children[1].className; c.innerHTML = row('IP Address').children[1].innerHTML.split(EXIT).join(HOME6);
        let sec = ''; rows.forEach(t => { if (t.classList.contains('thead')) sec = key(t); if (sec === 'WebRTC Leak Test') t.style.display = 'none'; });
        const vis = rows.filter(t => t.style.display !== 'none' && t.offsetHeight), last = vis[vis.length - 1].getBoundingClientRect(), R = []; vis.forEach(t => { const r = t.getBoundingClientRect(); R.push({ k: key(t), y: Math.round(r.top + window.scrollY), h: Math.round(r.height), c: t.className }); });
        return { H: Math.ceil(last.bottom + window.scrollY + 5), R, text: vis.map(t => [...t.children].map(c => c.innerText.replace(/\s+/g, ' ').trim()).join(' | ')), facts: { constructed: true }, stray: 0 }; }, { EXIT, HOME6: '2001:db8::5' });
      await p.screenshot({ path: `${out}/bl-ip6.png`, clip: { x: 0, y: 0, width: 430, height: meta.ip6.H } }); }
    await ctx.close();
  }
  fs.writeFileSync(out + '/bl.js', '// Screenshots of a real run (vid-tools/blreal.js): Chromium with only --proxy-server set, real browserleaks.com pages.\n// The two real addresses were replaced by documentation-reserved ones; flags and location rows are hidden.\n// bl-ip6.png is CONSTRUCTED: same real page, but the IPv6 row was filled in by hand with an example address.\nconst BL = ' + JSON.stringify({ w: 430, webrtc: { h: meta.webrtc.H, r: meta.webrtc.R }, ip: { h: meta.ip.H, r: meta.ip.R }, ip6: { h: meta.ip6.H, r: meta.ip6.R } }) + ';\n');
  for (const k in meta) console.log('==', k, 'H', meta[k].H, 'stray', meta[k].stray, JSON.stringify(meta[k].facts), '\n' + meta[k].text.join('\n') + '\n' + JSON.stringify(meta[k].R));
  await b.close();
})();
