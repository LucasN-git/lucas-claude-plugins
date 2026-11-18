import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, SAFE, STROKE, TYPE, VIDEO} from './theme';
import {measureText, wrapText} from './font';
import {Write, writeTime} from './Text';
import {clamp01, mix, play} from './anim';
import {linear} from './rate';

// Running summary of a real-world turn (STYLE.md, section on bullets and information density): short written
// key points beside the graphic, each appearing on its cue. Three forms:
//   <Bullets>     a left-aligned list; every item writes itself in at its own frame `at`, optionally
//                 led by a term in its meaning colour and followed by a small source ("p. 24").
//                 Items wrap to `width`; a wrapped item pushes the following ones down.
//   <Definition>  one line: a term in its meaning colour, a dash, a short definition.
//   <Facts>       numbers and facts in one line: "14 interviews · 9 follow-ups".
// All take frames of the scene (from T.cue / T.cueEnd), never fixed frames, and draw nothing before
// their first `at`. Text stays at or above 30 px (TYPE.small).
//
// Every scene puts its running summary in the same place, the summary column COLUMN: text starts at
// x = COLUMN.x (the marker dash sits left of it), the first item's baseline at COLUMN.y, a heading for
// the column (if any) at COLUMN.headY, written at COLUMN.x - COLUMN.indent. The graphic keeps to the
// left of COLUMN.left. The column never moves with a camera (draw it outside CameraView).

/** The summary column (screen px at 1080p): same place, same size in every scene. */
export const COLUMN = {
  /** left edge of the item text */
  x: 1330,
  /** baseline of the first item */
  y: 300,
  /** baseline of a heading above the list (Write, TYPE.label, at x - indent) */
  headY: 222,
  indent: 28,
  /** items wrap to this width (right edge = SAFE.right) */
  width: SAFE.right - 1330,
  size: 34,
  lineHeight: 1.6,
  /** the graphic stays left of this x (marker dash and a little air) */
  left: 1270,
} as const;

const SEP = '  ';
/** Line spacing inside one wrapped item, as a multiple of the size (items themselves use lineHeight). */
const WRAP_LH = 1.22;

export type BulletItem = {
  /** frame (of the scene) at which the item starts writing; use the cue of its words */
  at: number;
  /** the point itself, 2 to 6 words, taken from the narration */
  text?: string;
  /** optional leading term, written in `color` (its meaning colour) */
  term?: string;
  color?: string;
  /** optional small source after the text, e.g. "p. 24" */
  source?: string;
  /** frame from which the item dims to `dimTo` (keeps the list readable as it grows) */
  dimAt?: number;
  /** frame from which the item fades out completely (to keep at most 4 to 5 visible) */
  hideAt?: number;
  /** false: no marker dash for this item (e.g. a continuation or a sub-heading) */
  marker?: boolean;
};

/** Width the small source ("p. 24") takes after the last line, including its gap. */
const sourceWidth = (item: BulletItem, size: number) => (item.source ? measureText(item.source, TYPE.small, {italic: true}) + size * 0.5 : 0);

/** Lines of one item wrapped to `width` (the term, if any, starts the first line; the source fits after the last line). */
function itemLines(item: BulletItem, size: number, width: number): string[] {
  const whole = `${item.term ?? ''}${item.term && item.text ? SEP : ''}${item.text ?? ''}`;
  if (!whole) return [''];
  const src = sourceWidth(item, size);
  if (!Number.isFinite(width) || measureText(whole, size) + src <= width) return [whole];
  const wrap = (w: number) => {
    const lines = wrapText(whole, size, w);
    // never split inside the term: if the first line ends inside it, the whole term goes first
    return item.term && lines[0].length < item.term.length ? [item.term, ...wrapText(item.text ?? '', size, w)] : lines;
  };
  const lines = wrap(width);
  // the source must fit after the last line; if it does not, wrap a little tighter
  return measureText(lines[lines.length - 1], size) + src <= width ? lines : wrap(width - src);
}

/** Height a list takes (from the first baseline to the last baseline), to lay out things below it. */
export function bulletsHeight(items: BulletItem[], size: number = COLUMN.size, lineHeight: number = COLUMN.lineHeight, width: number = COLUMN.width): number {
  let y = 0;
  items.forEach((it, i) => {
    if (i > 0) y += size * lineHeight;
    y += (itemLines(it, size, width).length - 1) * size * WRAP_LH;
  });
  return y;
}

/** One item: [term] text [source], written as one continuous Write from `at`, wrapped to `width`. */
const Line: React.FC<{item: BulletItem; x: number; y: number; size: number; width: number; frame: number; textColor: string; marker: boolean; dimTo: number}> = ({
  item,
  x,
  y,
  size,
  width,
  frame,
  textColor,
  marker,
  dimTo,
}) => {
  const {at, text = '', term, color = C.ink, source, dimAt, hideAt} = item;
  if (frame < at) return null;
  const whole = `${term ?? ''}${term && text ? SEP : ''}${text}`;
  const dur = Math.round(writeTime(whole) * VIDEO.fps * (whole.length > 34 ? 1.2 : 1));
  const t = play(frame, at, dur, linear);
  const dim = dimAt !== undefined ? mix(1, dimTo, play(frame, dimAt, 18)) : 1;
  const hide = hideAt !== undefined ? 1 - play(frame, hideAt, 15) : 1;
  const op = dim * hide;
  if (op <= 0.001) return null;
  const lines = itemLines(item, size, width);
  // the write runs through the lines in order, each getting its share of the glyphs
  const glyphs = (l: string) => Math.max(1, l.replace(/\s/g, '').length);
  const total = lines.reduce((a, l) => a + glyphs(l), 0);
  let done = 0;
  const parts = lines.map((l, k) => {
    const share = glyphs(l) / total;
    const tl = clamp01((t - done) / share);
    done += share;
    const ly = y + k * size * WRAP_LH;
    if (k === 0 && term) {
      // the term in its colour, the rest of the first line in the text colour
      const rest = l.slice(term.length).replace(/^\s+/, '');
      const nTerm = term.replace(/\s/g, '').length;
      const split = nTerm / glyphs(l);
      const tTerm = clamp01(tl / Math.max(0.05, split));
      const tText = clamp01((tl - split) / Math.max(0.05, 1 - split));
      return (
        <g key={k}>
          <Write x={x} y={ly} text={term} t={tTerm} size={size} color={color} anchor="start" />
          {rest ? <Write x={x + measureText(term + SEP, size)} y={ly} text={rest} t={tText} size={size} color={textColor} anchor="start" /> : null}
        </g>
      );
    }
    return <Write key={k} x={x} y={ly} text={l} t={tl} size={size} color={textColor} anchor="start" />;
  });
  const srcT = source ? play(frame, at + dur, 15) : 0;
  const last = lines[lines.length - 1];
  const xSrc = x + measureText(last, size) + size * 0.5;
  const ySrc = y + (lines.length - 1) * size * WRAP_LH;
  const showMarker = item.marker ?? marker;
  return (
    <g opacity={op}>
      {showMarker ? <line x1={x - size * 0.78} y1={y - size * 0.3} x2={mix(x - size * 0.78, x - size * 0.38, clamp01(t * 4))} y2={y - size * 0.3} stroke={term ? color : C.ink3} strokeWidth={STROKE.thin} strokeLinecap="round" /> : null}
      {parts}
      {source && srcT > 0 ? (
        <text x={xSrc} y={ySrc} fontSize={TYPE.small} fill={C.mute} opacity={srcT} fontStyle="italic">
          {source}
        </text>
      ) : null}
    </g>
  );
};

/**
 * A left-aligned list of key points. (x, y) = baseline of the first item's text (the short marker
 * dash sits left of x); defaults are the summary column COLUMN. Items keep their slot, so the list
 * never jumps; an item without `text` and `term` leaves a gap. An item longer than `width` (default:
 * up to SAFE.right) wraps and pushes the following items down by the extra lines.
 */
export const Bullets: React.FC<{
  x?: number;
  y?: number;
  items: BulletItem[];
  size?: number;
  lineHeight?: number;
  width?: number;
  textColor?: string;
  marker?: boolean;
  dimTo?: number;
  opacity?: number;
}> = ({x = COLUMN.x, y = COLUMN.y, items, size = COLUMN.size, lineHeight = COLUMN.lineHeight, width: widthProp, textColor = C.ink2, marker = true, dimTo = 0.45, opacity = 1}) => {
  const frame = useCurrentFrame();
  // without an explicit width a list wraps at the right edge of the safe area (COLUMN.width in the column)
  const width = widthProp ?? SAFE.right - x;
  if (opacity <= 0.001) return null;
  let cy = y;
  return (
    <g opacity={opacity}>
      {items.map((it, i) => {
        if (i > 0) cy += size * lineHeight;
        const yi = cy;
        cy += (itemLines(it, size, width).length - 1) * size * WRAP_LH;
        return <Line key={i} item={it} x={x} y={yi} size={size} width={width} frame={frame} textColor={textColor} marker={marker} dimTo={dimTo} />;
      })}
    </g>
  );
};

/**
 * Definition line: the term in its meaning colour, a long dash, a short definition (one line, from
 * the narration). (x, y) = baseline at the left edge (anchor start) or the middle (anchor middle).
 */
export const Definition: React.FC<{
  x: number;
  y: number;
  at: number;
  term: string;
  text: string;
  color?: string;
  size?: number;
  termSize?: number;
  source?: string;
  anchor?: 'start' | 'middle';
  opacity?: number;
  italic?: boolean;
}> = ({x, y, at, term, text, color = C.ink, size = 34, termSize = TYPE.label, source, anchor = 'start', opacity = 1, italic = false}) => {
  const frame = useCurrentFrame();
  if (frame < at || opacity <= 0.001) return null;
  // without a term the line is just the definition: no dash in front of it
  const dash = term ? '  —  ' : '';
  const wTerm = term ? measureText(term, termSize) : 0;
  const wDash = term ? measureText(dash, size) : 0;
  const wText = measureText(text, size, {italic});
  const w = wTerm + wDash + wText;
  const x0 = anchor === 'middle' ? x - w / 2 : x;
  const tTerm = term ? play(frame, at, Math.round(writeTime(term) * VIDEO.fps), linear) : 1;
  const atText = term ? at + Math.round(0.7 * writeTime(term) * VIDEO.fps) : at;
  const tText = play(frame, atText, Math.round(writeTime(text) * VIDEO.fps), linear);
  const srcT = source ? play(frame, atText + Math.round(writeTime(text) * VIDEO.fps), 15) : 0;
  return (
    <g opacity={opacity}>
      {term ? <Write x={x0} y={y} text={term} t={tTerm} size={termSize} color={color} anchor="start" /> : null}
      {term ? <Write x={x0 + wTerm + wDash / 2} y={y} text="—" t={tText > 0 ? 1 : 0} size={size} color={C.mute} anchor="middle" opacity={clamp01(tText * 3)} /> : null}
      <Write x={x0 + wTerm + wDash} y={y} text={text} t={tText} size={size} color={C.ink2} anchor="start" italic={italic} />
      {source && srcT > 0 ? (
        <text x={x0 + w + size * 0.5} y={y} fontSize={TYPE.small} fill={C.mute} opacity={srcT} fontStyle="italic">
          {source}
        </text>
      ) : null}
    </g>
  );
};

export type Fact = {at: number; value: string; label?: string};

/**
 * Numbers and facts in one line, e.g. [{value: '14', label: 'interviews'}, {value: '9', label:
 * 'follow-ups'}] → "14 interviews · 9 follow-ups". The value is bright, the label quiet; each fact
 * writes itself in at its own `at`. Anchor 'start' (default) or 'middle' (centred on x as a whole).
 */
export const Facts: React.FC<{x: number; y: number; items: Fact[]; size?: number; valueSize?: number; anchor?: 'start' | 'middle'; valueColor?: string; opacity?: number}> = ({
  x,
  y,
  items,
  size = 34,
  valueSize = TYPE.label,
  anchor = 'start',
  valueColor = C.ink,
  opacity = 1,
}) => {
  const frame = useCurrentFrame();
  if (opacity <= 0.001) return null;
  const sep = '   ·   ';
  const parts = items.map((f) => {
    const wv = measureText(f.value, valueSize);
    const wl = f.label ? measureText(' ' + f.label, size) : 0;
    return {f, wv, wl};
  });
  const wSep = measureText(sep, size);
  const total = parts.reduce((a, p) => a + p.wv + p.wl, 0) + wSep * Math.max(0, parts.length - 1);
  let cx = anchor === 'middle' ? x - total / 2 : x;
  return (
    <g opacity={opacity}>
      {parts.map(({f, wv, wl}, i) => {
        const x0 = cx;
        cx += wv + wl + wSep;
        if (frame < f.at) return null;
        const tv = play(frame, f.at, 20, linear);
        const tl = f.label ? play(frame, f.at + 8, Math.round(writeTime(f.label) * VIDEO.fps), linear) : 0;
        return (
          <g key={i}>
            {i > 0 ? <Write x={x0 - wSep / 2} y={y} text="·" t={1} size={size} color={C.mute} anchor="middle" opacity={tv} /> : null}
            <Write x={x0} y={y} text={f.value} t={tv} size={valueSize} color={valueColor} anchor="start" />
            {f.label ? <Write x={x0 + wv + measureText(' ', size)} y={y} text={f.label} t={tl} size={size} color={C.ink3} anchor="start" /> : null}
          </g>
        );
      })}
    </g>
  );
};
