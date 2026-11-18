import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from './theme';
import {useGlow} from './Stage';
import {drift, mix, mixPt, type Pt} from './anim';
import {bowControl, DrawPath} from './Draw';

/**
 * A thread between two people: articulation / coordination work, the leitmotiv of the video and its
 * brightest colour. It glows faintly, sags a little and sways slowly (never still, never busy). It
 * can draw itself (`draw`), pulse (`thick`), fade, and come loose: with `loose` > 0 the end at `b`
 * lets go and hangs from `a`, its free end dropping toward `hang`.
 */
export const Thread: React.FC<{
  a: Pt;
  b: Pt;
  bow?: number;
  draw?: number;
  opacity?: number;
  thick?: number;
  loose?: number;
  hang?: Pt;
  color?: string;
  knots?: boolean;
  seed?: number;
  sway?: number;
  /** multiplies stroke widths and the sway, for threads drawn in a zoomed-out world (e.g. 0.35 on a small deck) */
  scale?: number;
}> = ({a, b, bow = 0, draw = 1, opacity = 1, thick = 0, loose = 0, hang, color = C.thread, knots = true, seed = 0, sway = 1, scale = 1}) => {
  const frame = useCurrentFrame();
  const glow_ = useGlow();
  if (draw <= 0.001 || opacity <= 0.001) return null;
  const len = Math.hypot(b.x - a.x, b.y - a.y);
  const sag = len * 0.06 + drift(frame + seed * 37, 30 * 4.3, 4 * sway * scale, seed);
  const ctrl = bowControl(a, b, bow);
  const tight = {x: ctrl.x, y: ctrl.y + sag};
  const dir = Math.sign(b.x - a.x) || 1;
  const hangPt = hang ?? {x: a.x + dir * 60 * scale, y: a.y + 150 * scale};
  const swing = drift(frame + seed * 53, 30 * 3.1, 10 * loose * scale, seed + 1);
  const end = mixPt(b, {x: hangPt.x + swing, y: hangPt.y}, loose);
  // the loose end leaves `a` toward the side it hangs on (which need not be the side of `b`); a hang
  // point almost straight below `a` gets a shorter sideways lead so the curve does not hook
  const side = Math.sign(hangPt.x - a.x) || dir;
  const lead = Math.min(70 * scale, Math.max(12 * scale, Math.abs(hangPt.x - a.x) * 0.8));
  const hangCtrl = {x: a.x + side * lead, y: a.y + 10 * scale};
  const c = mixPt(tight, hangCtrl, loose);
  const d = `M${a.x} ${a.y} Q${c.x} ${c.y} ${end.x} ${end.y}`;
  const w = mix(4, 8, thick) * scale;
  return (
    <g opacity={opacity}>
      <DrawPath d={d} progress={draw} stroke={color} width={w * 2.4} opacity={0.32 + 0.3 * thick} filter={glow_.s} />
      <DrawPath d={d} progress={draw} stroke={color} width={w} />
      {knots ? <circle cx={a.x} cy={a.y} r={w * 0.95} fill={color} /> : null}
      {knots && draw >= 1 ? <circle cx={end.x} cy={end.y} r={w * 0.95 * (1 - Math.min(1, loose * 3))} fill={color} /> : null}
      {loose > 0.05 && draw >= 1 ? (
        <g opacity={Math.min(1, loose * 2)} stroke={color} strokeWidth={w * 0.5} strokeLinecap="round">
          <line x1={end.x} y1={end.y} x2={end.x - 6 * scale} y2={end.y + 11 * scale} />
          <line x1={end.x} y1={end.y} x2={end.x + 6 * scale} y2={end.y + 11 * scale} />
        </g>
      ) : null}
    </g>
  );
};
