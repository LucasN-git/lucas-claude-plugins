import React from 'react';
import {VideoCompositions} from './kit';
import {KitGallery} from './kit/Gallery';
import {VIDEOS} from './videos';

// Every video in src/videos/index.ts registers `<key>` (whole video) and `<key>-<scene_id>` (one scene).
// `kit-gallery` is the reference sheet of the kit (palette, figure poses, text, objects, animations).
export const RemotionRoot: React.FC = () => (
  <>
    {VIDEOS.map((video) => (
      <VideoCompositions key={video.id} paper={video} />
    ))}
    <KitGallery />
  </>
);
