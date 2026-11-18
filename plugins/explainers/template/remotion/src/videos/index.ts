import {type VideoDef} from '../kit';
import {example} from './example/video';

// The list of videos of this project. A new video gets its folder src/videos/<key>/ with a video.ts
// that exports a VideoDef, one import line here and one entry in VIDEOS. The example can be removed
// once a real video exists (delete its folder, its import and its entry).
export const VIDEOS: VideoDef[] = [example];
