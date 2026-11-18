import React from 'react';
import {AbsoluteFill, Audio, Composition, Sequence, getStaticFiles, staticFile, useCurrentFrame} from 'remotion';
import {C, SANS, TYPE, VIDEO} from './theme';
import {Footer, type LegendChip} from './Footer';
import {SceneTiming, SceneTimingProvider, sceneWindows, videoDuration, type SceneWindow, type Timing} from './timing';
import {GlowDefs, Stage} from './Stage';
import {Write} from './Text';
import {play} from './anim';
import {DEFAULT_TRANSITION, TransitionFrame, transitionFrames, type SceneTransition} from './Transition';

export type PaperDef = {
  /** the video's key (slug): composition id, folder name under explainers/ and src/videos/ */
  id: string;
  timing: Timing;
  /** one component per storyboard scene_id; scenes not built yet render as a placeholder */
  scenes: Record<string, React.FC>;
  /** legend chips in the footer, from their cue onwards */
  legends?: LegendChip[];
  /** transition INTO a scene, by scene_id; scenes without an entry get DEFAULT_TRANSITION */
  transitions?: Record<string, SceneTransition>;
  /**
   * Narration track, as a path inside public/ (e.g. 'audio/<key>/episode.mp3'). Used only when
   * the file is actually there (getStaticFiles), so the video renders silent before the voice-over.
   */
  audio?: string;
};

/** True if a file exists in public/ (resolved at bundle time). */
export function hasStaticFile(path: string): boolean {
  return getStaticFiles().some((f) => f.name === path);
}

const audioOf = (paper: PaperDef) => (paper.audio && hasStaticFile(paper.audio) ? staticFile(paper.audio) : null);

/** Stand-in for a scene that is not built yet, so the full video always renders end to end. */
const Placeholder: React.FC<{win: SceneWindow}> = ({win}) => {
  const frame = useCurrentFrame();
  return (
    <Stage>
      <Write x={960} y={520} text={win.id} t={play(frame, 6, 30)} size={TYPE.term} color={C.mute} />
      <text x={960} y={584} textAnchor="middle" fontSize={TYPE.small} fill={C.faint} style={{fontFamily: SANS}}>
        {win.turns.map((t) => t.kind).join(' · ')}
      </text>
    </Stage>
  );
};

const FooterLayer: React.FC<{paper: PaperDef; offset: number}> = ({paper, offset}) => (
  <AbsoluteFill>
    <svg viewBox={`0 0 ${VIDEO.width} ${VIDEO.height}`} width="100%" height="100%">
      <GlowDefs>
        <Footer timing={paper.timing} offset={offset} legends={paper.legends} />
      </GlowDefs>
    </svg>
  </AbsoluteFill>
);

const SceneBody: React.FC<{paper: PaperDef; win: SceneWindow}> = ({paper, win}) => {
  const Scene = paper.scenes[win.id];
  return (
    <SceneTimingProvider value={new SceneTiming(win, VIDEO.fps)}>
      {Scene ? <Scene /> : <Placeholder win={win} />}
    </SceneTimingProvider>
  );
};

const transitionInto = (paper: PaperDef, id: string | undefined): SceneTransition => (id ? paper.transitions?.[id] ?? DEFAULT_TRANSITION : {kind: 'none'});

/** One scene inside the video, running `outFrames` past its window so the next one can come in over it. */
const SceneSlot: React.FC<{paper: PaperDef; win: SceneWindow; inTr: SceneTransition; outTr: SceneTransition; inFrames: number; outFrames: number}> = ({paper, win, inTr, outTr, inFrames, outFrames}) => {
  const frame = useCurrentFrame();
  const inT = inFrames > 0 ? frame / inFrames : 1;
  const outT = outFrames > 0 ? (frame - win.durationInFrames) / outFrames : 0;
  return (
    <TransitionFrame inT={inT} inKind={inTr.kind} outT={outT} outKind={outTr.kind}>
      <SceneBody paper={paper} win={win} />
    </TransitionFrame>
  );
};

/** The whole video: scenes in sequence on the narration timeline with transitions, footer and narration on top. */
export const PaperVideo: React.FC<{paper: PaperDef}> = ({paper}) => {
  const windows = sceneWindows(paper.timing, VIDEO.fps);
  const audio = audioOf(paper);
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      {windows.map((w, i) => {
        const inTr = i === 0 ? ({kind: 'fade', seconds: 1} as SceneTransition) : transitionInto(paper, w.id);
        const outTr = transitionInto(paper, windows[i + 1]?.id);
        const inFrames = transitionFrames(inTr, VIDEO.fps);
        const outFrames = i + 1 < windows.length ? transitionFrames(outTr, VIDEO.fps) : 0;
        return (
          <Sequence key={w.id} from={w.from} durationInFrames={w.durationInFrames + outFrames} name={w.id}>
            <SceneSlot paper={paper} win={w} inTr={inTr} outTr={outTr} inFrames={inFrames} outFrames={outFrames} />
          </Sequence>
        );
      })}
      <FooterLayer paper={paper} offset={0} />
      {audio ? <Audio src={audio} /> : null}
    </AbsoluteFill>
  );
};

/** One scene alone, timed exactly as in the full video, with its own stretch of the narration. */
export const PaperScene: React.FC<{paper: PaperDef; sceneId: string}> = ({paper, sceneId}) => {
  const win = sceneWindows(paper.timing, VIDEO.fps).find((w) => w.id === sceneId);
  if (!win) throw new Error(`no scene ${sceneId}`);
  const audio = audioOf(paper);
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      <SceneSlot paper={paper} win={win} inTr={{kind: 'none'}} outTr={{kind: 'none'}} inFrames={0} outFrames={0} />
      <FooterLayer paper={paper} offset={win.from} />
      {audio ? <Audio src={audio} trimBefore={win.from} trimAfter={win.from + win.durationInFrames} /> : null}
    </AbsoluteFill>
  );
};

// Props of a composition must be JSON (Remotion serialises them), so the paper object is closed
// over here instead of being passed as a prop.
const made = new WeakMap<PaperDef, {Video: React.FC; Scene: React.FC<{sceneId: string}>}>();
function componentsFor(paper: PaperDef) {
  let c = made.get(paper);
  if (!c) {
    const Video: React.FC = () => <PaperVideo paper={paper} />;
    const Scene: React.FC<{sceneId: string}> = ({sceneId}) => <PaperScene paper={paper} sceneId={sceneId} />;
    c = {Video, Scene};
    made.set(paper, c);
  }
  return c;
}

/** Compositions for one paper: `<id>` (whole video) and `<id>-<scene_id>` for every scene. */
export const PaperCompositions: React.FC<{paper: PaperDef}> = ({paper}) => {
  const windows = sceneWindows(paper.timing, VIDEO.fps);
  const {Video, Scene} = componentsFor(paper);
  const common = {fps: VIDEO.fps, width: VIDEO.width, height: VIDEO.height};
  return (
    <>
      <Composition id={paper.id} component={Video} durationInFrames={videoDuration(paper.timing, VIDEO.fps)} {...common} />
      {windows.map((w) => (
        <Composition key={w.id} id={`${paper.id}-${w.id}`} component={Scene} durationInFrames={w.durationInFrames} defaultProps={{sceneId: w.id}} {...common} />
      ))}
    </>
  );
};

// Neutral names for the same things: a video does not have to be about a paper.
export type VideoDef = PaperDef;
export const VideoCompositions = PaperCompositions;
