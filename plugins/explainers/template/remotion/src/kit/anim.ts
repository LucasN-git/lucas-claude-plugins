import {interpolateColors} from 'remotion';
import {RUN_TIME, VIDEO} from './theme';
import {smooth, thereAndBack, type Rate} from './rate';

// Frame-based animation helpers in manim's terms. An "animation" here is a number 0 → 1 computed
// from the current frame: `play(frame, start, dur)` is manim's `self.play(Anim, run_time=dur)` with
// the default rate function `smooth`. Nothing in the kit uses springs: manim has none, and its calm
// comes from `smooth` everywhere.

export type Pt = {x: number; y: number};

export const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const mixPt = (p: Pt, q: Pt, t: number): Pt => ({x: mix(p.x, q.x, t), y: mix(p.y, q.y, t)});
export const mixColor = (a: string, b: string, t: number) => interpolateColors(clamp01(t), [0, 1], [a, b]);
export const dist = (p: Pt, q: Pt) => Math.hypot(q.x - p.x, q.y - p.y);

/** Frames of manim's default run time (1 s). */
export const RUN = Math.round(RUN_TIME.default * VIDEO.fps);

/** Linear progress 0 → 1 between `start` and `start + dur` frames, clamped. */
export function progress(frame: number, start: number, dur: number): number {
  if (dur <= 0) return frame >= start ? 1 : 0;
  return clamp01((frame - start) / dur);
}

/** manim's `self.play(...)`: progress with a rate function (default `smooth`). */
export function play(frame: number, start: number, dur = RUN, rate: Rate = smooth): number {
  return rate(progress(frame, start, dur));
}

/** Alias of `play`, kept because it reads well for plain value changes. */
export const tween = play;

/** 1 → 0: the reverse of `play` (FadeOut, Uncreate). */
export function unplay(frame: number, start: number, dur = RUN, rate: Rate = smooth): number {
  return 1 - play(frame, start, dur, rate);
}

/**
 * manim's lag_ratio (Animation.get_sub_alpha): progress of member `i` of `n` in a group animation
 * that runs from `start` for `dur` frames. With lag 0 all members move together; with lag 1 they
 * run one after another (Succession); LaggedStart uses 0.05, Write about 0.2.
 */
export function lagged(frame: number, start: number, dur: number, i: number, n: number, lagRatio = 0.05, rate: Rate = smooth): number {
  const alpha = progress(frame, start, dur);
  const full = (n - 1) * lagRatio + 1;
  return rate(clamp01(alpha * full - i * lagRatio));
}

/** Piecewise value through [frame, value] keys (sorted by frame), each leg eased with `rate`. */
export function keys(frame: number, keyList: Array<[number, number]>, rate: Rate = smooth): number {
  const k = monotone(keyList);
  if (frame <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (frame <= k[i][0]) {
      const [f0, v0] = k[i - 1];
      const [f1, v1] = k[i];
      return mix(v0, v1, play(frame, f0, f1 - f0, rate));
    }
  }
  return k[k.length - 1][1];
}

/**
 * Keys whose frames come from narration cues can collide when the voice is faster than planned.
 * This keeps them in order: every key is at least one frame after the one before it.
 */
export function monotone<T>(k: Array<[number, T]>): Array<[number, T]> {
  const out: Array<[number, T]> = [];
  for (const [f, v] of k) out.push([out.length ? Math.max(f, out[out.length - 1][0] + 1) : f, v]);
  return out;
}

/** Same as `keys` but for points. */
export function keysPt(frame: number, k: Array<[number, Pt]>, rate: Rate = smooth): Pt {
  return {
    x: keys(frame, k.map(([f, p]) => [f, p.x] as [number, number]), rate),
    y: keys(frame, k.map(([f, p]) => [f, p.y] as [number, number]), rate),
  };
}

/** One there-and-back swell 0 → 1 → 0 over `dur` frames (the rate of Indicate). */
export function swell(frame: number, start: number, dur = RUN): number {
  if (frame < start || frame > start + dur) return 0;
  return thereAndBack(progress(frame, start, dur));
}

/** Slow ambient sine (camera drift, a breathing light, a rocking hull). `period` in frames. */
export function drift(frame: number, period: number, amp = 1, phase = 0): number {
  return amp * Math.sin((frame / period) * Math.PI * 2 + phase);
}

/** FadeIn(shift=…, scale=…): opacity plus the offset/scale the object travels from. */
export function fadeIn(t: number, shift: Pt = {x: 0, y: 0}, scale = 1) {
  return {opacity: t, dx: -shift.x * (1 - t), dy: -shift.y * (1 - t), scale: mix(1 / scale, 1, t)};
}

/** Point on manim's path_arc: from p to q along a circular arc of `angle` radians (positive = counterclockwise on screen). */
export function arcPt(p: Pt, q: Pt, t: number, angle: number): Pt {
  if (Math.abs(angle) < 1e-3) return mixPt(p, q, t);
  // screen y points down, so a counterclockwise arc on screen is clockwise in math coordinates
  const a = -angle;
  const vx = q.x - p.x;
  const vy = q.y - p.y;
  const cx = p.x + vx / 2 - (vy / 2) / Math.tan(a / 2);
  const cy = p.y + vy / 2 + (vx / 2) / Math.tan(a / 2);
  const th = a * t;
  const dx = p.x - cx;
  const dy = p.y - cy;
  return {x: cx + dx * Math.cos(th) - dy * Math.sin(th), y: cy + dx * Math.sin(th) + dy * Math.cos(th)};
}

/** Moves through waypoints at constant speed between `start` and `end` frames, `smooth` at both ends. */
export function walkPath(frame: number, start: number, end: number, pts: Pt[]): {p: Pt; moving: boolean; dir: number; phase: number} {
  const seg = pts.slice(1).map((p, i) => dist(pts[i], p));
  const total = seg.reduce((a, b) => a + b, 0);
  const t = play(frame, start, end - start) * total;
  const phase = t / 46; // one stride per 46 px of ground covered
  let acc = 0;
  for (let i = 0; i < seg.length; i++) {
    if (t <= acc + seg[i] || i === seg.length - 1) {
      const u = seg[i] === 0 ? 1 : clamp01((t - acc) / seg[i]);
      const dir = Math.sign(pts[i + 1].x - pts[i].x) || 1;
      return {p: mixPt(pts[i], pts[i + 1], u), moving: frame > start && frame < end, dir, phase};
    }
    acc += seg[i];
  }
  return {p: pts[pts.length - 1], moving: false, dir: 1, phase};
}

