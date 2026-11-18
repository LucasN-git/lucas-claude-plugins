import React, {createContext, useContext} from 'react';
import {drift, keys, type Pt} from './anim';
import {smooth, type Rate} from './rate';

// The moving camera (manim's `self.frame.animate.move_to(...).set_height(...)`): the whole picture
// pans and zooms instead of cutting. A scene draws in world coordinates (1920×1080 at zoom 1, the
// camera's home is the centre 960/540); the camera says which world point sits in the middle of
// the screen and how far it is zoomed. Layers can sit at a parallax depth so a sea in front moves
// more than a sky behind.

export type Cam = {x: number; y: number; zoom: number; rot: number};
export type CamKey = {at: number; x?: number; y?: number; zoom?: number; rot?: number};

export const HOME: Cam = {x: 960, y: 540, zoom: 1, rot: 0};

/**
 * Camera position at `frame` from keyframes. Each key may set any of x, y, zoom, rot; a missing
 * value repeats the previous key's. Legs between keys are eased with `rate` (default smooth), so a
 * camera move is a manim `frame.animate` with run time = the gap between keys. Keys are kept in order
 * (each at least one frame after the previous), so cue-based keys survive a faster voice-over.
 */
export function cameraAt(frame: number, keyList: CamKey[], rate: Rate = smooth): Cam {
  const k: CamKey[] = [];
  for (const key of keyList) k.push(k.length ? {...key, at: Math.max(key.at, k[k.length - 1].at + 1)} : key);
  const full: Cam[] = [];
  let last = HOME;
  for (const key of k) {
    last = {x: key.x ?? last.x, y: key.y ?? last.y, zoom: key.zoom ?? last.zoom, rot: key.rot ?? last.rot};
    full.push(last);
  }
  const ch = (f: (c: Cam) => number) => keys(frame, k.map((key, i) => [key.at, f(full[i])] as [number, number]), rate);
  return {x: ch((c) => c.x), y: ch((c) => c.y), zoom: ch((c) => c.zoom), rot: ch((c) => c.rot)};
}

/** Adds a slow breathing drift (a few px, a fraction of a percent zoom) so a held picture never freezes. */
export function withDrift(cam: Cam, frame: number, amount = 1): Cam {
  return {
    x: cam.x + drift(frame, 30 * 23, 7 * amount),
    y: cam.y + drift(frame, 30 * 31, 4 * amount, 1.3),
    zoom: cam.zoom * (1 + drift(frame, 30 * 37, 0.006 * amount, 0.4)),
    rot: cam.rot,
  };
}

/** Screen position of a world point under a camera (to place overlays that must not zoom). */
export function toScreen(cam: Cam, p: Pt, depth = 1): Pt {
  const c = atDepth(cam, depth);
  const a = (c.rot * Math.PI) / 180;
  const dx = (p.x - c.x) * c.zoom;
  const dy = (p.y - c.y) * c.zoom;
  return {x: 960 + dx * Math.cos(a) - dy * Math.sin(a), y: 540 + dx * Math.sin(a) + dy * Math.cos(a)};
}

function atDepth(cam: Cam, depth: number): Cam {
  if (depth === 1) return cam;
  return {x: 960 + (cam.x - 960) * depth, y: 540 + (cam.y - 540) * depth, zoom: 1 + (cam.zoom - 1) * depth, rot: cam.rot * depth};
}

const transformOf = (c: Cam) => `translate(960 540) scale(${c.zoom}) rotate(${c.rot}) translate(${-c.x} ${-c.y})`;

const CamCtx = createContext<Cam>(HOME);

/** Everything inside is seen through `cam`. Nest `Parallax` layers inside for depth. */
export const CameraView: React.FC<{cam: Cam; children: React.ReactNode}> = ({cam, children}) => (
  <CamCtx.Provider value={cam}>
    <g transform={transformOf(cam)}>{children}</g>
  </CamCtx.Provider>
);

/**
 * A layer at parallax `depth` inside a CameraView: 1 = moves with the world (default), 0 = fixed to
 * the screen, 0.3 = far background, 1.3 = foreground that slides past faster.
 */
export const Parallax: React.FC<{depth: number; children: React.ReactNode}> = ({depth, children}) => {
  const cam = useContext(CamCtx);
  if (depth === 1) return <>{children}</>;
  // undo the world transform, then apply the depth-scaled one
  const inv = `translate(${cam.x} ${cam.y}) rotate(${-cam.rot}) scale(${1 / cam.zoom}) translate(-960 -540)`;
  return (
    <g transform={inv}>
      <g transform={transformOf(atDepth(cam, depth))}>{children}</g>
    </g>
  );
};

export const useCamera = () => useContext(CamCtx);

/** Old API: zoom so that world point (cx, cy) lands on screen point (sx, sy). */
export const Camera: React.FC<{scale?: number; cx?: number; cy?: number; sx?: number; sy?: number; children: React.ReactNode}> = ({
  scale = 1,
  cx = 960,
  cy = 540,
  sx = cx,
  sy = cy,
  children,
}) => <g transform={`translate(${sx} ${sy}) scale(${scale}) translate(${-cx} ${-cy})`}>{children}</g>;
