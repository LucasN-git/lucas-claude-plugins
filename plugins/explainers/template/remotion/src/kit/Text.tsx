import React from 'react';
import {C, STROKE, TYPE} from './theme';
import {measureText, wrapText, type FontSpec} from './font';
import {clamp01, mix} from './anim';
import {linear, smooth} from './rate';

// Text in the LaTeX look of manim's Tex (Latin Modern Roman), animated like manim's Write: every
// glyph first traces its outline, then fills, glyphs staggered with lag_ratio = min(4 / (n + 1), 0.2).
// Recommended run time: 1 s up to 15 glyphs, 2 s beyond (manim's own rule; `writeTime` returns it).

/** manim's Write run time in seconds for a text with `n` glyphs. */
export const writeTime = (text: string) => (text.replace(/\s/g, '').length < 15 ? 1 : 2);

type Glyph = {ch: string; x: number; w: number; idx: number};

function layoutLine(text: string, size: number, spec: FontSpec, startIdx: number): {glyphs: Glyph[]; width: number} {
  const glyphs: Glyph[] = [];
  let idx = startIdx;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    const x = measureText(text.slice(0, i), size, spec);
    const w = measureText(ch, size, spec);
    if (ch.trim()) glyphs.push({ch, x, w, idx: idx++});
  }
  return {glyphs, width: measureText(text, size, spec)};
}

/** Write progress of glyph i of n for the whole-text progress t (manim's Write with linear rate). */
function glyphT(t: number, i: number, n: number): number {
  const lag = Math.min(4 / (n + 1), 0.2);
  const full = (n - 1) * lag + 1;
  return linear(clamp01(t * full - i * lag));
}

const Glyphs: React.FC<{glyphs: Glyph[]; n: number; t: number; x0: number; y: number; size: number; color: string; spec: FontSpec}> = ({glyphs, n, t, x0, y, size, color, spec}) => (
  <>
    {glyphs.map((g) => {
      const gt = glyphT(t, g.idx, n);
      if (gt <= 0) return null;
      const border = clamp01(gt * 2);
      const fill = smooth(clamp01(gt * 2 - 1));
      // outline length is unknown for a glyph; this estimate over-covers, so every outline completes
      const per = Math.max(size * 1.8, g.w * 2.4 + size * 1.5);
      return (
        <text
          key={g.idx}
          x={x0 + g.x}
          y={y}
          fontSize={size}
          fontStyle={spec.italic ? 'italic' : 'normal'}
          fontWeight={spec.weight ?? 400}
          fill={color}
          fillOpacity={fill}
          stroke={color}
          strokeWidth={fill >= 1 ? 0 : mix(STROKE.border * 0.55, 0, fill)}
          strokeDasharray={border >= 1 ? undefined : `${per} ${per}`}
          strokeDashoffset={border >= 1 ? undefined : per * (1 - border)}
          strokeLinejoin="round"
        >
          {g.ch}
        </text>
      );
    })}
  </>
);

/**
 * One line of text written in (manim Write). `t` = 0 → 1 over the write (use `play(frame, at,
 * T.s(writeTime(text)), linear)` for manim's exact pace; `play` with smooth also reads well).
 */
export const Write: React.FC<{
  x: number;
  y: number;
  text: string;
  t?: number;
  size?: number;
  color?: string;
  italic?: boolean;
  weight?: number;
  anchor?: 'start' | 'middle' | 'end';
  opacity?: number;
}> = ({x, y, text, t = 1, size = TYPE.term, color = C.ink, italic = false, weight = 400, anchor = 'middle', opacity = 1}) => {
  if (t <= 0 || opacity <= 0.001) return null;
  const spec: FontSpec = {italic, weight};
  const {glyphs, width} = layoutLine(text, size, spec, 0);
  const x0 = anchor === 'start' ? x : anchor === 'end' ? x - width : x - width / 2;
  return (
    <g opacity={opacity}>
      <Glyphs glyphs={glyphs} n={glyphs.length} t={t} x0={x0} y={y} size={size} color={color} spec={spec} />
    </g>
  );
};

/** Several lines written as one continuous Write (wrapped to `width`), centred on x. Returns its height via `lineHeight`. */
export const WriteBlock: React.FC<{
  x: number;
  y: number;
  text: string;
  width: number;
  t?: number;
  size?: number;
  color?: string;
  italic?: boolean;
  weight?: number;
  lineHeight?: number;
  anchor?: 'start' | 'middle';
  opacity?: number;
}> = ({x, y, text, width, t = 1, size = TYPE.quote, color = C.ink, italic = false, weight = 400, lineHeight = 1.3, anchor = 'middle', opacity = 1}) => {
  if (t <= 0 || opacity <= 0.001) return null;
  const spec: FontSpec = {italic, weight};
  const lines = wrapText(text, size, width, spec);
  let idx = 0;
  const laid = lines.map((l) => {
    const r = layoutLine(l, size, spec, idx);
    idx += r.glyphs.length;
    return r;
  });
  return (
    <g opacity={opacity}>
      {laid.map((l, i) => (
        <Glyphs key={i} glyphs={l.glyphs} n={idx} t={t} x0={anchor === 'start' ? x : x - l.width / 2} y={y + i * size * lineHeight} size={size} color={color} spec={spec} />
      ))}
    </g>
  );
};

/** Number of lines a WriteBlock will take (to centre a block vertically before drawing it). */
export function blockLines(text: string, width: number, size: number = TYPE.quote, italic = false): number {
  return wrapText(text, size, width, {italic}).length;
}

/**
 * A term from the paper (a concept name): LaTeX look, written in, optionally underlined by a line
 * that draws itself after the word (manim's Underline + ShowCreation). Colour by meaning.
 */
export const Term: React.FC<{x: number; y: number; text: string; t?: number; size?: number; color?: string; underline?: boolean; anchor?: 'start' | 'middle' | 'end'; opacity?: number; italic?: boolean}> = ({
  x,
  y,
  text,
  t = 1,
  size = TYPE.term,
  color = C.ink,
  underline = false,
  anchor = 'middle',
  opacity = 1,
  italic = false,
}) => {
  if (t <= 0 || opacity <= 0.001) return null;
  const w = measureText(text, size, {italic});
  const x0 = anchor === 'start' ? x : anchor === 'end' ? x - w : x - w / 2;
  const u = clamp01((t - 0.6) / 0.4);
  return (
    <g opacity={opacity}>
      <Write x={x} y={y} text={text} t={clamp01(t / 0.85)} size={size} color={color} anchor={anchor} italic={italic} />
      {underline && u > 0 ? <line x1={x0} y1={y + size * 0.22} x2={x0 + w * smooth(u)} y2={y + size * 0.22} stroke={color} strokeWidth={STROKE.thin} strokeLinecap="round" /> : null}
    </g>
  );
};

/** Plain label (already present; fades with `opacity`). Serif by default; `sans` only for UI-like chrome. */
export const Label: React.FC<{
  x: number;
  y: number;
  text: string;
  size?: number;
  color?: string;
  anchor?: 'start' | 'middle' | 'end';
  opacity?: number;
  italic?: boolean;
  sans?: boolean;
  weight?: number;
}> = ({x, y, text, size = TYPE.label, color = C.ink2, anchor = 'middle', opacity = 1, italic = false, sans = false, weight}) =>
  opacity <= 0.001 ? null : (
    <text
      x={x}
      y={y}
      textAnchor={anchor}
      fontSize={size}
      fill={color}
      opacity={opacity}
      fontStyle={italic ? 'italic' : 'normal'}
      fontWeight={weight ?? (sans ? 600 : 400)}
      fontFamily={sans ? `'Plus Jakarta Sans', sans-serif` : undefined}
    >
      {text}
    </text>
  );

/** Old name of Label. */
export const Caption = Label;

/**
 * A quotation from the paper: italic Latin Modern in the paper colour (words of the paper are paper),
 * between typographic quotes, written in over `t`. A short source line can follow (`source`).
 * Centred on (x, y) = the middle of the block. Keep quotes to the ones the storyboard names.
 */
export const Quote: React.FC<{x: number; y: number; text: string; t?: number; width?: number; size?: number; source?: string; opacity?: number; color?: string}> = ({
  x,
  y,
  text,
  t = 1,
  width = 1300,
  size = TYPE.quote,
  source,
  opacity = 1,
  color = C.paper,
}) => {
  if (t <= 0 || opacity <= 0.001) return null;
  const full = `“${text}”`;
  const n = blockLines(full, width, size, true);
  const lh = size * 1.3;
  const top = y - ((n - 1) * lh) / 2 + size * 0.32;
  const srcT = clamp01((t - 0.85) / 0.15);
  return (
    <g opacity={opacity}>
      <WriteBlock x={x} y={top} text={full} width={width} t={clamp01(t / 0.9)} size={size} color={color} italic />
      {source && srcT > 0 ? <Label x={x} y={top + n * lh + 6} text={source} size={TYPE.small} color={C.mute} opacity={srcT} /> : null}
    </g>
  );
};
