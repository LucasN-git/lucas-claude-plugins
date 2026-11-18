import React from 'react';
import {C} from './theme';
import {useUid} from './Stage';
import {hash01, handPath} from './Draw';
import {mixColor} from './anim';

// Atmosphere for the metaphor world: light, time of day, sky, weather. Everything here is calm and
// static or slowly moving as a whole: no animated noise, no flickering textures (they would cost
// the bitrate the 50 MB budget does not have). Soft gradients are fine.

/** Vertical sky gradient over a rect (default: the whole frame plus margin for camera moves). */
export const Sky: React.FC<{top: string; bottom: string; x?: number; y?: number; w?: number; h?: number}> = ({top, bottom, x = -600, y = -600, w = 3120, h = 2280}) => {
  const id = useUid('sky');
  return (
    <g>
      <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={top} />
        <stop offset="1" stopColor={bottom} />
      </linearGradient>
      <rect x={x} y={y} width={w} height={h} fill={`url(#${id})`} />
    </g>
  );
};

/** Sky colours through a night: 0 = dusk, 1 = deep night, 2 = dawn. Returns [top, horizon]. */
export function skyAt(phase: number): [string, string] {
  if (phase <= 1) return [mixColor('#14263F', C.night, phase), mixColor('#2E3C5A', C.nightLow, phase)];
  const t = phase - 1;
  return [mixColor(C.night, C.morning, t), mixColor(C.nightLow, C.dawn, t)];
}

/** A soft round light (moon halo, lamp, sunrise): radial gradient, no filter. */
export const SoftLight: React.FC<{x: number; y: number; r: number; color: string; opacity?: number}> = ({x, y, r, color, opacity = 1}) => {
  const id = useUid('light');
  if (opacity <= 0.001) return null;
  return (
    <g opacity={opacity}>
      <radialGradient id={id}>
        <stop offset="0" stopColor={color} stopOpacity={0.55} />
        <stop offset="0.35" stopColor={color} stopOpacity={0.18} />
        <stop offset="1" stopColor={color} stopOpacity={0} />
      </radialGradient>
      <circle cx={x} cy={y} r={r} fill={`url(#${id})`} />
    </g>
  );
};

/** Stars at fixed seeded positions inside a rect; `opacity` fades them as a whole (no twinkle). */
export const Stars: React.FC<{count?: number; x?: number; y?: number; w?: number; h?: number; opacity?: number; seed?: number}> = ({count = 60, x = -200, y = -150, w = 2320, h = 560, opacity = 1, seed = 3}) =>
  opacity <= 0.001 ? null : (
    <g opacity={opacity} fill={C.moon}>
      {Array.from({length: count}, (_, i) => {
        const r = 0.8 + hash01(seed * 31 + i * 7) * 1.9;
        return <circle key={i} cx={x + hash01(seed + i * 3.1) * w} cy={y + hash01(seed * 5 + i * 1.7) ** 1.4 * h} r={r} opacity={0.35 + 0.6 * hash01(i * 11 + seed)} />;
      })}
    </g>
  );

/** Crescent moon with a halo. */
export const Moon: React.FC<{x: number; y: number; r?: number; opacity?: number; bg?: string}> = ({x, y, r = 34, opacity = 1}) => {
  const id = useUid('moon');
  if (opacity <= 0.001) return null;
  return (
    <g opacity={opacity}>
      <SoftLight x={x} y={y} r={r * 5} color={C.moon} opacity={0.5} />
      <mask id={id}>
        <rect x={x - r * 2} y={y - r * 2} width={r * 4} height={r * 4} fill="#000" />
        <circle cx={x} cy={y} r={r} fill="#fff" />
        <circle cx={x + r * 0.45} cy={y - r * 0.3} r={r * 0.9} fill="#000" />
      </mask>
      <circle cx={x} cy={y} r={r} fill={C.moon} mask={`url(#${id})`} />
    </g>
  );
};

/** Darkens the frame edges a little, so the eye rests in the middle. Static. */
export const Vignette: React.FC<{strength?: number}> = ({strength = 0.55}) => {
  const id = useUid('vig');
  return (
    <g pointerEvents="none">
      <radialGradient id={id} cx="0.5" cy="0.48" r="0.75">
        <stop offset="0.55" stopColor="#000" stopOpacity={0} />
        <stop offset="1" stopColor="#000" stopOpacity={strength} />
      </radialGradient>
      <rect x={0} y={0} width={1920} height={1080} fill={`url(#${id})`} />
    </g>
  );
};

/** A cloud: soft filled body with a hand-drawn rim. `dark` = storm. Centred at (x, y), width ≈ 260 × scale. */
export const Cloud: React.FC<{x: number; y: number; scale?: number; opacity?: number; dark?: boolean; seed?: number}> = ({x, y, scale = 1, opacity = 1, dark = false, seed = 1}) => {
  if (opacity <= 0.001) return null;
  const pts = [
    {x: -130, y: 30},
    {x: -138, y: -4},
    {x: -100, y: -36},
    {x: -52, y: -40},
    {x: -20, y: -78},
    {x: 34, y: -76},
    {x: 66, y: -40},
    {x: 112, y: -38},
    {x: 136, y: 0},
    {x: 126, y: 30},
  ];
  const d = handPath(pts, 3, seed, 22, true);
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <path d={d} fill={dark ? '#1A2333' : '#22314A'} fillOpacity={0.92} />
      <path d={d} fill="none" stroke={dark ? '#7D8DA6' : '#8EA3BF'} strokeWidth={2.5} strokeLinejoin="round" opacity={0.8} />
    </g>
  );
};
