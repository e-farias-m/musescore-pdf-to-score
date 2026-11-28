#!/bin/bash
# Asks whether to merge multiple movements, then produces the final result.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/merge-status.json"
JOBFILE="$HOME/Library/Application Support/PDFtoScore/latest_job.txt"

if [ ! -f "$JOBFILE" ]; then
  echo '{"ok":false,"done":true,"message":"No recent conversion found"}'
  exit 0
fi

JOB=$(cat "$JOBFILE")
FIRST=$(find "$JOB/parts" -maxdepth 1 -type f \( -name '*.mxl' -o -name '*.musicxml' \) 2>/dev/null | sort | head -1)

BUTTON=$(/usr/bin/osascript -e 'display dialog "Audiveris found more than one movement. Merge them into one score?" with title "PDF to Score" buttons {"Open first part", "Merge"} default button "Merge"' 2>/dev/null | grep -o 'button returned:[^,]*' | sed 's/button returned://')

if [ "$BUTTON" = "Merge" ]; then
  /usr/bin/python3 "$HELPER" merge --job-dir "$JOB" --all-parts --report "$REPORT"
else
  ESCAPED=$(printf '%s' "$FIRST" | sed 's/\\/\\\\/g; s/"/\\"/g')
  echo "{\"ok\":true,\"done\":true,\"message\":\"Opening first part\",\"result\":\"$ESCAPED\"}"
fi
