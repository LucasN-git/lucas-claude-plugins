import timing from './timing.json';
import {type Timing, type VideoDef} from '../../kit';
import {S01Title} from './scenes/S01Title';
import {S02Idea} from './scenes/S02Idea';

// A tiny example video: two scenes, about 20 seconds, no voice-over. It shows the shape of a video
// folder; a real video lives in the same kind of folder, src/videos/<key>/, and reads its timing from
// the workspace instead of a local file:
//
//   import timing from '../../../../explainers/<key>/video/timing.json';
//
// (written by build_timing.py), and names its narration as audio: 'audio/<key>/episode.mp3' with the
// link public/audio/<key> -> ../../../explainers/<key>/video (see public/audio/README.md). Scene ids
// come from the storyboard; one component per scene id, scenes not built yet render as placeholders.

const t = timing as unknown as Timing;

export const example: VideoDef = {
  id: 'example',
  timing: t,
  scenes: {
    's01-title': S01Title,
    's02-idea': S02Idea,
  },
};
