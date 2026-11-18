import React, {createContext, useContext} from 'react';

// Shape of timing.json, written by the plugin's scripts/video/build_timing.py. All times are seconds on the
// episode timeline (= the final audio track). Scenes never contain fixed frames: they ask for a
// turn or a cue phrase, so rebuilding timing.json re-times every scene.

export type TimingCue = {at: string; share: number; t: number};
export type TimingTurn = {
  chapter: string;
  turn: number;
  scene_id: string;
  scene_turn: number;
  kind?: string;
  speaker?: string;
  start: number;
  seconds: number;
  words: number;
  /** `t` = absolute second; from word timestamps when cue_method is "words", else by character share. */
  cues: TimingCue[];
};
export type TimingChapter = {id: string; title: string; start: number; end: number};
export type TimingScene = {id: string; turns: number[]; start: number; end: number};
export type Timing = {
  /** the video's key (older files call it only `paper`) */
  paper: string;
  key?: string;
  source: 'estimate' | 'episode';
  cue_method: 'char_share' | 'words';
  seconds: number;
  chapters: TimingChapter[];
  scenes: TimingScene[];
  turns: TimingTurn[];
};

/** A scene's picture is up this long before its first word, so the image settles before speech. */
export const LEAD_IN = 0.6;
/** The last scene holds this long after the last word. */
export const TAIL = 2.5;

export type SceneWindow = {
  id: string;
  /** First frame of the scene on the video timeline. */
  from: number;
  durationInFrames: number;
  turns: TimingTurn[];
};

/** Cuts the video timeline into scene windows: each scene runs until the next one begins. */
export function sceneWindows(timing: Timing, fps: number): SceneWindow[] {
  const starts = timing.scenes.map((s, i) => (i === 0 ? 0 : Math.max(0, s.start - LEAD_IN)));
  return timing.scenes.map((s, i) => {
    const from = Math.round(starts[i] * fps);
    const endSec = i + 1 < starts.length ? starts[i + 1] : s.end + TAIL;
    return {
      id: s.id,
      from,
      durationInFrames: Math.round(endSec * fps) - from,
      turns: s.turns.map((n) => timing.turns[n]),
    };
  });
}

export function videoDuration(timing: Timing, fps: number): number {
  const w = sceneWindows(timing, fps);
  const last = w[w.length - 1];
  return last.from + last.durationInFrames;
}

/** Absolute second of a cue anywhere in the video (for overlays outside a scene, e.g. legend chips). */
export function cueSeconds(timing: Timing, sceneId: string, sceneTurn: number, phrase: string): number {
  const turn = timing.turns.find((t) => t.scene_id === sceneId && t.scene_turn === sceneTurn);
  if (!turn) throw new Error(`timing: no turn ${sceneTurn} in scene ${sceneId}`);
  const cue = turn.cues.find((c) => c.at === phrase);
  if (!cue) throw new Error(`timing: no cue "${phrase}" in ${sceneId} turn ${sceneTurn}; add it to extra_cues.json and rebuild timing.json`);
  return cue.t;
}

/** Time lookups for one scene, in frames relative to the scene's first frame. */
export class SceneTiming {
  constructor(
    readonly win: SceneWindow,
    readonly fps: number,
  ) {}

  get duration(): number {
    return this.win.durationInFrames;
  }

  /** Converts an absolute second to a frame of this scene. */
  frameAt(seconds: number): number {
    return Math.round(seconds * this.fps) - this.win.from;
  }

  turn(i: number): {from: number; end: number; duration: number} {
    const t = this.win.turns[i];
    if (!t) throw new Error(`timing: scene ${this.win.id} has no turn ${i}`);
    const from = this.frameAt(t.start);
    const end = this.frameAt(t.start + t.seconds);
    return {from, end, duration: end - from};
  }

  /** Frame at which the narrator begins `phrase` in turn `i` of this scene. */
  cue(i: number, phrase: string): number {
    const t = this.win.turns[i];
    if (!t) throw new Error(`timing: scene ${this.win.id} has no turn ${i}`);
    const c = t.cues.find((x) => x.at === phrase);
    if (!c) {
      throw new Error(`timing: no cue "${phrase}" in ${this.win.id} turn ${i}; add it to extra_cues.json and rebuild timing.json`);
    }
    return this.frameAt(c.t);
  }

  /** Seconds → frames, for durations of motions. */
  s(seconds: number): number {
    return Math.round(seconds * this.fps);
  }

  /**
   * End frame of the narrated `phrase` in turn `i`: the frame where the next cue of that turn begins,
   * or the turn's end. Lets a motion fill exactly the time the narrator spends on its words.
   */
  cueEnd(i: number, phrase: string): number {
    const t = this.win.turns[i];
    const start = this.cue(i, phrase);
    const later = t.cues.map((c) => this.frameAt(c.t)).filter((f) => f > start);
    return later.length ? Math.min(...later) : this.turn(i).end;
  }
}

const Ctx = createContext<SceneTiming | null>(null);

export const SceneTimingProvider: React.FC<{value: SceneTiming; children: React.ReactNode}> = ({value, children}) =>
  React.createElement(Ctx.Provider, {value}, children);

export function useSceneTiming(): SceneTiming {
  const t = useContext(Ctx);
  if (!t) throw new Error('useSceneTiming outside a SceneTimingProvider');
  return t;
}
