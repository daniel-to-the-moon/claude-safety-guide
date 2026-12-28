// Real screenshot of the official help page in its narrow (phone) layout, so the text is large when placed in a 9:16 frame.
const { chromium } = require('playwright-core');
const exe = process.env.HOME + '/.hermes/tools/chromium-1208/chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const out = process.env.HOME + '/cc-cabin-video/制作/styleframe/';
(async () => {
  const b = await chromium.launch({ executablePath: exe, headless: true });
  const ctx = await b.newContext({ viewport: { width: 400, height: 1400 }, deviceScaleFactor: 3, colorScheme: 'light', locale: 'en-US' });
  const p = await ctx.newPage();
  await p.goto('https://support.claude.com/en/articles/8241253-safeguards-warnings-and-appeals', { waitUntil: 'domcontentloaded', timeout: 45000 });
  await p.waitForTimeout(3500);
  const box = await p.evaluate(() => {
    const r = e => { const q = e.getBoundingClientRect(); return { x: q.x, y: q.y + scrollY, w: q.width, h: q.height, t: e.textContent.trim().slice(0, 90) }; };
    const all = [...document.querySelectorAll('h1,h2,h3,p,li')];
    const ap = all.find(e => /^H\d$/.test(e.tagName) && e.textContent.trim() === 'Appeals');
    const intro = all.find(e => e.tagName === 'P' && e.textContent.trim().startsWith('As part of our safety process'));
    const li = [...document.querySelectorAll('li')].filter(e => /^(Repeated violations of our Usage Policy|Account creation from an unsupported location|Terms of Service violations)$/.test(e.textContent.trim()));
    // tight text boxes for each bullet (Range over the li contents)
    const tight = li.map(e => { const g = document.createRange(); g.selectNodeContents(e); const rs = [...g.getClientRects()]; return rs.map(q => ({ x: q.x, y: q.y + scrollY, w: q.width, h: q.height })); });
    return { ap: r(ap), intro: r(intro), li: li.map(r), tight, fs: getComputedStyle(li[0]).fontSize, updated: (document.body.innerText.match(/Updated[^\n]*/) || [''])[0] };
  });
  const x0 = Math.max(0, Math.min(box.ap.x, box.intro.x) - 8), y0 = box.ap.y - 6, y1 = box.li[2].y + box.li[2].h + 6, w = 400 - 2 * x0;
  await p.screenshot({ path: out + 'help-m.png', clip: { x: x0, y: y0, width: w, height: y1 - y0 } });
  const rel = q => ({ x: q.x - x0, y: q.y - y0, w: q.w, h: q.h });
  const o = { w, h: y1 - y0, fs: box.fs, updated: box.updated, ap: rel(box.ap), intro: rel(box.intro), li: box.li.map(rel), tight: box.tight.map(a => a.map(rel)), text: box.li.map(l => l.t) };
  require('fs').writeFileSync(out + 'help-m.js', 'window.HELP=' + JSON.stringify(o) + ';');
  console.log(JSON.stringify(o));
  await b.close();
})().catch(e => { console.log('ERR', e.message.slice(0, 300)); process.exit(1); });
