#!/usr/bin/env bash
# Runs exactly one render, stills run or timing rebuild at a time (several agents on one machine; a render
# needs a lot of memory). Usage: ./with-render-lock.sh <command ...>  - waits until the lock is free and
# releases it afterwards. While the command runs, a background loop refreshes the lock every minute, so
# even a 30-minute full render does not count as abandoned. The lock lives in the temp folder
# (EXPLAINERS_RENDER_LOCK overrides the path).
LOCK="${EXPLAINERS_RENDER_LOCK:-${TMPDIR:-/tmp}/explainers-render.lock}"
while ! mkdir "$LOCK" 2>/dev/null; do
  # A lock not refreshed for 20 minutes counts as abandoned (its holder crashed).
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +20 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null; continue; fi
  sleep 3
done
( while sleep 60; do touch "$LOCK" 2>/dev/null || exit; done ) &
KEEP=$!
trap 'kill $KEEP 2>/dev/null; rmdir "$LOCK" 2>/dev/null' EXIT INT TERM
"$@"
