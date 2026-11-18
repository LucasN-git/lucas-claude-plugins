// manim's rate functions (manimlib/utils/rate_functions.py), ported one to one. A rate function maps
// an animation's linear progress t in [0, 1] to eased progress. `smooth` is manim's default for every
// animation: zero first and second derivative at both ends, so nothing ever starts or stops with a jerk.

export type Rate = (t: number) => number;

const c01 = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t);

/** Bernstein-form Bezier through scalar control values (manimlib/utils/bezier.py `bezier`). */
export function bezier(points: number[]): Rate {
  const n = points.length - 1;
  const binom = (k: number) => {
    let r = 1;
    for (let i = 1; i <= k; i++) r = (r * (n - i + 1)) / i;
    return r;
  };
  return (t) => points.reduce((acc, p, k) => acc + binom(k) * (1 - t) ** (n - k) * t ** k * p, 0);
}

export const linear: Rate = (t) => t;

export const smooth: Rate = (t) => {
  const s = 1 - t;
  return t ** 3 * (10 * s * s + 5 * s * t + t * t);
};

export const rushInto: Rate = (t) => 2 * smooth(0.5 * t);
export const rushFrom: Rate = (t) => 2 * smooth(0.5 * (t + 1)) - 1;
export const slowInto: Rate = (t) => Math.sqrt(1 - (1 - t) * (1 - t));
export const doubleSmooth: Rate = (t) => (t < 0.5 ? 0.5 * smooth(2 * t) : 0.5 * (1 + smooth(2 * t - 1)));
export const thereAndBack: Rate = (t) => smooth(t < 0.5 ? 2 * t : 2 * (1 - t));

export function thereAndBackWithPause(t: number, pauseRatio = 1 / 3): number {
  const a = 2 / (1 - pauseRatio);
  if (t < 0.5 - pauseRatio / 2) return smooth(a * t);
  if (t < 0.5 + pauseRatio / 2) return 1;
  return smooth(a - a * t);
}

export const runningStart = (pullFactor = -0.5): Rate => bezier([0, 0, pullFactor, pullFactor, 1, 1, 1]);
export const overshoot = (pullFactor = 1.5): Rate => bezier([0, 0, pullFactor, pullFactor, 1, 1]);
export const notQuiteThere = (fn: Rate = smooth, proportion = 0.7): Rate => (t) => proportion * fn(t);
export const wiggle = (wiggles = 2): Rate => (t) => thereAndBack(t) * Math.sin(wiggles * Math.PI * t);

export function squish(fn: Rate, a = 0.4, b = 0.6): Rate {
  return (t) => {
    if (a === b) return a;
    if (t < a) return fn(0);
    if (t > b) return fn(1);
    return fn((t - a) / (b - a));
  };
}

export const lingering: Rate = squish(linear, 0, 0.8);
export const exponentialDecay = (halfLife = 0.1): Rate => (t) => 1 - Math.exp(-t / halfLife);

/** Clamp, then apply a rate function. */
export const rated = (t: number, rate: Rate = smooth) => rate(c01(t));
