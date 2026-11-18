#!/usr/bin/env node
// Renders stills of one composition from a single bundle (much faster than one `remotion still`
// per frame), for checking a scene while building it.
//
//   node stills.mjs <composition-id> [--every 2] [--at 12.5,30] [--frames 0,450] [--out dir] [--scale 0.5]
//
//   --every S   one still every S seconds through the whole composition (default when nothing else is given: 2)
//   --at  list  stills at these seconds of the composition
//   --frames l  stills at these frame numbers
//   --out dir   output folder (default: out/stills/<composition-id>/), files named f<frame>.png
//   --scale x   render scale (default 1 = 1920×1080; 0.5 is enough to judge motion)
//
// Runs one browser with one tab; keep it to one render at a time on this machine.
import path from 'node:path';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const id = args[0];
if (!id || id.startsWith('--')) {
  console.error('usage: node stills.mjs <composition-id> [--every 2] [--at s,s] [--frames f,f] [--out dir] [--scale 0.5]');
  process.exit(1);
}
const opt = (name) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : undefined;
};
const out = path.resolve(opt('out') ?? path.join(here, 'out', 'stills', id));
const scale = Number(opt('scale') ?? 1);
fs.mkdirSync(out, {recursive: true});

const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'), publicDir: path.join(here, 'public')});
const browser = await openBrowser('chrome');
const composition = await selectComposition({serveUrl, id, puppeteerInstance: browser});
const fps = composition.fps;
let frames = [];
if (opt('frames')) frames = opt('frames').split(',').map(Number);
if (opt('at')) frames = frames.concat(opt('at').split(',').map((s) => Math.round(Number(s) * fps)));
if (!frames.length || opt('every')) {
  const every = Math.max(1, Math.round(Number(opt('every') ?? 2) * fps));
  for (let f = 0; f < composition.durationInFrames; f += every) frames.push(f);
}
frames = [...new Set(frames.filter((f) => f >= 0 && f < composition.durationInFrames))].sort((a, b) => a - b);
const t0 = Date.now();
for (const frame of frames) {
  const file = path.join(out, `f${String(frame).padStart(5, '0')}.png`);
  await renderStill({serveUrl, composition, frame, output: file, scale, puppeteerInstance: browser, overwrite: true});
  console.log(`${file}  (${(frame / fps).toFixed(1)} s)`);
}
await browser.close({silent: true});
console.log(`${frames.length} stills in ${((Date.now() - t0) / 1000).toFixed(0)} s → ${out}`);
