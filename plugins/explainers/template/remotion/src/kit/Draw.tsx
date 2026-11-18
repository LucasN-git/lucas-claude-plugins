import React from 'react';
import {useUid} from './Stage';
import {C, STROKE} from './theme';
import type {Pt} from './anim';

/**
 * ShowCreation: a stroke that draws itself from its start (`progress` 0 → 1); `from` > 0 erases the
 * start again (Uncreate from the front, or a passing segment). Solid strokes use pathLength=1 dashes;
 * a dashed line is revealed through a growing mask so the dash pattern itself never crawls.
 */
export const DrawPath: React.FC<{
  d: string;
  progress?: number;
  from?: number;
  stroke?: string;
  width?: number;
  dash?: string;
  opacity?: number;
  fill?: string;
  fillOpacity?: number;
  linecap?: 'round' | 'butt';
  filter?: string;
}> = ({d, progress = 1, from = 0, stroke = C.ink, width = STROKE.regular, dash, opacity = 1, fill = 'none', fillOpacity = 1, linecap = 'round', filter}) => {
  const id = useUid('draw');
  if (progress - from <= 0.001 || opacity <= 0.001) return null;
  const whole = progress >= 1 && from <= 0;
  if (!dash) {
    const len = progress - from;
    return (
      <path
        d={d}
        fill={fill}
        fillOpacity={fillOpacity}
        stroke={stroke}
        strokeWidth={width}
        strokeLinecap={linecap}
        strokeLinejoin="round"
        opacity={opacity}
        pathLength={1}
        strokeDasharray={whole ? undefined : `${len} ${2}`}
        strokeDashoffset={whole ? undefined : -from}
        filter={filter}
      />
    );
  }
  return (
    <g opacity={opacity} filter={filter}>
      <mask id={id} maskUnits="userSpaceOnUse" x={-6000} y={-6000} width={14000} height={14000}>
        <path d={d} fill="none" stroke="#fff" strokeWidth={width + 10} strokeLinecap="butt" pathLength={1} strokeDasharray={`${progress - from} 2`} strokeDashoffset={-from} />
      </mask>
      <path d={d} fill={fill} fillOpacity={fillOpacity} stroke={stroke} strokeWidth={width} strokeLinecap={linecap} strokeDasharray={dash} mask={`url(#${id})`} />
    </g>
  );
};

/** Polyline through points as a path string. */
export function polyPath(pts: Pt[], close = false): string {
  return pts.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ') + (close ? ' Z' : '');
}

/** Smooth curve through points (Catmull-Rom as cubic Beziers), for organic lines that still pass every point. */
export function smoothPath(pts: Pt[], close = false, tension = 1): string {
  if (pts.length < 2) return '';
  const p = close ? [pts[pts.length - 1], ...pts, pts[0], pts[1]] : [pts[0], ...pts, pts[pts.length - 1]];
  let d = `M${p[1].x.toFixed(1)} ${p[1].y.toFixed(1)}`;
  for (let i = 1; i < p.length - 2; i++) {
    const c1 = {x: p[i].x + ((p[i + 1].x - p[i - 1].x) / 6) * tension, y: p[i].y + ((p[i + 1].y - p[i - 1].y) / 6) * tension};
    const c2 = {x: p[i + 1].x - ((p[i + 2].x - p[i].x) / 6) * tension, y: p[i + 1].y - ((p[i + 2].y - p[i].y) / 6) * tension};
    d += ` C${c1.x.toFixed(1)} ${c1.y.toFixed(1)} ${c2.x.toFixed(1)} ${c2.y.toFixed(1)} ${p[i + 1].x.toFixed(1)} ${p[i + 1].y.toFixed(1)}`;
  }
  return d + (close ? ' Z' : '');
}

/** Samples y = f(x) between x0 and x1. */
export function sampleFn(f: (x: number) => number, x0: number, x1: number, n = 120): Pt[] {
  return Array.from({length: n + 1}, (_, i) => {
    const x = x0 + ((x1 - x0) * i) / n;
    return {x, y: f(x)};
  });
}

/** Deterministic pseudo-random number in [0, 1) from an integer seed (no Math.random in renders). */
export function hash01(seed: number): number {
  const s = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
}

/**
 * Hand-drawn version of a polyline: resamples it and offsets every point sideways by a small,
 * fixed (seeded, never animated) wobble, then smooths. Use for the storybook strokes of the metaphor
 * world; the jitter never changes from frame to frame, so it costs no bitrate.
 */
export function handPath(pts: Pt[], amount = 2.2, seed = 1, step = 26, close = false): string {
  const out: Pt[] = [];
  for (let i = 0; i < pts.length - 1 + (close ? 1 : 0); i++) {
    const a = pts[i];
    const b = pts[(i + 1) % pts.length];
    const len = Math.hypot(b.x - a.x, b.y - a.y);
    const n = Math.max(1, Math.round(len / step));
    const nx = -(b.y - a.y) / (len || 1);
    const ny = (b.x - a.x) / (len || 1);
    for (let k = 0; k < n; k++) {
      const t = k / n;
      const w = (hash01(seed * 97 + i * 13 + k) - 0.5) * 2 * amount;
      out.push({x: a.x + (b.x - a.x) * t + nx * w, y: a.y + (b.y - a.y) * t + ny * w});
    }
  }
  if (!close) out.push(pts[pts.length - 1]);
  return smoothPath(out, close);
}

/** Quadratic curve a → b bowed sideways by `bow` px (negative = to the left of a→b, i.e. upward for left-to-right). */
export function bowPath(a: Pt, b: Pt, bow: number): string {
  const c = bowControl(a, b, bow);
  return `M${a.x} ${a.y} Q${c.x} ${c.y} ${b.x} ${b.y}`;
}

export function bowControl(a: Pt, b: Pt, bow: number): Pt {
  const mx = (a.x + b.x) / 2;
  const my = (a.y + b.y) / 2;
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const len = Math.hypot(dx, dy) || 1;
  return {x: mx + (dy / len) * bow * -1, y: my + (dx / len) * bow};
}

/** Regular polygon path (hexagon: n = 6), centred at (cx, cy), first vertex at angle `rot` (rad). */
export function polygonPath(cx: number, cy: number, r: number, n: number, rot = -Math.PI / 2): string {
  return polyPath(
    Array.from({length: n}, (_, i) => ({x: cx + Math.cos(rot + (i * 2 * Math.PI) / n) * r, y: cy + Math.sin(rot + (i * 2 * Math.PI) / n) * r})),
    true,
  );
}

/** Rounded rectangle path (centred), drawn clockwise from the top-left corner. */
export function roundRectPath(cx: number, cy: number, w: number, h: number, r: number): string {
  const x = cx - w / 2;
  const y = cy - h / 2;
  r = Math.min(r, w / 2, h / 2);
  return `M${x + r} ${y} H${x + w - r} A${r} ${r} 0 0 1 ${x + w} ${y + r} V${y + h - r} A${r} ${r} 0 0 1 ${x + w - r} ${y + h} H${x + r} A${r} ${r} 0 0 1 ${x} ${y + h - r} V${y + r} A${r} ${r} 0 0 1 ${x + r} ${y} Z`;
}

/** Circle as a path (so it can draw itself and morph), starting at angle `start` (rad), clockwise on screen. */
export function circlePath(cx: number, cy: number, r: number, start = -Math.PI / 2): string {
  const p = (a: number) => `${(cx + Math.cos(a) * r).toFixed(2)} ${(cy + Math.sin(a) * r).toFixed(2)}`;
  return `M${p(start)} A${r} ${r} 0 1 1 ${p(start + Math.PI)} A${r} ${r} 0 1 1 ${p(start + 2 * Math.PI - 1e-4)} Z`;
}
