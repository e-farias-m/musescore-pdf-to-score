#!/bin/bash
# No-argument launcher: MuseScore 4.7's QProcess.start cannot pass arguments.
HELPER="$HOME/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py"
OUT="$HOME/Documents/MuseScore PDF/plugin-diagnostics.txt"
/usr/bin/python3 "$HELPER" diagnose --out "$OUT"
