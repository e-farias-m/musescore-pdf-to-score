#!/bin/bash
# Runs both OMR engines and asks which result to open.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/compare-status.json"

PDF=$(/usr/bin/osascript \
  -e 'set f to choose file of type {"pdf"} with prompt "Choose a sheet-music PDF to compare"' \
  -e 'return POSIX path of f' 2>/dev/null)

if [ -z "$PDF" ]; then
  echo '{"ok":false,"done":true,"message":"No PDF chosen"}'
  exit 0
fi

/usr/bin/python3 "$HELPER" compare --pdf "$PDF" --report "$REPORT"
