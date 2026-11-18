import React from 'react';
import {Composition, useCurrentFrame} from 'remotion';
import {C, M, TYPE, VIDEO} from './theme';
import {Stage} from './Stage';
import {play, progress, lagged, type Pt} from './anim';
import {doubleSmooth, linear} from './rate';
import {Figure, POSES, figureJoints, walkPose, type PoseName} from './Figure';
import {Quote, Term, Write, Label} from './Text';
import {AgentHex, Magnifier, NoteCard, OpenBook, Pin, SpeechBubble, SummaryCard} from './Objects';
import {Thread} from './Thread';
import {Arrow, Brace, Connector, TimeAxis} from './Shapes';
import {FlashAround, Indicate, PassingFlash} from './Indication';
import {BorderFill, MorphPath} from './Creation';
import {hexPath} from './Objects';
import {circlePath} from './Draw';
import {FOLDER_PATH} from './Icons';

// Reference sheet of the kit (composition `kit-gallery`): palette, figure poses, text, objects and
// the manim animations, each running on a loop so stills at different frames show them mid-way.
// Render: node stills.mjs kit-gallery --at 1,3,6

const DUR = 8 * 30;

const Gallery: React.FC = () => {
  const frame = useCurrentFrame();
  const loop = frame % DUR;
  const sw: Array<[string, string, string]> = [
    ['work', C.work, 'BLUE_C trajectory'],
    ['thread', C.thread, 'YELLOW_D threads, pins'],
    ['agent', C.agent, 'TEAL_C agent'],
    ['paper', C.paper, 'GOLD_A paper, quotes'],
    ['limit', C.limit, 'RED_C limits'],
  ];
  const poses: PoseName[] = ['stand', 'give', 'receive', 'point', 'write', 'hold', 'think', 'speak', 'sit', 'slump'];
  const write = play(loop, 10, 45, linear);
  const t1 = play(loop, 20, 60, doubleSmooth);
  const morph = play(loop, 90, 40);
  const a: Pt = figureJoints({x: 300, y: 980, pose: POSES.give}).handF;
  return (
    <Stage>
      {sw.map(([k, col, name], i) => (
        <g key={k}>
          <circle cx={90 + i * 250} cy={70} r={22} fill={col} fillOpacity={0.25} stroke={col} strokeWidth={4} />
          <Label x={124 + i * 250} y={80} text={name} size={TYPE.small} anchor="start" color={C.ink3} />
        </g>
      ))}
      {poses.map((p, i) => (
        <g key={p}>
          <Figure x={110 + i * 180} y={370} pose={POSES[p]} accessory={(['cap', 'compass', 'wrench', 'pencil', 'list', 'laptop', 'none', 'headset', 'none', 'none'] as const)[i]} tone={i} draw={play(loop, i * 4, 60, doubleSmooth)} />
          <Label x={110 + i * 180} y={410} text={p} size={TYPE.small} color={C.mute} />
        </g>
      ))}
      <Figure x={110} y={560} pose={walkPose(loop / 9)} tone={1} accessory="wrench" />
      <Figure x={300} y={600} pose={POSES.sleep} rotate={-90} tone={2} />
      <Write x={420} y={520} text="articulation work" t={write} size={TYPE.term} anchor="start" />
      <Term x={420} y={600} text="work trajectory" t={play(loop, 40, 45)} color={C.work} underline anchor="start" />
      <Quote x={1360} y={560} text="the work done to keep trajectories on track" t={play(loop, 60, 75, linear)} width={900} />
      <AgentHex x={1120} y={760} draw={t1} />
      <Magnifier x={1300} y={760} draw={t1} />
      <Pin x={1440} y={800} glow={0.5} />
      <OpenBook x={1640} y={780} draw={t1} />
      <NoteCard x={1820} y={780} draw={t1} />
      <SummaryCard x={950} y={810} scale={0.6} draw={t1} lit={[0, 1, 0, 1]} />
      <SpeechBubble x={600} y={720} w={420} text="half speed at midnight" textT={play(loop, 30, 40, linear)} tails={[{tip: {x: 520, y: 800}}]} draw={t1} />
      <Thread a={{x: 380, y: 860}} b={{x: 780, y: 880}} draw={play(loop, 30, 30)} />
      <Arrow from={{x: 820, y: 900}} to={{x: 1020, y: 960}} bow={-30} t={play(loop, 50, 30)} color={C.work} />
      <Brace a={{x: 1100, y: 880}} b={{x: 1500, y: 880}} t={play(loop, 70, 45)} label="brace" />
      <TimeAxis x0={1080} x1={1840} y={980} t={play(loop, 20, 50)} ticks={12} majorEvery={6} cursor={0.4} />
      <MorphPath a={hexPath(1740, 640, 50)} b={FOLDER_PATH.replace(/-?\d+/g, (n) => n)} t={morph} strokeA={C.agent} strokeB={C.work} />
      <BorderFill d={circlePath(1600, 640, 40)} t={t1} stroke={C.thread} />
      <PassingFlash d="M 420 640 L 1000 640" t={progress(loop, 100, 40)} color={C.thread} width={8} />
      <line x1={420} y1={640} x2={1000} y2={640} stroke={C.thread} strokeWidth={3} opacity={0.5} />
      <FlashAround t={progress(loop, 140, 45)} cx={560} cy={600} w={300} h={70} color={M.WHITE} />
      <Indicate t={progress(loop, 180, 30)} about={{x: 1440, y: 770}}>
        <Pin x={1440} y={720} />
      </Indicate>
      <Connector from={{x: 1500, y: 160}} to={{x: 1800, y: 240}} label="trajectory" color={C.work} t={play(loop, 10, 50)} />
      {Array.from({length: 6}, (_, i) => (
        <circle key={i} cx={1500 + i * 60} cy={320} r={14 * lagged(loop, 120, 40, i, 6, 0.3)} fill={C.ink2} />
      ))}
      <circle cx={a.x} cy={a.y} r={4} fill={C.limit} />
    </Stage>
  );
};

export const KitGallery: React.FC = () => <Composition id="kit-gallery" component={Gallery} durationInFrames={DUR} fps={VIDEO.fps} width={VIDEO.width} height={VIDEO.height} />;
