import React, {useMemo} from 'react';
import {getLength, getPointAtLength} from '@remotion/paths';
import {C, M, STROKE} from './theme';
import {useGlow, useUid} from './Stage';
import {DrawPath, circlePath, roundRectPath} from './Draw';
import {clamp01, mix, type Pt} from './anim';
import {thereAndBack} from './rate';

// manim's ways to point at something that is already there (animation/indication.py). All take
// `t` = linear progress 0 → 1 of the indication (`progress(frame, start, dur)`), because each
// applies its own manim rate internally (Indicate: there_and_back, FocusOn: smooth).

/**
 * Indicate: the object swells to 1.2× around `about` and back, glowing in `color` at the peak.
 * manim tints the object yellow; here the default is white so the meaning colours keep their meaning.
 */
export const Indicate: React.FC<{t: number; about: Pt; scale?: number; color?: string; children: React.ReactNode}> = ({t, about, scale = 1.2, color = C.ink, children}) => {
  const id = useUid('ind');
  const v = t <= 0 || t >= 1 ? 0 : thereAndBack(t);
  const s = mix(1, scale, v);
  const tr = `translate(${about.x} ${about.y}) scale(${s}) translate(${-about.x} ${-about.y})`;
  if (v <= 0.001) return <>{children}</>;
  return (
    <g transform={tr}>
      <filter id={id} x="-50%" y="-50%" width="200%" height="200%">
        <feGaussianBlur in="SourceAlpha" stdDeviation={8} result="b" />
        <feFlood floodColor={color} />
        <feComposite in2="b" operator="in" />
      </filter>
      <g filter={`url(#${id})`} opacity={0.9 * v}>
        {children}
      </g>
      {children}
    </g>
  );
};

type Sample = {x: number; y: number};

function useSamples(d: string, n: number): Sample[] {
  return useMemo(() => {
    const len = getLength(d);
    // the very end can fall a rounding error past the path, where getPointAtLength finds nothing; sample
    // a hair before it, and if a point is still missing, repeat the last good one (never (0, 0), which
    // would draw a stray line to the top-left corner)
    const out: Sample[] = [];
    for (let i = 0; i <= n; i++) {
      const p = getPointAtLength(d, Math.min((len * i) / n, len * (1 - 1e-6)));
      out.push(p ?? out[out.length - 1] ?? getPointAtLength(d, 0) ?? {x: 0, y: 0});
    }
    return out;
  }, [d, n]);
}

/**
 * VShowPassingFlash: a bright stretch travels along a path, its width a gaussian bump that is
 * `timeWidth` of the path long. On a line this is the "light running along the wire"; around an
 * outline it is FlashAround. `t` 0 → 1 moves the bump from before the start to past the end.
 */
export const PassingFlash: React.FC<{d: string; t: number; timeWidth?: number; width?: number; color?: string; samples?: number; glow?: boolean}> = ({
  d,
  t,
  timeWidth = 0.3,
  width = STROKE.bold,
  color = C.ink,
  samples = 120,
  glow = true,
}) => {
  const pts = useSamples(d, samples);
  const glow_ = useGlow();
  if (t <= 0 || t >= 1) return null;
  const tw = timeWidth;
  const sigma = tw / 6;
  const mu = mix(-tw / 2, 1 + tw / 2, t);
  const segs: React.ReactNode[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const x = (i + 0.5) / (pts.length - 1);
    if (Math.abs(x - mu) > 3 * sigma) continue;
    const z = (x - mu) / sigma;
    const w = width * Math.exp(-0.5 * z * z);
    if (w < 0.3) continue;
    segs.push(<line key={i} x1={pts[i].x} y1={pts[i].y} x2={pts[i + 1].x} y2={pts[i + 1].y} strokeWidth={w} />);
  }
  return (
    <g stroke={color} strokeLinecap="round">
      {glow ? (
        <g filter={glow_.s} opacity={0.8}>
          {segs}
        </g>
      ) : null}
      {segs}
    </g>
  );
};

/** FlashAround: a light runs once around a rounded rectangle (or circle with `circle`) around the box. */
export const FlashAround: React.FC<{t: number; cx: number; cy: number; w: number; h: number; circle?: boolean; color?: string; width?: number}> = ({
  t,
  cx,
  cy,
  w,
  h,
  circle = false,
  color = C.ink,
  width = STROKE.bold,
}) => {
  const d = circle ? circlePath(cx, cy, Math.max(w, h) / 2, -Math.PI / 2) : roundRectPath(cx, cy, w, h, Math.min(24, h / 2));
  return <PassingFlash d={d} t={t} timeWidth={1} width={width} color={color} samples={160} />;
};

/** Flash: twelve short rays burst out of a point and retract (ShowCreationThenDestruction on each). */
export const Flash: React.FC<{t: number; at: Pt; color?: string; radius?: number; length?: number; rays?: number; width?: number}> = ({
  t,
  at,
  color = C.ink,
  radius = 64,
  length = 30,
  rays = 12,
  width = STROKE.thin,
}) => {
  if (t <= 0 || t >= 1) return null;
  // ShowCreationThenDestruction = ShowPassingFlash with time_width 2: upper = 3t, lower = upper - 2
  const upper = Math.min(1, 3 * t);
  const lower = Math.max(0, 3 * t - 2);
  return (
    <g stroke={color} strokeWidth={width} strokeLinecap="round">
      {Array.from({length: rays}, (_, i) => {
        const a = (i / rays) * Math.PI * 2;
        const r0 = radius - length;
        const p = (f: number) => ({x: at.x + Math.cos(a) * (r0 + length * f), y: at.y + Math.sin(a) * (r0 + length * f)});
        const p0 = p(lower);
        const p1 = p(upper);
        return <line key={i} x1={p0.x} y1={p0.y} x2={p1.x} y2={p1.y} />;
      })}
    </g>
  );
};

/** FocusOn: a soft grey disc as large as the frame closes in on the point and vanishes there (2 s). */
export const FocusOn: React.FC<{t: number; at: Pt; color?: string}> = ({t, at, color = M.GREY_C}) => {
  if (t <= 0 || t >= 1) return null;
  const s = t * t * t * (10 - 15 * t + 6 * t * t); // smooth
  const r = mix(1500, 0, s);
  return <circle cx={at.x} cy={at.y} r={r} fill={color} opacity={0.2 * s} />;
};

/** CircleIndicate: a circle around the object appears and recedes once (there_and_back). */
export const CircleIndicate: React.FC<{t: number; at: Pt; r: number; color?: string}> = ({t, at, r, color = C.ink}) => {
  if (t <= 0 || t >= 1) return null;
  const v = thereAndBack(t);
  return <circle cx={at.x} cy={at.y} r={r * mix(1 / 1.2, 1, v)} fill="none" stroke={color} strokeWidth={STROKE.thin} opacity={v} />;
};

/** SurroundingRectangle that draws itself (ShowCreation), e.g. to frame a term or a part of a picture. */
export const SurroundRect: React.FC<{t: number; cx: number; cy: number; w: number; h: number; color?: string; width?: number; r?: number}> = ({
  t,
  cx,
  cy,
  w,
  h,
  color = C.ink,
  width = STROKE.thin,
  r = 10,
}) => <DrawPath d={roundRectPath(cx, cy, w, h, r)} progress={clamp01(t)} stroke={color} width={width} />;
