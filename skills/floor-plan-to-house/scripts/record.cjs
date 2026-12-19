#!/usr/bin/env node
// Records a house page to video, one exact frame at a time, so a slow computer gets the same smooth 60 fps as a fast one.
// Needs Node 22+, ffmpeg on the PATH and a recent Google Chrome (set CHROME to its path if it is not found).
const HELP = `usage: node record.cjs <house.html> <out.mp4> [options]
  --style 0|1|2   record the presentation in one style (default 0)
  --full          record everything: presentation, walk, styles, evening, tour, dollhouse
  --4k            3840x2160 instead of 1920x1080
  --fast          draw at 1080p instead of shrinking a 4K picture: quicker, slightly rougher edges
  --crf N         x264 quality, lower is better (default 18)
  --every N       keep only every Nth frame, for a quick preview (try 60)`;
const { spawn, spawnSync } = require('child_process'), fs = require('fs'), http = require('http'), os = require('os'), path = require('path');

const args = process.argv.slice(2), take = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; }, flag = name => { const i = args.indexOf(name); if (i >= 0) args.splice(i, 1); return i >= 0; };
const style = Number(take('--style', 0)), crf = Number(take('--crf', 18)), every = Number(take('--every', 1)), full = flag('--full'), big = flag('--4k'), fast = flag('--fast'), [page, out] = args;
const stop = message => { console.error(message); process.exit(1); };
if (args.length !== 2 || ![0, 1, 2].includes(style) || !(crf >= 0 && crf <= 51) || !(every >= 1) || (big && fast)) stop(HELP);
if (!fs.existsSync(page)) stop('No such file: ' + page);
if (typeof WebSocket === 'undefined') stop('This script needs Node 22 or newer.');
if (spawnSync('ffmpeg', ['-version']).error) stop('ffmpeg was not found on the PATH.');
const chrome = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium'].find(p => p && fs.existsSync(p));
if (!chrome) stop('Chrome was not found. Set CHROME to the full path of the browser.');

const FPS = 60, VIEW = [1920, 1080], [W, H] = fast ? VIEW : [3840, 2160]; // normally drawn at 4K, and the 1080p file is scaled down from it
const AFTER = 63.5; // seconds that --full adds after the presentation

// Replaces the page's clocks. Once armed, time only moves when __step() is called, one video frame at a time.
const clock = `(() => {
  const now = performance.now.bind(performance), raf = window.requestAnimationFrame.bind(window), later = window.setTimeout.bind(window), born = new WeakMap();
  let armed = false, time = 0, queue = [], timers = [], id = 1;
  performance.now = () => armed ? time : now();
  window.requestAnimationFrame = f => { if (!armed) return raf(t => armed ? queue.push(f) : f(t)); queue.push(f); return id++; };
  window.setTimeout = (f, ms = 0, ...a) => { if (!armed) return later(f, ms, ...a); timers.push([time + ms, () => f(...a)]); return 0; };
  window.__arm = () => { time = now(); armed = true; };
  window.__step = () => {
    time += ${1000 / FPS};
    const due = timers.filter(t => t[0] <= time); timers = timers.filter(t => t[0] > time); due.forEach(t => t[1]());
    const run = queue; queue = []; run.forEach(f => f(time));
    for (const a of document.getAnimations()) { // CSS animations and transitions follow the same clock
      if (a.playState === 'finished') continue;
      if (!born.has(a)) { a.pause(); born.set(a, time); }
      const at = time - born.get(a); if (at >= a.effect.getComputedTiming().endTime) a.finish(); else a.currentTime = at;
    }
  };
})()`;

// Draws the 3D view and the page text over it into one canvas and posts the raw pixels. Far faster than browser screenshots.
const camera = `(() => {
  const c = document.createElement('canvas'), box = document.createElement('div'), $ = id => document.getElementById(id);
  if (!('drawElementImage' in CanvasRenderingContext2D.prototype)) throw new Error('This Chrome cannot draw page text into a canvas (drawElementImage). Update Chrome and try again.');
  const hide = document.createElement('style'); hide.textContent = '.bar,#hint,#skip,#hBar{display:none!important} #room{bottom:56px!important}'; document.head.append(hide);
  c.setAttribute('layoutsubtree', ''); c.setAttribute('content', 'drawable'); box.setAttribute('drawable', ''); c.width = ${W}; c.height = ${H};
  c.style.cssText = 'position:fixed;left:0;top:0;width:${VIEW[0]}px;height:${VIEW[1]}px;z-index:99'; box.style.cssText = 'position:relative;width:${VIEW[0]}px;height:${VIEW[1]}px;overflow:hidden;contain:layout paint';
  c.append(box); document.body.append(c); for (const id of ['title', 'room', 'hud']) box.append($(id));
  const g = c.getContext('2d', { alpha: false }), view = $('view'), ghost = $('ghost'), k = ${W / VIEW[0]};
  const chart = () => { // canvases inside the text are not drawn with it, so the chart is added by hand
    const q = box.querySelector('.h-panel canvas'); if (!q || !q.width) return; const r = q.getBoundingClientRect(), o = box.getBoundingClientRect(), panel = q.closest('.h-panel'), n = panel.getBoundingClientRect();
    const cut = /inset\\(\\S+ \\S+ ([\\d.]+)%/.exec(getComputedStyle(panel).clipPath);
    g.save(); g.beginPath(); g.rect(0, 0, ${W}, (n.top - o.top + n.height * (1 - (cut ? cut[1] / 100 : 0))) * k); g.clip();
    g.globalAlpha = getComputedStyle($('hud')).opacity * getComputedStyle($('hSide')).opacity; g.drawImage(q, (r.left - o.left) * k, (r.top - o.top) * k, r.width * k, r.height * k); g.restore();
  };
  window.__shot = () => {
    g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(view, 0, 0, ${W}, ${H});
    const fade = +getComputedStyle(ghost).opacity; if (fade > 0 && ghost.width) { g.globalAlpha = fade; g.drawImage(ghost, 0, 0, ${W}, ${H}); g.globalAlpha = 1; }
    return new Promise((done, fail) => { c.onpaint = () => { c.onpaint = null; try { g.setTransform(1, 0, 0, 1, 0, 0); g.drawElementImage(box, 0, 0, ${W}, ${H}); chart(); } catch (e) { return fail(e); }
      fetch('/frame', { method: 'POST', body: g.getImageData(0, 0, ${W}, ${H}).data }).then(r => r.ok ? done(0) : fail(new Error('frame refused')), fail); }; c.requestPaint(); });
  };
})()`;

// What --full does after the presentation has ended in Walk mode, in seconds from that moment.
const scenes = `(() => {
  const acts = [[3, () => dbg.setStyle(1)], [7.5, () => dbg.setStyle(2)], [12, () => { dbg.st.eve = true; dbg.setStyle(0); }], [16.5, () => { dbg.st.style = 1; dbg.setMode('tour'); }], [33.6, () => { dbg.st.eve = false; dbg.setStyle(2); }],
    [50.2, () => dbg.setStyle(1)], [54.2, () => document.getElementById('eve').click()], [58.2, () => dbg.setStyle(0)]];
  const [x, y, tx, ty, th] = dbg.START, from = [dbg.X(x), dbg.Z(y)], to = [dbg.X(tx), dbg.Z(ty)], far = Math.hypot(to[0] - from[0], to[1] - from[1]), dir = [(to[0] - from[0]) / far, (to[1] - from[1]) / far], yaw = Math.atan2(dir[0], dir[1]);
  const free = d => dbg.homes.every(h => h.col.every(b => Math.hypot(from[0] + dir[0] * d - Math.max(b[0], Math.min(from[0] + dir[0] * d, b[2])), from[1] + dir[1] * d - Math.max(b[1], Math.min(from[1] + dir[1] * d, b[3]))) > .3));
  let room = 0, start = null, done = 0; while (room < .9 && free(room + .05)) room += .05; // steps forward only as far as the furniture allows
  window.__scene = f => {
    if (start === null && dbg.st.mode === 'walk' && !document.body.classList.contains('fx')) start = f; if (start === null) return; const t = (f - start) / ${FPS};
    while (done < acts.length && t >= acts[done][0]) acts[done++][1]();
    if (dbg.st.mode === 'walk' && t < 17.5) { const u = t / 17.5, e = u * u * (3 - 2 * u), a = yaw + .6 * Math.sin(e * 2 * Math.PI), px = from[0] + dir[0] * room * e, pz = from[1] + dir[1] * room * e; dbg.cam.position.set(px, dbg.EYE, pz); dbg.cam.lookAt(px + Math.sin(a) * far, th, pz + Math.cos(a) * far); }
    if (dbg.st.mode === 'doll') { dbg.orbit.autoRotate = true; dbg.orbit.autoRotateSpeed = -1.1; }
  };
})()`;

const nap = ms => new Promise(r => setTimeout(r, ms));
let ffmpeg, browser, profile;
async function main() {
  const server = http.createServer((q, r) => { const url = q.url.split('?')[0];
    if (url === '/frame' && q.method === 'POST') { q.on('data', d => { if (!ffmpeg.stdin.write(d)) { q.pause(); ffmpeg.stdin.once('drain', () => q.resume()); } }); return q.on('end', () => r.end()); }
    if (url !== '/') { r.statusCode = 404; return r.end(); }
    r.setHeader('content-type', 'text/html; charset=utf-8'); r.end(fs.readFileSync(page)); });
  await new Promise(r => server.listen(0, '127.0.0.1', r));

  profile = fs.mkdtempSync(path.join(os.tmpdir(), 'house-record-'));
  browser = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', '--hide-scrollbars', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--force-color-profile=srgb', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const port = await new Promise((r, j) => { browser.stderr.on('data', d => { const m = /127\.0\.0\.1:(\d+)/.exec(d); if (m) r(m[1]); }); browser.on('exit', () => j(new Error('Chrome closed before recording started.'))); });
  const tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'), ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  const waiting = {}; let id = 0;
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { waiting[d.id](d); delete waiting[d.id]; } else if (d.method === 'Runtime.exceptionThrown') console.error('Page error:', d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); };
  const send = (method, params = {}) => new Promise((r, j) => { waiting[++id] = d => d.error ? j(new Error(`${method}: ${d.error.message}`)) : r(d.result); ws.send(JSON.stringify({ id, method, params })); });
  const run = async expression => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };

  await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: VIEW[0], height: VIEW[1], deviceScaleFactor: W / VIEW[0], mobile: false });
  await send('Page.addScriptToEvaluateOnNewDocument', { source: clock }); await send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?test&record` });
  const ready = '!!(window.homeReady && window.dbg && dbg.homes.filter(Boolean).length === 3)'; let ok = false; for (let n = 0; n < 240 && !(ok = await run(ready)); n++) await nap(500);
  if (!ok) throw new Error('The page did not finish loading in two minutes. Open it in a browser with ?test and read the console.');
  await run(camera); await run('(async () => { for (const eve of [false, true]) for (const s of [0, 1, 2]) for (const closed of [false, true]) await dbg.bake(s, eve, closed); })()');
  const length = await run('dbg.TL.at(-1).b') + (full ? AFTER : 0), total = Math.round(length * FPS) - (full ? 0 : 1);
  await run(`dbg.st.style = ${full ? 0 : style}; dbg.FX.still = true; __arm(); dbg.setMode('present')`); for (let n = 0; n < 90; n++) await run('__step()'); // let the dark stage fade in before the first frame
  await run('dbg.FX.still = false; dbg.FX.clock = 0; dbg.FX.ph = null; dbg.show(0); 0'); if (full) await run(scenes);

  const filters = [full && every === 1 && `fade=t=out:st=${length - 1.1}:d=1.05`, `scale=${big ? '' : '1920:1080:'}out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int`, 'format=yuv420p'].filter(Boolean).join(',');
  ffmpeg = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-framerate', FPS, '-i', '-', '-vf', filters, '-c:v', 'libx264', '-crf', crf, '-preset', 'medium', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const written = new Promise((r, j) => ffmpeg.on('close', code => code ? j(new Error('ffmpeg failed with code ' + code)) : r())); ffmpeg.stdin.on('error', () => {}); // a broken pipe is reported by the exit code
  const began = Date.now(); let wrote = 0; console.log(`Recording ${length.toFixed(1)} s, ${total} frames`);
  const draw = (async () => { for (let f = 0; f < total; f++) { const keep = f % every === 0; await run(`${full ? `__scene(${f});` : ''}__step();${keep ? '__shot()' : '0'}`); if (keep && ++wrote % 300 === 0) console.log(`${f + 1} of ${total}, ${((Date.now() - began) / wrote).toFixed(0)} ms per frame`); } ffmpeg.stdin.end(); })();
  await Promise.all([draw, written]); console.log(`Wrote ${out}: ${wrote} frames in ${((Date.now() - began) / 1000).toFixed(0)} s`);
}
main().then(() => 0, e => { console.error(e.message); return 1; }).then(async code => { ffmpeg?.kill(); browser?.kill(); await nap(1500); try { if (profile) fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 500 }); } catch { console.error('Could not delete the temporary folder ' + profile); } process.exit(code); });
