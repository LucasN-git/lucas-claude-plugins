import React from 'react';
import {C, STROKE} from './theme';
import {useUid} from './Stage';

/**
 * Side-by-side mapping of the two worlds: metaphor on the left, real world on the right, divided at
 * `seam` (px). Animate `seam` to open the split (1920 → 960) or let one side take over (960 → 0).
 * Each side is clipped to its half and keeps its own ground (`leftBg` / `rightBg` are nodes, so the
 * metaphor side can carry its night sky); connectors and anything that crosses go in `over`.
 * Prefer a camera move or a TransformFromCopy across the seam to a hard split where the scene allows.
 */
export const SplitLayout: React.FC<{
  seam: number;
  leftBg?: React.ReactNode;
  rightBg?: React.ReactNode;
  left?: React.ReactNode;
  right?: React.ReactNode;
  over?: React.ReactNode;
  seamOpacity?: number;
}> = ({seam, leftBg, rightBg, left, right, over, seamOpacity = 1}) => {
  const l = useUid('left');
  const r = useUid('right');
  return (
    <g>
      <clipPath id={l}>
        <rect x={-2000} y={-2000} width={Math.max(0, seam + 2000)} height={6000} />
      </clipPath>
      <clipPath id={r}>
        <rect x={seam} y={-2000} width={Math.max(0, 4000 - seam)} height={6000} />
      </clipPath>
      <g clipPath={`url(#${l})`}>
        {leftBg ?? <rect x={-2000} y={-2000} width={6000} height={6000} fill={C.night} />}
        {left}
      </g>
      <g clipPath={`url(#${r})`}>
        {rightBg ?? <rect x={-2000} y={-2000} width={6000} height={6000} fill={C.bg} />}
        {right}
      </g>
      {seam > 1 && seam < 1919 ? <line x1={seam} y1={-200} x2={seam} y2={1280} stroke={C.faint} strokeWidth={STROKE.hair} opacity={seamOpacity} /> : null}
      {over}
    </g>
  );
};
