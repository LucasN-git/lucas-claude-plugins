import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clamp01, mix} from './anim';
import {smooth} from './rate';

// Scene transitions. Scenes follow each other on the narration timeline; instead of a hard cut, the
// outgoing scene keeps rendering for `seconds` after its window ends while the incoming one comes in
// on top. The transition is named on the incoming scene (PaperDef.transitions); without an entry
// the default applies, which looks right without any work: a soft dissolve (0.8 s).
//
//   fade     dissolve: the incoming scene fades in over the outgoing one, which keeps running untouched
//   pan      camera pan to the right: outgoing slides out left, incoming slides in from the right
//   rise     camera tilt down: outgoing moves up and out, incoming rises from below
//   dive     zoom into the middle of the outgoing picture, the incoming opens from a smaller scale
// The outgoing scene is never scaled or faded during a fade: Chrome leaves faint rectangles around
// blurred (glow) elements inside a transformed, semi-transparent layer, and an untouched outgoing
// layer avoids them. pan/rise/dive move whole layers; prefer them between scenes without glows.
//   none     hard join: use it only when the incoming scene's first frame repeats the outgoing
//            scene's last picture (a shared element that then transforms), so nothing visibly cuts

export type TransitionKind = 'fade' | 'pan' | 'rise' | 'dive' | 'none';
export type SceneTransition = {kind: TransitionKind; seconds?: number};

export const DEFAULT_TRANSITION: SceneTransition = {kind: 'fade', seconds: 0.8};

export const transitionFrames = (t: SceneTransition, fps: number) => (t.kind === 'none' ? 0 : Math.round((t.seconds ?? DEFAULT_TRANSITION.seconds!) * fps));

/**
 * Wraps one scene. `inT` is the incoming progress (0 → 1 over the first frames of the scene),
 * `outT` the outgoing progress (0 → 1 over the frames after the scene's window), each with the
 * kind of the transition it belongs to.
 */
export const TransitionFrame: React.FC<{inT: number; inKind: TransitionKind; outT: number; outKind: TransitionKind; children: React.ReactNode}> = ({inT, inKind, outT, outKind, children}) => {
  const i = smooth(clamp01(inT));
  const o = smooth(clamp01(outT));
  let opacity = 1;
  let tx = 0;
  let ty = 0;
  let scale = 1;
  if (inT < 1) {
    if (inKind === 'fade') opacity = i;
    else if (inKind === 'pan') tx += mix(1920, 0, i);
    else if (inKind === 'rise') ty += mix(1080, 0, i);
    else if (inKind === 'dive') {
      opacity = clamp01(i * 1.6);
      scale *= mix(0.6, 1, i);
    }
  }
  if (outT > 0) {
    if (outKind === 'pan') tx += mix(0, -1920, o);
    else if (outKind === 'rise') ty += mix(0, -1080, o);
    else if (outKind === 'dive') {
      scale *= mix(1, 2.6, o);
      opacity *= 1 - clamp01((o - 0.4) / 0.6);
    }
  }
  if (opacity <= 0.001) return null;
  const plain = opacity >= 1 && tx === 0 && ty === 0 && scale === 1;
  return (
    <AbsoluteFill style={plain ? undefined : {opacity, transform: `translate(${tx}px, ${ty}px) scale(${scale})`, transformOrigin: '50% 50%'}}>{children}</AbsoluteFill>
  );
};
