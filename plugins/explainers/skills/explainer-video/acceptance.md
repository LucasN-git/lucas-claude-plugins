# Brief: acceptance of the whole video and upload package

The coordinating session hands this text to an Opus agent once all scenes are built, together with
the key, the plugin root `<plugin>` and the workspace path. Run every command from the workspace
unless it says `cd remotion`.

## Goal

The scenes have been checked one by one; you see the video as a whole, as a viewer does, fix what is
off and build the package. Read `remotion/STYLE.md` and `explainers/<key>/video/storyboard.md` first.

## Review

1. Stills of the whole video every 3 s at half size, plus contact sheets:
   ```bash
   cd remotion
   ./with-render-lock.sh node stills.mjs <key> --every 3 --scale 0.5 --out <scratch>/full
   python3 "<plugin>/scripts/video/sheets.py" <scratch>/full <scratch>/sheets 3 3
   ```
   The line per sheet names the seconds of its tiles; scene boundaries are in
   `explainers/<key>/video/timing.json` (`scenes[].start`).
2. Look closely at every scene boundary (`--at` with the seconds just before and after it).
3. Check across scene boundaries:
   - **Coherence:** Does a motif return looking the same? Does the transition fit, or does the
     picture jump?
   - **Bullet column:** everywhere in the same place, same size and form; never more than 4 to 5
     items; no item runs out of the picture.
   - **Dead air:** no empty first second, no still picture longer than a second, nothing important
     only in the last 1.5 s of a scene.
   - **Camera moves:** check every move at one-second intervals on stills; after a move every text
     stands fully in the picture, none is cut or covered during it.
   - **Legibility:** every text at least 30 px after zoom, nothing overlaps.
   - **Picture to word:** a sample per scene against `words.json`: does the step appear on its word,
     not before?
   - **Fidelity to the storyboard:** do the caveats ("our reading", "untested", "self-report") stand in
     the picture? Is there anything in the picture the storyboard does not have? Count the built
     scenes against the storyboard's scene list; a placeholder is a fault.
4. Fix in the scene files; the kit may only be extended. Then check the affected spots again as
   stills and `npx tsc --noEmit` clean.

## Package

```bash
python3 "<plugin>/scripts/video/package.py" <key>
```

Do not wrap it in `with-render-lock.sh`: the script takes the lock for the render itself. The full
render takes about 2 minutes per video minute and at least 10 GB free disk. Result in
`explainers/<key>/video/package/`: `video.mp4` (at most 47 MB by default), `poster.jpg`, `video.json`.
Choose the poster as a calm, telling picture and record the spot in
`explainers/<key>/video/package.json` (`"poster": "<scene_id>@<s>"`; format in the head of
`package.py`). Afterwards check stills from the encoded file (`--skip-render --skip-encode
--check-stills 30,150,...`) for banding in dark gradients and smeared lines; too soft →
`--skip-render --preset veryslow` or `--height 900`.

## Gates on the package

```bash
python3 "<plugin>/scripts/video/audiocheck.py" <key>
python3 "<plugin>/scripts/video/visualcheck.py" <key> --source package --frames
```

Both read the encoded `package/video.mp4` and render nothing; only the exit code of a finished run
counts. You do not fix a hard error of the sound gate (exit 1): delete nothing, change no threshold,
report it to the coordinating session at once. A hard error of the picture gate you fix; then package
and both gates again. Look at every picture warning on its still under
`remotion/out/check/<key>/visual/`: fix real weaknesses (then package and gates again), name false
alarms with a reason. Check the on-screen text list against storyboard and PDF.

Do not upload, commit nothing.

## Report

What you found and changed (per scene), what you still do not like, length and size of the package,
the poster spot, result of the type check, both gates (hard errors, picture warnings each real or
false alarm) and the listening list.
