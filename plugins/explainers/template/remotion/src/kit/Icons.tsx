import React from 'react';
import {C, STROKE} from './theme';
import {borderFill} from './Creation';

// Small line icons on a 64 px grid centred at (x, y): light outline, translucent body. Used
// sparingly as labels for things, never as a decorative grid. `draw` = DrawBorderThenFill.

type IconProps = {x: number; y: number; scale?: number; opacity?: number; color?: string; draw?: number};

const Wrap: React.FC<IconProps & {children: React.ReactNode}> = ({x, y, scale = 1, opacity = 1, color = C.ink2, draw = 1, children}) => {
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const {fill} = borderFill(draw);
  return (
    <g transform={`translate(${x} ${y}) scale(${scale * (0.7 + 0.3 * Math.min(1, draw * 2))})`} opacity={opacity * Math.min(1, draw * 2)} fill={color} fillOpacity={0.18 * fill} stroke={color} strokeWidth={STROKE.thin} strokeLinejoin="round" strokeLinecap="round">
      {children}
    </g>
  );
};

export const PersonIcon: React.FC<IconProps> = (p) => (
  <Wrap {...p}>
    <circle cx={0} cy={-12} r={11} />
    <path d="M -20 22 Q -20 2 0 2 Q 20 2 20 22 Z" />
  </Wrap>
);

export const DatabaseIcon: React.FC<IconProps> = (p) => (
  <Wrap {...p}>
    <path d="M -20 -16 L -20 18 A 20 7 0 0 0 20 18 L 20 -16" />
    <ellipse cx={0} cy={-16} rx={20} ry={7} />
    <path d="M -20 1 A 20 7 0 0 0 20 1" fill="none" />
  </Wrap>
);

export const ChecklistIcon: React.FC<IconProps> = (p) => (
  <Wrap {...p}>
    <rect x={-20} y={-24} width={40} height={48} rx={5} />
    <path d="M -12 -10 l 4 4 l 7 -8" fill="none" />
    <path d="M -12 8 l 4 4 l 7 -8" fill="none" />
    <line x1={5} y1={-8} x2={12} y2={-8} />
    <line x1={5} y1={10} x2={12} y2={10} />
  </Wrap>
);

/** Path of the project folder outline (60 × 44, centred), exported so a ship can morph into it. */
export const FOLDER_PATH = 'M -30 -20 L -10 -20 L -4 -13 L 30 -13 L 30 22 L -30 22 Z';

/** Project folder with a client tag (purple, the one place that colour appears). */
export const FolderIcon: React.FC<IconProps & {tag?: string}> = ({tag = C.client, ...p}) => (
  <Wrap {...p}>
    <path d={FOLDER_PATH} />
    <path d="M -30 -6 L 30 -6" fill="none" />
    <rect x={8} y={2} width={16} height={12} rx={3} fill={tag} fillOpacity={1} stroke="none" />
  </Wrap>
);

export const ClockIcon: React.FC<IconProps & {hours?: number}> = ({hours = 0, ...p}) => (
  <Wrap {...p}>
    <circle r={22} />
    <line x1={0} y1={0} x2={0} y2={-14} transform={`rotate(${hours * 30})`} />
    <line x1={0} y1={0} x2={10} y2={0} transform={`rotate(${hours * 360})`} />
  </Wrap>
);

export const DocIcon: React.FC<IconProps> = (p) => (
  <Wrap {...p} color={p.color ?? C.paper}>
    <path d="M -18 -24 L 8 -24 L 18 -14 L 18 24 L -18 24 Z" />
    <line x1={-10} y1={-6} x2={10} y2={-6} />
    <line x1={-10} y1={4} x2={10} y2={4} />
    <line x1={-10} y1={14} x2={4} y2={14} />
  </Wrap>
);
