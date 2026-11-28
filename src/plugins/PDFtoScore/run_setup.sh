#!/bin/bash
# Confirm first, then install Audiveris locally. No QProcess arguments needed.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
REPORT="$HOME/Library/Application Support/PDFtoScore/setup-status.json"

if ! /usr/bin/osascript -e 'display dialog "Download and install Audiveris 5.11.0 (about 85 MB) from its official GitHub release? The checksum is verified. After this, conversion works offline." with title "PDF to Score Setup" buttons {"Cancel", "Install"} default button "Install"' >/dev/null 2>&1; then
  echo '{"ok":false,"done":true,"message":"Cancelled"}'
  exit 0
fi

/usr/bin/python3 "$HELPER" setup --engine audiveris --report "$REPORT"
