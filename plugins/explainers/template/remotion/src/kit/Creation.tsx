import React from 'react';
import {interpolatePath} from '@remotion/paths';
import {C, FILL, STROKE} from './theme';
import {DrawPath} from './Draw';
import {arcPt, clamp01, mix, mixColor, type Pt} from './anim';

// manim's ways for things to come into the picture (animation/creation.py, fading.py, growing.py)
// and to turn into each other (transform.py). Each takes `t` = progress 0 → 1, normally
// `play(frame, start, dur)`; DrawBorderThenFill reads best with `play(..., doubleSmooth)`.

/** Split of DrawBorderThenFill: first half draws a 2.7 px outline, second half thickens it and fills. */
export function borderFill(t: number) {
  return {draw: clamp01(t * 2), fill: clamp01(t * 2 - 1)};
}

/**
 * DrawBorderThenFill for one closed path: the outline draws itself, then the body fills
 * (translucent by default, manim style) while the stroke settles to its final width.
 */
export const BorderFill: React.FC<{
  d: string;
  t?: number;
  stroke?: string;
  width?: number;
  fill?: string;
  fillOpacity?: number;
  opacity?: number;
  filter?: string;
}> = ({d, t = 1, stroke = C.ink, width = STROKE.regular, fill, fillOpacity = FILL.body, opacity = 1, filter}) => {
  const {draw, fill: f} = borderFill(t);
  if (draw <= 0.001 || opacity <= 0.001) return null;
  return (
    <g opacity={opacity} filter={filter}>
      {f > 0 ? <path d={d} fill={fill ?? stroke} fillOpacity={fillOpacity * f} stroke="none" /> : null}
      <DrawPath d={d} progress={draw} stroke={stroke} width={mix(STROKE.border, width, f)} />
    </g>
  );
};

/** FadeIn(shift=…, scale=…): children arrive from `shift` px away and/or from 1/scale size around `about`. */
export const FadeIn: React.FC<{t: number; shift?: Pt; scale?: number; about?: Pt; children: React.ReactNode}> = ({t, shift = {x: 0, y: 0}, scale = 1, about = {x: 0, y: 0}, children}) => {
  if (t <= 0.001) return null;
  const s = mix(1 / scale, 1, t);
  const dx = -shift.x * (1 - t);
  const dy = -shift.y * (1 - t);
  return (
    <g opacity={t} transform={`translate(${dx + about.x} ${dy + about.y}) scale(${s}) translate(${-about.x} ${-about.y})`}>
      {children}
    </g>
  );
};

/** GrowFromCenter / GrowFromPoint: children scale up from 0 at `from` to full size at `at`. */
export const Grow: React.FC<{t: number; at: Pt; from?: Pt; children: React.ReactNode}> = ({t, at, from, children}) => {
  if (t <= 0.001) return null;
  const p = from ? {x: mix(from.x, at.x, t), y: mix(from.y, at.y, t)} : at;
  return <g transform={`translate(${p.x} ${p.y}) scale(${t}) translate(${-at.x} ${-at.y})`}>{children}</g>;
};

/**
 * Transform between two shapes: the path itself bends from `a` into `b` (point interpolation via
 * @remotion/paths), colour and fill blend along. This is the signature move: one thing visibly
 * becomes another instead of being swapped.
 */
export const MorphPath: React.FC<{
  a: string;
  b: string;
  t: number;
  strokeA?: string;
  strokeB?: string;
  fillA?: string;
  fillB?: string;
  fillOpacityA?: number;
  fillOpacityB?: number;
  width?: number;
  opacity?: number;
  filter?: string;
  /** optional stroke dash pattern (butt caps, so the gaps stay open) */
  dash?: string;
}> = ({a, b, t, strokeA = C.ink, strokeB, fillA, fillB, fillOpacityA = FILL.body, fillOpacityB, width = STROKE.regular, opacity = 1, filter, dash}) => {
  if (opacity <= 0.001) return null;
  const d = t <= 0 ? a : t >= 1 ? b : interpolatePath(t, a, b);
  const stroke = mixColor(strokeA, strokeB ?? strokeA, t);
  // a fill of "none" blends as the other side's colour at opacity 0 (interpolateColors knows no "none")
  const fa0 = fillA ?? strokeA;
  const fb0 = fillB ?? (strokeB ? strokeB : fa0);
  const noneA = fa0 === 'none';
  const noneB = fb0 === 'none';
  const fa = noneA ? (noneB ? strokeA : fb0) : fa0;
  const fb = noneB ? fa : fb0;
  const fill = noneA && noneB ? 'none' : mixColor(fa, fb, t);
  const fo = mix(noneA ? 0 : fillOpacityA, noneB ? 0 : (fillOpacityB ?? fillOpacityA), t);
  return <path d={d} stroke={stroke} strokeWidth={width} strokeLinejoin="round" strokeLinecap={dash ? 'butt' : 'round'} strokeDasharray={dash} fill={fill} fillOpacity={fo} opacity={opacity} filter={filter} />;
};

/**
 * FadeTransform for compound objects that cannot morph point by point (a figure's accessory, an
 * icon into another): both are drawn at a position travelling from `from` to `to` (on a path_arc of
 * `arc` radians); `a` shrinks and fades as `b` grows in. Children draw around (0, 0).
 */
export const FadeTransform: React.FC<{t: number; from: Pt; to: Pt; arc?: number; a: React.ReactNode; b: React.ReactNode; scaleA?: number; scaleB?: number}> = ({
  t,
  from,
  to,
  arc = 0,
  a,
  b,
  scaleA = 1,
  scaleB = 1,
}) => {
  const p = arcPt(from, to, t, arc);
  return (
    <g transform={`translate(${p.x} ${p.y})`}>
      {t < 1 ? (
        <g opacity={1 - t} transform={`scale(${scaleA * (1 - 0.2 * t)})`}>
          {a}
        </g>
      ) : null}
      {t > 0 ? (
        <g opacity={t} transform={`scale(${scaleB * (0.8 + 0.2 * t)})`}>
          {b}
        </g>
      ) : null}
    </g>
  );
};
