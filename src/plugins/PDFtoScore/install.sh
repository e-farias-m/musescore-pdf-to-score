#!/bin/bash
# Install / update the PDF to Score plugin for MuseScore Studio 4.7+.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HOME/Documents/MuseScore4/Plugins"
SUB="$ROOT/PDFtoScore"

mkdir -p "$SUB/bin"

# Remove any modern-extension attempt from earlier builds.
rm -rf "$HOME/Library/Application Support/MuseScore/MuseScore4/extensions/pdfscore" 2>/dev/null || true
rm -f "$ROOT"/pdfscore*.qml "$ROOT"/pdfclone.qml "$ROOT"/clone.qml 2>/dev/null || true
rm -rf "$SUB" 2>/dev/null || true
mkdir -p "$SUB/bin"

cp "$HERE/diagnostics.qml"          "$ROOT/pdfscore_diagnostics.qml"
cp "$HERE/setup.qml"                "$ROOT/pdfscore_setup.qml"
cp "$HERE/pdftoscore.qml"           "$ROOT/pdfscore.qml"
cp "$HERE/pdfscore_compare.qml"     "$ROOT/pdfscore_compare.qml"
cp "$HERE/pdfscore_review.qml"      "$ROOT/pdfscore_review.qml"
cp "$HERE/pdfscore_setup_homr.qml"  "$ROOT/pdfscore_setup_homr.qml"
cp "$HERE/bin/"*.py "$SUB/bin/"
cp "$HERE/"run_*.sh "$SUB/"
chmod +x "$SUB/bin/"*.py "$SUB/"run_*.sh

echo "Installed PDF to Score to $ROOT"
echo "Run Install.command for guided setup (it also enables the plugins)."
echo "Manual users: enable the entries in Plugins → Manage Plugins…"
