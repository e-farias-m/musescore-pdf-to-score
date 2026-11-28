#!/bin/bash
# Review-first launcher: transcribe, open Audiveris for corrections, re-export.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/convert-status.json"

PDF=$(/usr/bin/osascript \
  -e 'set f to choose file of type {"pdf"} with prompt "Choose a sheet-music PDF"' \
  -e 'return POSIX path of f' 2>/dev/null)

if [ -z "$PDF" ]; then
  echo '{"ok":false,"done":true,"message":"No PDF chosen"}'
  exit 0
fi

/usr/bin/python3 "$HELPER" convert --pdf "$PDF" --mode review --engine auto --report "$REPORT"
