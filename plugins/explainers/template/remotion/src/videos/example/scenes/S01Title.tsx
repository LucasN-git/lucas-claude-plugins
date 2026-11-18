import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, Stage, TYPE, Term, Write, linear, play, useSceneTiming} from '../../../kit';

// Scene s01-title, turn 0: the title writes itself on its cue, a subtitle follows.
export const S01Title: React.FC = () => {
  const frame = useCurrentFrame();
  const T = useSceneTiming();
  const title = play(frame, T.cue(0, 'how an explainer video'), T.s(1.8), linear);
  const sub = play(frame, T.cue(0, 'two short scenes'), T.s(1.2), linear);
  return (
    <Stage>
      <Term x={960} y={480} text="An example video" t={title} size={TYPE.display} color={C.ink} />
      <Write x={960} y={600} text="two scenes, timed by timing.json" t={sub} size={TYPE.label} color={C.ink2} />
    </Stage>
  );
};
