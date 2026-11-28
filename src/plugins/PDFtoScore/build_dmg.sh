#!/bin/bash
# Build a macOS DMG containing a double-clickable installer app.
# Usage: bash build_dmg.sh [output.dmg]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT="${1:-$HERE/pdf-to-score.dmg}"
STAGE="$(mktemp -d /tmp/pdfscore-dmg.XXXXXX)"
trap 'rm -rf "$STAGE"' EXIT

APP="$STAGE/PDF to Score/Install PDF to Score.app"

mkdir -p "$STAGE/PDF to Score"

cat > "$STAGE/install.applescript" <<'APPLESCRIPT'
on run
	set res to POSIX path of (path to me) & "Contents/Resources/"
	do shell script "bash '" & res & "Install.command'"
end run
APPLESCRIPT

osacompile -o "$APP" "$STAGE/install.applescript"
mkdir -p "$APP/Contents/Resources"

# Bundle the complete plugin payload where Install.command expects it.
cp -R "$HERE"/. "$APP/Contents/Resources/"
rm -f "$APP/Contents/Resources/build_dmg.sh" \
      "$APP/Contents/Resources/pdf-to-score.dmg" \
      "$APP/Contents/Resources/install.applescript"

cat > "$STAGE/PDF to Score/README.txt" <<'README'
PDF to Score for MuseScore Studio 4.7+

1. Double-click "Install PDF to Score.app".
2. Answer the dialogs (quit MuseScore if asked, then approve the downloads).
3. Open MuseScore — the PDF to Score menu is ready.

If macOS says the app is from an unidentified developer, right-click it and
choose Open. The installer keeps a log at:
~/Documents/MuseScore4/Plugins/PDFtoScore/install-log.txt

Plugin code: MIT licence. OMR engines: separate AGPL-3.0 programs.
Source: https://github.com/e-farias-m/musescore-pdf-to-score
README

/usr/bin/hdiutil create \
  -volname "PDF to Score" \
  -srcfolder "$STAGE/PDF to Score" \
  -ov \
  -format UDZO \
  "$OUTPUT" >/dev/null

echo "Created: $OUTPUT"
