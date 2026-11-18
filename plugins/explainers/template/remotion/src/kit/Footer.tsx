import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {C, FOOTER, SANS, STROKE, TYPE} from './theme';
import {measureText} from './font';
import {play} from './anim';
import {useGlow} from './Stage';
import type {Timing} from './timing';

export type LegendChip = {
  /** Absolute second at which the chip appears; it stays for the rest of the video. */
  from: number;
  kind: 'thread' | 'pin' | 'agent' | 'swatch';
  text: string;
  /** colour of a 'swatch' chip (a small disc in a meaning colour of the paper) */
  color?: string;
};

const Glyph: React.FC<{kind: LegendChip['kind']; x: number; y: number; color?: string}> = ({kind, x, y, color}) => {
  const glow = useGlow();
  if (kind === 'swatch') return <circle cx={x + 14} cy={y} r={10} fill={color ?? C.ink2} fillOpacity={0.35} stroke={color ?? C.ink2} strokeWidth={3} />;
  if (kind === 'thread')
    return (
      <g>
        <path d={`M ${x} ${y + 4} Q ${x + 22} ${y + 14} ${x + 44} ${y + 2}`} fill="none" stroke={C.thread} strokeWidth={9} strokeLinecap="round" opacity={0.3} filter={glow.s} />
        <path d={`M ${x} ${y + 4} Q ${x + 22} ${y + 14} ${x + 44} ${y + 2}`} fill="none" stroke={C.thread} strokeWidth={4} strokeLinecap="round" />
      </g>
    );
  if (kind === 'pin')
    return (
      <g>
        <line x1={x + 14} y1={y + 12} x2={x + 14} y2={y - 2} stroke={C.ink2} strokeWidth={2.5} />
        <circle cx={x + 14} cy={y - 8} r={8} fill={C.thread} />
      </g>
    );
  return <circle cx={x + 14} cy={y} r={11} fill={C.agent} fillOpacity={0.3} stroke={C.agent} strokeWidth={3} />;
};

/**
 * Quiet footer: current chapter title (small sans, muted) and a hairline progress line split by
 * chapter, plus legend chips (serif) that stay once introduced. `offset` = first frame of what is
 * being rendered on the video timeline (0 for the full video, the scene's start for a single scene).
 */
export const Footer: React.FC<{timing: Timing; offset?: number; legends?: LegendChip[]}> = ({timing, offset = 0, legends = []}) => {
  const frame = useCurrentFrame() + offset;
  const {fps} = useVideoConfig();
  const sec = frame / fps;
  const total = timing.seconds;
  const span = FOOTER.right - FOOTER.left;
  const gap = 10;
  const chapters = timing.chapters;
  const idx = Math.max(0, chapters.findIndex((c, i) => sec < (chapters[i + 1]?.start ?? Infinity) - 0.7));
  const current = chapters[idx];
  const changeAt = idx > 0 ? (chapters[idx].start - 0.7) * fps : -1000;
  const titleIn = idx > 0 ? play(frame, changeAt, 18) : 1;

  let lx = FOOTER.right;
  const chips = legends
    .filter((l) => sec >= l.from)
    .map((l) => {
      const t = play(frame, l.from * fps, fps);
      const w = measureText(l.text, TYPE.small, {italic: true}) + 44 + 16;
      lx -= w;
      const x = lx;
      lx -= 28;
      return (
        <g key={l.text} opacity={t} transform={`translate(0 ${(1 - t) * 10})`}>
          <Glyph kind={l.kind} x={x} y={FOOTER.textY - 10} color={l.color} />
          <text x={x + 58} y={FOOTER.textY} fontSize={TYPE.small} fontStyle="italic" fill={C.ink3}>
            {l.text}
          </text>
        </g>
      );
    });

  return (
    <g>
      <text x={FOOTER.left} y={FOOTER.textY} fontSize={TYPE.chapter} fontWeight={600} fill={C.mute} opacity={titleIn} style={{fontFamily: SANS, letterSpacing: 0.5}}>
        {current.title}
      </text>
      {chips}
      {chapters.map((c, i) => {
        const x0 = FOOTER.left + (c.start / total) * span + (i ? gap / 2 : 0);
        const x1 = FOOTER.left + ((chapters[i + 1]?.start ?? total) / total) * span - (i < chapters.length - 1 ? gap / 2 : 0);
        const filled = Math.max(x0, Math.min(x1, FOOTER.left + (sec / total) * span));
        return (
          <g key={c.id}>
            <line x1={x0} y1={FOOTER.lineY} x2={x1} y2={FOOTER.lineY} stroke={C.ink} strokeOpacity={0.12} strokeWidth={STROKE.hair} strokeLinecap="round" />
            {filled > x0 ? <line x1={x0} y1={FOOTER.lineY} x2={filled} y2={FOOTER.lineY} stroke={C.ink} strokeOpacity={i === idx ? 0.55 : 0.32} strokeWidth={STROKE.hair} strokeLinecap="round" /> : null}
          </g>
        );
      })}
    </g>
  );
};
