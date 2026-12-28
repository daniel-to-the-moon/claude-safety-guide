// usage: node sframe.js a,b,c  -> full-size PNG per frame + layout report (bounding boxes of the main blocks)
const { chromium } = require('playwright-core');
const H = process.env.HOME, exe = H + '/.hermes/tools/chromium-1208/chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const dir = H + '/cc-cabin-video/制作/styleframe/';
(async () => {
  const b = await chromium.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files', '--force-color-profile=srgb', '--font-render-hinting=none'] });
  for (const f of (process.argv[2] || 'a,b,c').split(',')) {
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + dir + 'frame.html#' + f); await p.waitForTimeout(500);
    const rep = await p.evaluate(() => [...document.querySelectorAll('#ui>*, #ui .panel, #ui .stamp')].map(e => { const r = e.getBoundingClientRect(); return (e.id || e.className) + ' ' + Math.round(r.left) + ',' + Math.round(r.top) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' ->' + Math.round(r.bottom); }).join(' | '));
    await p.screenshot({ path: dir + '样张-' + f.toUpperCase() + '.png' });
    console.log(f, errs.length ? 'ERRORS ' + errs.join(' ; ') : 'ok', '\n  ', rep); await p.close();
  }
  await b.close();
})();
