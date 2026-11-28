#!/bin/bash
# Confirm first, then install HOMR locally (uv + Python 3.12 + model weights).
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/setup-homr-status.json"

if ! /usr/bin/osascript -e 'display dialog "Install HOMR (a second OMR engine, better on scans and photos)? This downloads uv, Python 3.12 and ONNX models — potentially several hundred MB — and then works offline." with title "PDF to Score HOMR Setup" buttons {"Cancel", "Install"} default button "Install"' >/dev/null 2>&1; then
  echo '{"ok":false,"done":true,"message":"Cancelled"}'
  exit 0
fi

/usr/bin/python3 "$HELPER" setup --engine homr --report "$REPORT"
