// usage: node snap.js "t1,t2,..." outPrefix   -> half-size PNG per time + prints page errors and cue stats
const { chromium } = require('playwright-core');
const exe = process.env.CHROME_PATH;
const web = require('url').pathToFileURL(require('path').join(__dirname, '../web/index.html')).href;
(async () => {
  const b = await chromium.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files', '--force-color-profile=srgb', '--font-render-hinting=none'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: +(process.env.DSF || 0.5) });
  const errs = []; p.on('pageerror', e => errs.push(e.message + '\n' + (e.stack || '').split('\n').slice(1, 3).join('\n'))); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await p.goto(web); await p.waitForTimeout(600);
  if (errs.length) { console.log('ERRORS:\n' + errs.join('\n')); }
  const ok = await p.evaluate(() => window.READY ? window.READY : false).catch(e => 'READY failed ' + e.message);
  console.log('ready', ok, 'total', await p.evaluate(() => window.TOTAL), 'cues', await p.evaluate(() => window.CUES && window.CUES.length));
  const arg = process.argv[2] || '';
  const times = arg === 'shots' ? await p.evaluate(() => DATA.shots.map(s => +(s.start + s.dur * 0.72).toFixed(2))) : arg.split(',').filter(Boolean).map(Number);
  for (const t of times) { await p.evaluate(t => window.seek(t), t); await p.screenshot({ path: (process.argv[3] || '/tmp/snap') + '-' + t.toFixed(2).padStart(7, '0') + '.png' }); }
  if (process.argv[4]) require('fs').writeFileSync(process.argv[4], JSON.stringify(await p.evaluate(() => window.CUES)));
  if (errs.length) console.log('ERRORS(after):\n' + [...new Set(errs)].join('\n'));
  await b.close();
})();
