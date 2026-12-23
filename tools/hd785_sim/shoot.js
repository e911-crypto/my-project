// Съёмка: node shoot.js <папка web> <shots.json> <папка кадров> [ширина высота] [с кадра] [шаг] — кадры пишутся JPEG, печатается время кадра
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [, , web, shots, outd, w = 1280, h = 720, from = 0, step = 1] = process.argv, S = JSON.parse(fs.readFileSync(shots)); fs.mkdirSync(outd, { recursive: true });
const T = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html', '.bin': 'application/octet-stream' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); let f = u === '/' ? path.join(__dirname, 'film.html') : u.startsWith('/three/') ? path.join(web, 'package', u.slice(7)) : path.join(web, u); if (!path.resolve(f).startsWith(path.resolve(web)) && u !== '/') { r.writeHead(403); return r.end(); } if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': T[path.extname(f)] || 'text/html' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--js-flags=--max-old-space-size=6000'] }), p = await b.newPage({ viewport: { width: +w, height: +h } }); p.setDefaultTimeout(600000);
  p.on('console', m => { if (!/GPU stall|swiftshader|ReadPixels/i.test(m.text())) console.log('[страница]', m.text().slice(0, 600)); }); p.on('pageerror', e => console.log('[ошибка]', String(e).slice(0, 600)));
  let t = Date.now(); await p.goto(`http://127.0.0.1:${srv.address().port}/?w=${w}&h=${h}`); await p.waitForFunction('window.ready', null, { timeout: 300000 }); console.log('загрузка', ((Date.now() - t) / 1000).toFixed(1), 'с');
  for (const s of S) {
    await p.evaluate(s => film.mode(s), { ...s, frames: undefined }); if (s.cull) { const F = s.frames, k = Math.max(1, Math.floor(F.length / 12)); console.log(s.name, 'убрано невидимых', JSON.stringify(await p.evaluate(f => film.cull(f), F.filter((_, i) => i % k === 0 || i === F.length - 1)))); } t = Date.now(); let n = 0;
    for (let i = +from; i < s.frames.length; i += +step) { if (s.frames[i].same) continue; const out = path.join(outd, `${s.name}_${String(i).padStart(4, '0')}.jpg`); if (process.env.SKIP && fs.existsSync(out)) continue; const u = await p.evaluate(f => { film.draw(f); return film.shot(); }, s.frames[i]); fs.writeFileSync(path.join(outd, `${s.name}_${String(i).padStart(4, '0')}.jpg`), Buffer.from(u.split(',')[1], 'base64')); n++; }
    console.log(s.name, n, 'кадров,', ((Date.now() - t) / 1000 / Math.max(n, 1)).toFixed(2), 'с на кадр');
  }
  await b.close(); srv.close();
});
