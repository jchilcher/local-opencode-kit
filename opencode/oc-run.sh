#!/bin/bash
# oc-run: `opencode run` plus outer spec re-check turns (Linux / macOS version of oc-run.ps1).
# `opencode run` exits when the session goes idle, so the verify-loop plugin cannot re-prompt there. This wrapper runs
# the task, then continues the same session with a spec re-check prompt, up to RECHECK times, and stops as soon as a
# re-check turn changes no file. RECHECK is 0 by default: the turn cost 16% of passes per hour for 1 pass in 28.
# On the hard tier this turn took one project from 0 to 90/90 tests.
# Usage: oc-run.sh "task prompt"   (env: RECHECK=0 AGENT=lean MODEL=local/qwen3.6-35b-a3b DIR=.)
set -u
PROMPT=${1:?usage: oc-run.sh "task prompt"}
RECHECK=${RECHECK:-0}; AGENT=${AGENT:-lean}; DIR=${DIR:-$PWD}; MODEL=${MODEL:-}
MSG='Before finishing, check your work against the spec once more. 1) List every function, class, method, exception and constant the spec names, and prove each exists with the exact name and signature the spec gives. 2) Check each example in the spec against your code. 3) Re-run your tests. Fix every mismatch you find. If everything already matches, reply DONE and change nothing.'
args=(--dir "$DIR" --agent "$AGENT"); [ -n "$MODEL" ] && args+=(--model "$MODEL")
opencode run "${args[@]}" "$PROMPT"
for ((i = 1; i <= RECHECK; i++)); do
  marker=$(mktemp); sleep 1
  echo; echo "[oc-run] spec re-check $i/$RECHECK"
  opencode run "${args[@]}" --continue "$MSG"
  changed=$(find "$DIR" -type f -newer "$marker" ! -path '*/.git/*' ! -path '*/__pycache__/*' ! -path '*/node_modules/*' | head -1)
  rm -f "$marker"
  [ -z "$changed" ] && { echo "[oc-run] re-check changed nothing; done"; break; }
done
