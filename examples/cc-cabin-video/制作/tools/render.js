// usage: node render.js <t0> <t1> <fps> <out.mp4>   -> seeks every frame, pipes JPEG screenshots into ffmpeg
const { chromium } = require('playwright-core');
const { spawn } = require('child_process');
const exe = process.env.CHROME_PATH;
const FF = process.env.FFMPEG || 'ffmpeg';
const { pathToFileURL } = require('url');
const path = require('path');
const [t0, t1, fps, out] = [+process.argv[2], +process.argv[3], +process.argv[4], process.argv[5]];
(async () => {
  const b = await chromium.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files', '--force-color-profile=srgb', '--font-render-hinting=none', '--disable-lcd-text', '--use-angle=metal', '--enable-gpu-rasterization', '--ignore-gpu-blocklist', '--enable-zero-copy'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(pathToFileURL(path.join(__dirname, '../web/index.html')).href); await p.evaluate(() => window.READY);
  const cdp = await p.context().newCDPSession(p);
  if (process.argv[6]) { await p.evaluate(t => window.seek(t), t0); require('fs').writeFileSync(process.argv[6], Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'png' })).data, 'base64')); await b.close(); return; }
  const ff = spawn(FF, ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-threads', '2', '-preset', 'fast', '-crf', '15', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n0 = Math.round(t0 * fps), n1 = Math.round(t1 * fps), st = Date.now();
  for (let n = n0; n < n1; n++) {
    await p.evaluate(t => window.seek(t), n / fps);
    const buf = Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 97, optimizeForSpeed: true })).data, 'base64');
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((n - n0) % 300 === 299) console.log(out.split('/').pop(), n - n0 + 1, '/', n1 - n0, ((Date.now() - st) / (n - n0 + 1)).toFixed(0) + 'ms/f');
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  console.log('done', out.split('/').pop(), n1 - n0, 'frames', ((Date.now() - st) / 1000).toFixed(1) + 's', errs.length ? 'ERRORS ' + errs.slice(0, 3).join(' | ') : '');
})();
