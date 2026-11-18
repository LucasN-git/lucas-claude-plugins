import React, {useMemo} from 'react';
import {getLength, getPointAtLength, getTangentAtLength} from '@remotion/paths';
import {C, STROKE, TYPE} from './theme';
import {DrawPath, bowControl} from './Draw';
import {Write} from './Text';
import {clamp01, mix, type Pt} from './anim';
import {measureText} from './font';

// manim's geometric vocabulary (mobject/geometry.py, shape_matchers.py, svg/brace.py,
// number_line.py), as SVG parts that can draw themselves.

/** manim's Dot (radius 0.08 units ≈ 11 px), optionally growing from its centre (`t`). */
export const Dot: React.FC<{x: number; y: number; r?: number; color?: string; t?: number; opacity?: number}> = ({x, y, r = 11, color = C.ink, t = 1, opacity = 1}) =>
  t <= 0.001 || opacity <= 0.001 ? null : <circle cx={x} cy={y} r={r * t} fill={color} opacity={opacity} />;

/**
 * Arrow along a straight or bowed line with manim's filled triangular tip. `t` grows it from the
 * start (GrowArrow); the tip rides on the growing end. `dash` makes it a DashedLine arrow.
 */
export const Arrow: React.FC<{
  from: Pt;
  to: Pt;
  bow?: number;
  t?: number;
  color?: string;
  width?: number;
  tip?: number;
  dash?: string;
  opacity?: number;
  buff?: number;
}> = ({from, to, bow = 0, t = 1, color = C.ink, width = STROKE.regular, tip = 24, dash, opacity = 1, buff = 0}) => {
  const d = useMemo(() => {
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const len = Math.hypot(dx, dy) || 1;
    const a = {x: from.x + (dx / len) * buff, y: from.y + (dy / len) * buff};
    const b = {x: to.x - (dx / len) * buff, y: to.y - (dy / len) * buff};
    const c = bowControl(a, b, bow);
    return `M${a.x} ${a.y} Q${c.x} ${c.y} ${b.x} ${b.y}`;
  }, [from.x, from.y, to.x, to.y, bow, buff]);
  if (t <= 0.001 || opacity <= 0.001) return null;
  const L = getLength(d);
  const at = Math.max(0.01, L * clamp01(t));
  const end = getPointAtLength(d, at) ?? to;
  const tan = getTangentAtLength(d, at) ?? {x: 1, y: 0};
  const ang = Math.atan2(tan.y, tan.x);
  const tl = Math.min(tip, at);
  const tw = tl * 0.85;
  const base = {x: end.x - Math.cos(ang) * tl, y: end.y - Math.sin(ang) * tl};
  const nx = -Math.sin(ang);
  const ny = Math.cos(ang);
  return (
    <g opacity={opacity}>
      <DrawPath d={d} progress={clamp01((at - tl * 0.8) / L)} stroke={color} width={width} dash={dash} linecap="butt" />
      <path d={`M${end.x} ${end.y} L${base.x + (nx * tw) / 2} ${base.y + (ny * tw) / 2} L${base.x - (nx * tw) / 2} ${base.y - (ny * tw) / 2} Z`} fill={color} />
    </g>
  );
};

/** Curly brace path from a to b, its tip `depth` px out to the right of the direction a → b. */
export function bracePath(a: Pt, b: Pt, depth = 26): string {
  const L = Math.hypot(b.x - a.x, b.y - a.y);
  const ux = (b.x - a.x) / (L || 1);
  const uy = (b.y - a.y) / (L || 1);
  const nx = -uy;
  const ny = ux;
  const P = (s: number, o: number) => `${(a.x + ux * s + nx * o).toFixed(1)} ${(a.y + uy * s + ny * o).toFixed(1)}`;
  const h = depth;
  const r = Math.min(h * 0.7, L / 6);
  return `M${P(0, 0)} Q${P(0, h / 2)} ${P(r, h / 2)} L${P(L / 2 - r, h / 2)} Q${P(L / 2, h / 2)} ${P(L / 2, h)} Q${P(L / 2, h / 2)} ${P(L / 2 + r, h / 2)} L${P(L - r, h / 2)} Q${P(L, h / 2)} ${P(L, 0)}`;
}

/**
 * Brace with a written label (manim's Brace + get_text): the brace grows from its middle, then the
 * label writes itself beyond the tip. a → b runs left to right for a brace below a thing.
 */
export const Brace: React.FC<{a: Pt; b: Pt; t?: number; label?: string; color?: string; labelColor?: string; depth?: number; size?: number; italic?: boolean}> = ({
  a,
  b,
  t = 1,
  label,
  color = C.ink2,
  labelColor,
  depth = 26,
  size = TYPE.label,
  italic = false,
}) => {
  if (t <= 0.001) return null;
  const g = clamp01(t / 0.6);
  const mid = {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2};
  const L = Math.hypot(b.x - a.x, b.y - a.y);
  const nx = -(b.y - a.y) / (L || 1);
  const ny = (b.x - a.x) / (L || 1);
  const lt = clamp01((t - 0.45) / 0.55);
  const lp = {x: mid.x + nx * (depth + size * 0.95), y: mid.y + ny * (depth + size * 0.95) + size * 0.33};
  return (
    <g>
      <g transform={`translate(${mid.x} ${mid.y}) scale(${g}) translate(${-mid.x} ${-mid.y})`} opacity={g}>
        <path d={bracePath(a, b, depth)} fill="none" stroke={color} strokeWidth={STROKE.thin} strokeLinecap="round" strokeLinejoin="round" />
      </g>
      {label ? <Write x={lp.x} y={lp.y} text={label} t={lt} size={size} color={labelColor ?? color} italic={italic} /> : null}
    </g>
  );
};

/**
 * NumberLine-like axis for time (project timeline, a night in the logbook): the line draws itself,
 * ticks follow with a small lag. `cursor` (0..1) puts a thin "now" marker on it.
 */
export const TimeAxis: React.FC<{
  x0: number;
  x1: number;
  y: number;
  ticks?: number;
  majorEvery?: number;
  t?: number;
  color?: string;
  width?: number;
  tipped?: boolean;
  cursor?: number;
  cursorOpacity?: number;
  cursorColor?: string;
}> = ({x0, x1, y, ticks = 12, majorEvery = 0, t = 1, color = C.ink3, width = STROKE.thin, tipped = false, cursor, cursorOpacity = 1, cursorColor = C.ink}) => {
  if (t <= 0.001) return null;
  const lineT = clamp01(t / 0.7);
  return (
    <g>
      {tipped ? (
        <Arrow from={{x: x0, y}} to={{x: x1 + 26, y}} t={lineT} color={color} width={width} tip={18} />
      ) : (
        <DrawPath d={`M${x0} ${y} L${x1} ${y}`} progress={lineT} stroke={color} width={width} />
      )}
      {Array.from({length: ticks + 1}, (_, i) => {
        const f = i / ticks;
        const tt = clamp01((t - 0.15 - f * 0.55) / 0.3);
        if (tt <= 0) return null;
        const major = majorEvery > 0 && i % majorEvery === 0;
        const hgt = (major ? 13 : 8) * tt;
        const tx = mix(x0, x1, f);
        return <line key={i} x1={tx} y1={y - hgt} x2={tx} y2={y + hgt} stroke={color} strokeWidth={major ? width : STROKE.hair} strokeLinecap="round" />;
      })}
      {cursor !== undefined && cursorOpacity > 0.01 ? (
        <g opacity={cursorOpacity}>
          <line x1={mix(x0, x1, cursor)} y1={y - 26} x2={mix(x0, x1, cursor)} y2={y + 26} stroke={cursorColor} strokeWidth={STROKE.thin} strokeLinecap="round" />
          <path d={`M${mix(x0, x1, cursor) - 8} ${y - 36} L${mix(x0, x1, cursor) + 8} ${y - 36} L${mix(x0, x1, cursor)} ${y - 26} Z`} fill={cursorColor} />
        </g>
      ) : null}
    </g>
  );
};

/**
 * Connector of a mapping (metaphor → real world): a dashed arrow with one written word on a dark
 * backing in its middle (manim's add_background_rectangle keeps the word readable over anything).
 * `t` 0 → 0.7 draws the arrow, 0.5 → 1 writes the label. `color` is the meaning colour of the pair.
 */
export const Connector: React.FC<{
  from: Pt;
  to: Pt;
  label?: string;
  t?: number;
  bow?: number;
  color?: string;
  labelAt?: Pt;
  /** the label is italic by default; `italic={false}` sets it upright (a label in paper colour must not look like a quote) */
  italic?: boolean;
  opacity?: number;
  size?: number;
  backing?: string;
}> = ({from, to, label, t = 1, bow = 0, color = C.ink2, labelAt, opacity = 1, size = TYPE.label, backing = C.bg, italic = true}) => {
  if (t <= 0.001 || opacity <= 0.001) return null;
  const c = bowControl(from, to, bow);
  const mid = labelAt ?? {x: 0.25 * from.x + 0.5 * c.x + 0.25 * to.x, y: 0.25 * from.y + 0.5 * c.y + 0.25 * to.y};
  const lt = clamp01((t - 0.5) / 0.5);
  const w = label ? measureText(label, size, {italic}) + size * 0.8 : 0;
  return (
    <g opacity={opacity}>
      <Arrow from={from} to={to} bow={bow} t={clamp01(t / 0.7)} color={color} width={STROKE.thin} dash="12 10" tip={20} buff={10} />
      {label && lt > 0 ? (
        <g>
          <rect x={mid.x - w / 2} y={mid.y - size * 0.72} width={w} height={size * 1.25} rx={size * 0.2} fill={backing} opacity={0.82 * Math.min(1, lt * 2)} />
          <Write x={mid.x} y={mid.y + size * 0.18} text={label} t={lt} size={size} color={color} italic={italic} />
        </g>
      ) : null}
    </g>
  );
};
