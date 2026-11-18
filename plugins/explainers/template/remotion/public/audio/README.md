One link per video: public/audio/<key> -> ../../../explainers/<key>/video (relative to this folder),
so a video's video.ts can name its narration as 'audio/<key>/episode.mp3'. Without the link the video
renders silent. Create it from the remotion/ folder with:

    ln -s ../../../explainers/<key>/video public/audio/<key>
