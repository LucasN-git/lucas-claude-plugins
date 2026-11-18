import React, {createContext, useContext, useId} from 'react';
import {AbsoluteFill} from 'remotion';
import {C, FONT, VIDEO} from './theme';
import {loadFonts} from './font';

loadFonts();

/** SVG-safe unique id for masks, gradients and clip paths. */
export function useUid(prefix: string): string {
  return `${prefix}-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`;
}

/**
 * Glow filters (soft halo for lights, threads, highlights). Every Stage defines its own set under a
 * unique prefix, because two scenes are on screen during a transition and an id that resolves into
 * the other scene's SVG makes Chrome paint faint rectangles. Components read them with useGlow().
 */
type Glow = {s: string; m: string; l: string};
const GlowCtx = createContext<Glow>({s: 'none', m: 'none', l: 'none'});
export const useGlow = () => useContext(GlowCtx);

/** Defines the glow filters for one <svg> and provides them to everything inside. */
export const GlowDefs: React.FC<{children: React.ReactNode}> = ({children}) => {
  const p = useUid('glow');
  const sizes = [
    ['s', 4],
    ['m', 10],
    ['l', 26],
  ] as const;
  const value: Glow = {s: `url(#${p}-s)`, m: `url(#${p}-m)`, l: `url(#${p}-l)`};
  return (
    <GlowCtx.Provider value={value}>
      <defs>
        {sizes.map(([k, sd]) => (
          <filter key={k} id={`${p}-${k}`} x="-50%" y="-50%" width="200%" height="200%" colorInterpolationFilters="sRGB">
            <feGaussianBlur stdDeviation={sd} />
          </filter>
        ))}
      </defs>
      {children}
    </GlowCtx.Provider>
  );
};

/** Full-frame 1920×1080 SVG canvas on the dark ground. All kit parts draw in these coordinates. */
export const Stage: React.FC<{bg?: string; children: React.ReactNode}> = ({bg = C.bg, children}) => (
  <AbsoluteFill style={{backgroundColor: bg}}>
    <svg viewBox={`0 0 ${VIDEO.width} ${VIDEO.height}`} width="100%" height="100%" style={{fontFamily: FONT, display: 'block'}} textRendering="geometricPrecision">
      <GlowDefs>{children}</GlowDefs>
    </svg>
  </AbsoluteFill>
);

/** A group placed at (x, y) with optional scale, rotation (deg) and opacity. */
export const Place: React.FC<{
  x?: number;
  y?: number;
  scale?: number;
  rotate?: number;
  opacity?: number;
  children: React.ReactNode;
}> = ({x = 0, y = 0, scale = 1, rotate = 0, opacity = 1, children}) =>
  opacity <= 0.001 ? null : (
    <g transform={`translate(${x} ${y}) rotate(${rotate}) scale(${scale})`} opacity={opacity}>
      {children}
    </g>
  );
