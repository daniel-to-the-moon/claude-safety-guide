// Sweeps the timeline: at most one caption visible at a time, and none carried into a later shot.
const { chromium } = require('playwright-core');
const exe = process.env.CHROME_PATH;
(async () => {
  const b = await chromium.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(require('url').pathToFileURL(require('path').join(__dirname, '../web/index.html')).href); await p.evaluate(() => window.READY);
  const r = await p.evaluate(() => {
    const caps = [...document.querySelectorAll('.cap')], subs = [...document.querySelectorAll('.sub')], out = { bad: [], seen: {}, maxCap: 0, maxSub: 0, vis: {} };
    const vis = e => { const c = getComputedStyle(e); return c.visibility !== 'hidden' && +c.opacity > 0.5; };
    for (let t = 0; t < DATA.total; t += 0.1) {
      seek(t); const sh = DATA.shots.filter(s => t >= s.start).pop();
      const on = caps.filter(vis); out.maxCap = Math.max(out.maxCap, on.length); out.maxSub = Math.max(out.maxSub, subs.filter(vis).length);
      on.forEach(e => { const i = +e.dataset.n; out.vis[i] = (out.vis[i] || 0) + 0.1; if (i !== sh.n) out.bad.push('t=' + t.toFixed(1) + ' caption of shot ' + i + ' visible during shot ' + sh.n); });
    }
    seek(DATA.total - 0.05); out.endVisible = [...document.querySelectorAll('#overlay>*, #hud .cap, #hud .sub, #hud .corner, #hud .step, #hud .badge')].filter(vis).map(e => e.id || e.className).join(',');
    return out;
  });
  console.log('max captions at once', r.maxCap, '| max subtitles at once', r.maxSub, '| wrong-shot captions', r.bad.length, r.bad.slice(0, 4));
  console.log('caption seconds visible per shot', Object.entries(r.vis).map(([k, v]) => k + ':' + v.toFixed(1)).join(' '));
  console.log('visible at the last frame:', r.endVisible, errs.length ? 'ERRORS ' + errs.join('|') : '');
  await b.close();
})();
