import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Arrow, Bullets, C, STROKE, Stage, TYPE, Write, doubleSmooth, play, useSceneTiming} from '../../../kit';

// Scene s02-idea, turn 0: script -> timing -> scene, drawn left to right on the narrator's cues, with
// the running summary in the bullet column.
export const S02Idea: React.FC = () => {
  const frame = useCurrentFrame();
  const T = useSceneTiming();
  const c = {
    script: T.cue(0, 'The script says'),
    timing: T.cue(0, 'the timing file says when'),
    scene: T.cue(0, 'and the scene draws'),
  };
  const boxes = [
    {x: 260, label: 'script', at: c.script},
    {x: 640, label: 'timing', at: c.timing},
    {x: 1020, label: 'scene', at: c.scene},
  ];
  return (
    <Stage>
      {boxes.map((b, i) => {
        const t = play(frame, b.at, T.s(1), doubleSmooth);
        return (
          <g key={b.label} opacity={t}>
            <rect x={b.x - 130} y={460} width={260} height={160} rx={18} fill="none" stroke={C.ink} strokeWidth={STROKE.regular} />
            <Write x={b.x} y={555} text={b.label} t={t} size={TYPE.label} color={C.ink} />
            {i > 0 ? <Arrow from={{x: boxes[i - 1].x + 140, y: 540}} to={{x: b.x - 140, y: 540}} t={t} color={C.ink2} width={STROKE.thin} /> : null}
          </g>
        );
      })}
      <Bullets
        items={[
          {at: c.script, text: 'what is said'},
          {at: c.timing, text: 'when it is said'},
          {at: c.scene, text: 'what is seen'},
        ]}
      />
    </Stage>
  );
};
