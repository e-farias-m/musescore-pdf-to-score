#!/bin/bash
# Double-click this file in Finder to install PDF to Score on macOS.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$HOME/Documents/MuseScore4/Plugins"
DEST="$HOME/Documents/MuseScore4/Plugins/PDFtoScore"
DATA="$HOME/Library/Application Support/PDFtoScore"
LOG="$DEST/install-log.txt"

say() {
  /usr/bin/osascript -e "display dialog \"$1\" buttons {\"OK\"} default button 1 giving up after 120" >/dev/null 2>&1 || true
}

ask() {
  /usr/bin/osascript -e "display dialog \"$1\" buttons {\"Skip\", \"Install\"} default button \"Install\"" 2>/dev/null | grep -q "Install"
}

log() {
  echo "$1" >> "$LOG" 2>/dev/null || true
}

mkdir -p "$DATA" "$DEST"
: > "$LOG"
log "Install started: $(date)"

if [ ! -d "/Applications/MuseScore 4.app" ]; then
  say "MuseScore Studio 4 was not found in /Applications. Install MuseScore 4.7 or newer, then run this installer again."
  exit 1
fi

VERSION=$(/usr/bin/defaults read "/Applications/MuseScore 4.app/Contents/Info.plist" CFBundleShortVersionString 2>/dev/null || echo "0.0")
MINOR=$(echo "$VERSION" | /usr/bin/cut -d. -f2)
if [ "${MINOR:-0}" -lt 7 ] 2>/dev/null; then
  say "MuseScore $VERSION was found. This plugin needs MuseScore Studio 4.7 or newer."
  exit 1
fi

while /usr/bin/pgrep -f "/Applications/MuseScore 4.app/Contents/MacOS/mscore" >/dev/null 2>&1; do
  /usr/bin/osascript -e 'display dialog "Please quit MuseScore completely, then click OK." buttons {"OK"} default button 1' >/dev/null 2>&1 || true
done

say "Welcome. This installs PDF to Score for MuseScore. You'll be asked about each download. Click OK to continue."
log "Copying plugin files"
bash "$HERE/install.sh" >> "$LOG" 2>&1 || { say "Could not copy the plugin files. See $LOG"; exit 1; }

/usr/bin/python3 "$DEST/bin/enable_plugins.py" >> "$LOG" 2>&1 || { say "Could not enable the plugins. See $LOG"; exit 1; }

HELPER="$DEST/bin/pdfscore_helper.py"

if ask "Install Audiveris 5.11.0 (about 85 MB, includes its own Java runtime)? Downloaded from GitHub and checksum-verified. Chosen by default for clean scores and correction mode."; then
  say "Installing Audiveris. This can take a minute."
  /usr/bin/python3 "$HELPER" setup --engine audiveris --report "$DATA/setup-status.json" >> "$LOG" 2>&1
  RESULT=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("message","unknown"))' "$DATA/setup-status.json" 2>/dev/null || echo "unknown")
  say "Audiveris setup: $RESULT"
  log "Audiveris: $RESULT"
fi

if ask "Install HOMR 0.7.1 (uv, Python 3.12 and ONNX models; potentially several hundred MB)? Recommended for scans and photos. You can also install it later from the Plugins menu."; then
  say "Installing HOMR. This can take several minutes."
  /usr/bin/python3 "$HELPER" setup --engine homr --report "$DATA/setup-homr-status.json" >> "$LOG" 2>&1
  RESULT=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("message","unknown"))' "$DATA/setup-homr-status.json" 2>/dev/null || echo "unknown")
  say "HOMR setup: $RESULT"
  log "HOMR: $RESULT"
fi

# Final safety check: make sure MuseScore did not remove any QML file.
COUNT=$(/usr/bin/find "$ROOT" -maxdepth 1 -name 'pdfscore*.qml' -type f | /usr/bin/wc -l | /usr/bin/tr -d ' ')
if [ "${COUNT:-0}" -lt 6 ]; then
  log "Plugin files missing at the end; restoring them"
  bash "$HERE/install.sh" >> "$LOG" 2>&1 || true
  /usr/bin/python3 "$DEST/bin/enable_plugins.py" >> "$LOG" 2>&1 || true
  COUNT=$(/usr/bin/find "$ROOT" -maxdepth 1 -name 'pdfscore*.qml' -type f | /usr/bin/wc -l | /usr/bin/tr -d ' ')
fi

if [ "${COUNT:-0}" -lt 6 ]; then
  say "Setup did not finish correctly: only $COUNT of 6 plugin files are present. See $LOG"
  exit 1
fi

say "Setup complete. Open MuseScore - the PDF to Score menu is ready, even with no score open. Log: $LOG"
log "Install finished: $(date)"
