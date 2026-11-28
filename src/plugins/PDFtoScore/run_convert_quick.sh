#!/bin/bash
# Quick conversion launcher: asks for the PDF with a native macOS dialog.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/convert-status.json"

PDF=$(/usr/bin/osascript \
  -e 'set f to choose file of type {"pdf"} with prompt "Choose a sheet-music PDF"' \
  -e 'return POSIX path of f' 2>/dev/null)

if [ -z "$PDF" ]; then
  echo '{"ok":false,"done":true,"message":"No PDF chosen"}'
  exit 0
fi

/usr/bin/python3 "$HELPER" convert --pdf "$PDF" --mode quick --engine auto --report "$REPORT"
