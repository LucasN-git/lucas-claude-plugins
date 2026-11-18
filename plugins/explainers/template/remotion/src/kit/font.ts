import {continueRender, delayRender, staticFile} from 'remotion';
import {FONT_SANS_FAMILY, FONT_SERIF_FAMILY} from './theme';

// Two typefaces, bundled locally so a render never touches the network; rendering waits until all
// faces are loaded.
//  - Latin Modern Roman (public/fonts/lm, GUST Font License): the LaTeX look of manim's Tex. Every
//    term, label and quote on screen is set in it; quotes in its italic.
//  - Plus Jakarta Sans (public/fonts, SIL OFL): only the small chapter line in the footer.
let started = false;

const LATIN =
  'U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD';
const LATIN_EXT =
  'U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF';

export function loadFonts(): void {
  if (started || typeof document === 'undefined') return;
  started = true;
  const handle = delayRender('fonts');
  const lm = (file: string, desc: FontFaceDescriptors) => new FontFace(FONT_SERIF_FAMILY, `url(${staticFile(`fonts/lm/${file}`)}) format('opentype')`, desc);
  const faces = [
    lm('lmroman10-regular.otf', {weight: '400', style: 'normal'}),
    lm('lmroman10-italic.otf', {weight: '400', style: 'italic'}),
    lm('lmroman10-bold.otf', {weight: '700', style: 'normal'}),
    new FontFace(FONT_SANS_FAMILY, `url(${staticFile('fonts/plus-jakarta-sans-latin-wght-normal.woff2')}) format('woff2')`, {weight: '200 800', unicodeRange: LATIN}),
    new FontFace(FONT_SANS_FAMILY, `url(${staticFile('fonts/plus-jakarta-sans-latin-ext-wght-normal.woff2')}) format('woff2')`, {weight: '200 800', unicodeRange: LATIN_EXT}),
  ];
  Promise.all(faces.map((f) => f.load()))
    .then((loaded) => {
      loaded.forEach((f) => (document.fonts as unknown as {add(face: FontFace): void}).add(f));
      return document.fonts.ready;
    })
    .then(() => continueRender(handle))
    .catch((err) => {
      console.error(err);
      continueRender(handle);
    });
}

export type FontSpec = {family?: 'serif' | 'sans'; weight?: number; italic?: boolean};

const cache = new Map<string, number>();
let ctx: CanvasRenderingContext2D | null = null;

function cssFont(size: number, {family = 'serif', weight = 400, italic = false}: FontSpec): string {
  const fam = family === 'serif' ? FONT_SERIF_FAMILY : FONT_SANS_FAMILY;
  return `${italic ? 'italic ' : ''}${weight} ${size}px '${fam}'`;
}

/** Width of a single-line text in px (falls back to an estimate before the font is loaded). */
export function measureText(text: string, size: number, spec: FontSpec = {}): number {
  const font = cssFont(size, spec);
  const key = `${font}|${text}`;
  const hit = cache.get(key);
  if (hit !== undefined) return hit;
  const ready = typeof document !== 'undefined' && document.fonts.check(font);
  if (!ctx && typeof document !== 'undefined') ctx = document.createElement('canvas').getContext('2d');
  if (!ctx || !ready) return text.length * size * 0.5;
  ctx.font = font;
  const w = ctx.measureText(text).width;
  cache.set(key, w);
  return w;
}

/** Greedy line wrap to a max width. */
export function wrapText(text: string, size: number, maxWidth: number, spec: FontSpec = {}): string[] {
  const words = text.split(/\s+/);
  const lines: string[] = [];
  let line = '';
  for (const w of words) {
    const next = line ? `${line} ${w}` : w;
    if (line && measureText(next, size, spec) > maxWidth) {
      lines.push(line);
      line = w;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}
