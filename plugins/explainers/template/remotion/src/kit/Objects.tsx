import React from 'react';
import {C, FILL, M, STROKE, TYPE} from './theme';
import {useGlow, useUid} from './Stage';
import {DrawPath, polygonPath, roundRectPath} from './Draw';
import {borderFill} from './Creation';
import {Write} from './Text';
import {measureText} from './font';
import {clamp01, mix, type Pt} from './anim';

// Recurring objects, drawn manim-style: translucent body, bright outline in the meaning colour.
// Every object takes `draw` (0 → 1) for DrawBorderThenFill; use `play(..., doubleSmooth)` for it.

const Outline: React.FC<{d: string; draw: number; stroke: string; width?: number; fill?: string; fillOpacity?: number; dash?: string}> = ({
  d,
  draw,
  stroke,
  width = STROKE.regular,
  fill,
  fillOpacity = FILL.body,
}) => {
  const {draw: l, fill: f} = borderFill(draw);
  if (l <= 0.001) return null;
  return (
    <>
      {f > 0 ? <path d={d} fill={fill ?? stroke} fillOpacity={fillOpacity * f} /> : null}
      <DrawPath d={d} progress={l} stroke={stroke} width={mix(STROKE.border, width, f)} />
    </>
  );
};

/** Path of the agent's hexagon (exported so other shapes can morph into or out of it). */
export const hexPath = (cx: number, cy: number, r: number) => polygonPath(cx, cy, r, 6);

/** The agent: a teal hexagon with an inner hexagon (never a person). */
export const AgentHex: React.FC<{x: number; y: number; r?: number; opacity?: number; scale?: number; glow?: number; draw?: number}> = ({x, y, r = 56, opacity = 1, scale = 1, glow = 0, draw = 1}) => {
  const glow_ = useGlow();
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const f = borderFill(draw).fill;
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <path d={hexPath(0, 0, r * 1.25)} fill={C.agent} opacity={0.18 * f + 0.25 * glow} filter={glow_.m} />
      <Outline d={hexPath(0, 0, r)} draw={draw} stroke={C.agent} width={STROKE.bold} fillOpacity={0.24} />
      <Outline d={hexPath(0, 0, r * 0.42)} draw={clamp01(draw * 1.2 - 0.2)} stroke={C.agent} width={STROKE.regular} fillOpacity={0.5} />
    </g>
  );
};

/** Magnifier (search / Ctrl-F), in the agent's colour. (x, y) = lens centre. */
export const Magnifier: React.FC<{x: number; y: number; r?: number; opacity?: number; scale?: number; color?: string; draw?: number}> = ({x, y, r = 40, opacity = 1, scale = 1, color = C.agent, draw = 1}) =>
  opacity <= 0.001 || draw <= 0.001 ? null : (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <Outline d={`M ${-r} 0 A ${r} ${r} 0 1 1 ${r} 0 A ${r} ${r} 0 1 1 ${-r} 0 Z`} draw={draw} stroke={color} width={STROKE.bold} fillOpacity={0.1} />
      <DrawPath d={`M ${r * 0.72} ${r * 0.72} L ${r * 1.6} ${r * 1.6}`} progress={clamp01(draw * 2 - 0.6)} stroke={color} width={STROKE.bold * 2} />
    </g>
  );

/** Breadcrumb pin in the thread colour (coordination). (x, y) = needle tip. */
export const Pin: React.FC<{x: number; y: number; scale?: number; opacity?: number; color?: string; glow?: number}> = ({x, y, scale = 1, opacity = 1, color = C.thread, glow = 0}) => {
  const glow_ = useGlow();
  if (opacity <= 0.001) return null;
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <circle cx={0} cy={-34} r={20 + 10 * glow} fill={color} opacity={0.25 + 0.4 * glow} filter={glow_.m} />
      <line x1={0} y1={0} x2={0} y2={-24} stroke={C.ink2} strokeWidth={STROKE.thin} strokeLinecap="round" />
      <circle cx={0} cy={-34} r={11} fill={color} />
      <circle cx={-3.5} cy={-37.5} r={3} fill={M.WHITE} opacity={0.75} />
    </g>
  );
};

/**
 * Speech bubble with one or more tails (two tails = the split tail: talk aimed at a person and at
 * the record at once). Box centred at (x, y). Content: a short `text` (written in, italic serif) or
 * children in box coordinates (0, 0 = centre). Never grey placeholder lines.
 */
export const SpeechBubble: React.FC<{
  x: number;
  y: number;
  w?: number;
  h?: number;
  tails?: Array<{tip: Pt; base?: number; color?: string; progress?: number}>;
  text?: string;
  /** bubble text is italic by default (spoken words); `textItalic={false}` sets it upright */
  textItalic?: boolean;
  textT?: number;
  textSize?: number;
  textColor?: string;
  stroke?: string;
  draw?: number;
  opacity?: number;
  scale?: number;
  children?: React.ReactNode;
}> = ({x, y, w = 300, h = 96, tails = [], text, textT = 1, textSize = TYPE.label, textColor = C.ink, textItalic = true, stroke = C.ink2, draw = 1, opacity = 1, scale = 1, children}) => {
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const box = roundRectPath(0, 0, w, h, h / 2.2);
  return (
    <g opacity={opacity} transform={`translate(${x} ${y}) scale(${scale})`}>
      {tails.map((t, i) => {
        const tip = {x: t.tip.x - x, y: t.tip.y - y};
        const bx = Math.max(-w / 2 + 34, Math.min(w / 2 - 34, t.base ?? tip.x / 2));
        const by = tip.y > 0 ? h / 2 - 3 : -h / 2 + 3;
        const p = t.progress ?? 1;
        const tp = {x: bx + (tip.x - bx) * p, y: by + (tip.y - by) * p};
        return (
          <g key={i}>
            <path d={`M ${bx - 13} ${by} L ${tp.x} ${tp.y} L ${bx + 13} ${by}`} fill={C.bg} stroke={t.color ?? stroke} strokeWidth={STROKE.thin} strokeLinejoin="round" />
          </g>
        );
      })}
      <path d={box} fill={C.bg} fillOpacity={0.9 * borderFill(draw).fill} />
      <Outline d={box} draw={draw} stroke={stroke} width={STROKE.thin} fillOpacity={0.08} />
      {text ? <Write x={0} y={textSize * 0.33} text={text} t={textT} size={textSize} color={textColor} italic={textItalic} /> : null}
      {children}
    </g>
  );
};

/** A sheet of paper (note, list, page) with a few short ruled strokes; paper colour. Centred at (x, y). */
export const NoteCard: React.FC<{x: number; y: number; w?: number; h?: number; lines?: number; opacity?: number; scale?: number; rotate?: number; draw?: number; marks?: string}> = ({
  x,
  y,
  w = 70,
  h = 90,
  lines = 3,
  opacity = 1,
  scale = 1,
  rotate = 0,
  draw = 1,
  marks,
}) =>
  opacity <= 0.001 || draw <= 0.001 ? null : (
    <g transform={`translate(${x} ${y}) rotate(${rotate}) scale(${scale})`} opacity={opacity}>
      <Outline d={roundRectPath(0, 0, w, h, 6)} draw={draw} stroke={C.paper} width={STROKE.thin} fillOpacity={0.14} />
      {Array.from({length: lines}, (_, i) => {
        const ly = -h / 2 + 22 + i * ((h - 38) / Math.max(1, lines - 1));
        const t = clamp01(draw * 2 - 1 - i * 0.12);
        const x0 = -w / 2 + 14;
        const x1 = w / 2 - 14 - (i === lines - 1 ? w * 0.18 : 0);
        return (
          <g key={i} opacity={t}>
            {marks ? <circle cx={x0 + 2} cy={ly} r={3.5} fill={marks} /> : null}
            <line x1={x0 + (marks ? 12 : 0)} y1={ly} x2={mix(x0 + (marks ? 12 : 0), x1, t)} y2={ly} stroke={C.paper} strokeWidth={2.5} strokeLinecap="round" opacity={0.75} />
          </g>
        );
      })}
    </g>
  );

/**
 * Open book seen slightly from above (a logbook). Centred at (x, y), page block w × h. Children draw
 * in book coordinates: (0, 0) = middle of the spine, pages span ±w/2.
 */
export const OpenBook: React.FC<{x: number; y: number; w?: number; h?: number; opacity?: number; scale?: number; draw?: number; glow?: number; children?: React.ReactNode}> = ({
  x,
  y,
  w = 220,
  h = 70,
  opacity = 1,
  scale = 1,
  draw = 1,
  glow = 0,
  children,
}) => {
  const glow_ = useGlow();
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const hw = w / 2;
  const hh = h / 2;
  const left = `M 0 ${-hh + 6} Q ${-hw * 0.5} ${-hh - 8} ${-hw} ${-hh} L ${-hw} ${hh} Q ${-hw * 0.5} ${hh - 8} 0 ${hh + 6} Z`;
  const right = `M 0 ${-hh + 6} Q ${hw * 0.5} ${-hh - 8} ${hw} ${-hh} L ${hw} ${hh} Q ${hw * 0.5} ${hh - 8} 0 ${hh + 6} Z`;
  const cover = `M ${-hw - 9} ${-hh + 6} L ${-hw - 9} ${hh + 10} Q 0 ${hh + 2} ${hw + 9} ${hh + 10} L ${hw + 9} ${-hh + 6}`;
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      {glow > 0 ? <ellipse cx={0} cy={0} rx={hw * 1.1} ry={hh * 1.4} fill={C.paper} opacity={0.22 * glow} filter={glow_.l} /> : null}
      <DrawPath d={cover} progress={borderFill(draw).draw} stroke={C.paperDim} width={STROKE.thin} />
      <Outline d={left} draw={draw} stroke={C.paper} width={STROKE.thin} fillOpacity={0.12} />
      <Outline d={right} draw={draw} stroke={C.paper} width={STROKE.thin} fillOpacity={0.12} />
      {borderFill(draw).fill > 0 ? <g opacity={borderFill(draw).fill}>{children}</g> : null}
    </g>
  );
};

/** Closed book (the logbook as an object). Centred at (x, y). */
export const ClosedBook: React.FC<{x: number; y: number; w?: number; h?: number; opacity?: number; scale?: number; draw?: number}> = ({x, y, w = 56, h = 72, opacity = 1, scale = 1, draw = 1}) =>
  opacity <= 0.001 ? null : (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <Outline d={roundRectPath(0, 0, w, h, 5)} draw={draw} stroke={C.paper} width={STROKE.thin} fillOpacity={0.16} />
      <line x1={-w / 2 + 10} y1={-h / 2 + 2} x2={-w / 2 + 10} y2={h / 2 - 2} stroke={C.paper} strokeWidth={STROKE.hair} opacity={borderFill(draw).fill} />
    </g>
  );

/** Transcript strip (a recorded meeting as text): paper outline with short text strokes. Top-left at (x, y). */
export const TranscriptStrip: React.FC<{x: number; y: number; w?: number; h?: number; rows?: number; opacity?: number; reveal?: number}> = ({x, y, w = 520, h = 80, rows = 2, opacity = 1, reveal = 1}) => {
  const id = useUid('tr');
  if (opacity <= 0.001 || reveal <= 0.001) return null;
  const segs = [0.22, 0.14, 0.3, 0.18, 0.26, 0.12, 0.2, 0.16];
  return (
    <g opacity={opacity}>
      <clipPath id={id}>
        <rect x={x - 6} y={y - 6} width={(w + 12) * reveal} height={h + 12} />
      </clipPath>
      <g clipPath={`url(#${id})`}>
        <rect x={x} y={y} width={w} height={h} rx={8} fill={C.paper} fillOpacity={0.1} stroke={C.paper} strokeWidth={STROKE.thin} />
        {Array.from({length: rows}, (_, r) => {
          const ly = y + ((r + 1) * h) / (rows + 1);
          let cx = x + 20;
          return segs.map((s, i) => {
            const sw = s * (w - 40) * 0.62;
            const seg = <line key={`${r}-${i}`} x1={cx} y1={ly} x2={Math.min(cx + sw, x + w - 20)} y2={ly} stroke={C.paper} strokeWidth={2.5} strokeLinecap="round" opacity={0.6} />;
            cx += sw + 14;
            return cx < x + w - 20 ? seg : null;
          });
        })}
      </g>
    </g>
  );
};

/** Summary card with fixed section bars (the agent's template): paper card, teal header. `lit` = per-bar highlight 0..1. */
export const SummaryCard: React.FC<{x: number; y: number; w?: number; h?: number; bars?: number; lit?: number[]; opacity?: number; scale?: number; draw?: number}> = ({
  x,
  y,
  w = 180,
  h = 220,
  bars = 5,
  lit = [],
  opacity = 1,
  scale = 1,
  draw = 1,
}) =>
  opacity <= 0.001 || draw <= 0.001 ? null : (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      <Outline d={roundRectPath(0, 0, w, h, 12)} draw={draw} stroke={C.paper} width={STROKE.thin} fillOpacity={0.1} />
      <g opacity={borderFill(draw).fill}>
        <line x1={-w / 2 + 16} y1={-h / 2 + 18} x2={w / 2 - 16} y2={-h / 2 + 18} stroke={C.agent} strokeWidth={STROKE.bold} strokeLinecap="round" />
        {Array.from({length: bars}, (_, i) => {
          const by = -h / 2 + 42 + i * ((h - 56) / bars);
          const bh = (h - 56) / bars - 10;
          const l = lit[i] ?? 0;
          return (
            <g key={i}>
              <rect x={-w / 2 + 16} y={by} width={w - 32} height={bh} rx={4} fill={C.agent} fillOpacity={0.06 + 0.3 * l} stroke={C.paper} strokeOpacity={0.5} strokeWidth={STROKE.hair} />
              <rect x={-w / 2 + 16} y={by} width={6} height={bh} rx={3} fill={C.agent} opacity={0.35 + 0.65 * l} />
            </g>
          );
        })}
      </g>
    </g>
  );

/**
 * Round inset: a close-up of part of the picture, centred at (x, y), radius r. A thin callout line
 * runs from the rim to `pointer`. Children draw in inset coordinates ((0, 0) = centre), clipped.
 */
export const Inset: React.FC<{x: number; y: number; r: number; open?: number; pointer?: Pt; fill?: string; children?: React.ReactNode}> = ({x, y, r, open = 1, pointer, fill = C.bg, children}) => {
  const id = useUid('inset');
  if (open <= 0.001) return null;
  const rr = r * open;
  let line = null;
  if (pointer) {
    const ang = Math.atan2(pointer.y - y, pointer.x - x);
    line = <line x1={x + Math.cos(ang) * rr} y1={y + Math.sin(ang) * rr} x2={pointer.x} y2={pointer.y} stroke={C.mute} strokeWidth={STROKE.hair} strokeDasharray="6 8" opacity={open} />;
  }
  return (
    <g>
      {line}
      <clipPath id={id}>
        <circle cx={x} cy={y} r={rr} />
      </clipPath>
      <circle cx={x} cy={y} r={rr} fill={fill} />
      <g clipPath={`url(#${id})`}>
        <g transform={`translate(${x} ${y}) scale(${open})`}>{children}</g>
      </g>
      <circle cx={x} cy={y} r={rr} fill="none" stroke={C.ink2} strokeWidth={STROKE.thin} />
    </g>
  );
};

/**
 * Width of the channel column of a ChatWindow of width `w`: 30 % of a large window (at most 220 px),
 * a larger share of a small one (so the column still reads as a column), and always wide enough for
 * the longest "# channel" label (but never more than half the window).
 */
export function chatColumnWidth(w: number, channels: string[] = []): number {
  const base = Math.min(220, Math.max(w * 0.3, Math.min(w * 0.42, 150)));
  const need = channels.length ? Math.max(...channels.map((c) => measureText(`# ${c}`, TYPE.small))) + 40 : 0;
  return Math.min(w * 0.5, Math.max(base, need));
}

/** Generic chat window (no brand): title bar, channel column, message area. Centred at (x, y). Children in window coordinates. */
export const ChatWindow: React.FC<{x: number; y: number; w?: number; h?: number; channels?: string[]; active?: number; draw?: number; opacity?: number; children?: React.ReactNode}> = ({
  x,
  y,
  w = 760,
  h = 480,
  channels = [],
  active = -1,
  draw = 1,
  opacity = 1,
  children,
}) => {
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const f = borderFill(draw).fill;
  const colW = chatColumnWidth(w, channels);
  return (
    <g transform={`translate(${x} ${y})`} opacity={opacity}>
      <Outline d={roundRectPath(0, 0, w, h, 16)} draw={draw} stroke={C.ink3} width={STROKE.thin} fill={C.bgRaised} fillOpacity={0.9} />
      <g opacity={f}>
        <line x1={-w / 2} y1={-h / 2 + 40} x2={w / 2} y2={-h / 2 + 40} stroke={C.faint} strokeWidth={STROKE.hair} />
        {[0, 1, 2].map((i) => (
          <circle key={i} cx={-w / 2 + 24 + i * 20} cy={-h / 2 + 20} r={5} fill={C.faint} />
        ))}
        <line x1={-w / 2 + colW} y1={-h / 2 + 40} x2={-w / 2 + colW} y2={h / 2} stroke={C.faint} strokeWidth={STROKE.hair} />
        {channels.map((c, i) => (
          <g key={c} opacity={active < 0 || active === i ? 1 : 0.55}>
            <text x={-w / 2 + 22} y={-h / 2 + 84 + i * 44} fontSize={TYPE.small} fill={active === i ? C.ink : C.ink3}>
              # {c}
            </text>
          </g>
        ))}
      </g>
      {f > 0 ? <g opacity={f}>{children}</g> : null}
    </g>
  );
};
