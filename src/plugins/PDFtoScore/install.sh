#!/bin/bash
# Install / update the PDF to Score plugin for MuseScore Studio 4.7+ on macOS.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HOME/Documents/MuseScore4/Plugins"
SUB="$ROOT/PDFtoScore"

mkdir -p "$SUB/bin"

# Clean up earlier layouts and test clones.
rm -f "$SUB"/*.qml \
      "$ROOT/PDFtoScore Diagnostics.qml" "$ROOT/PDFtoScore Setup.qml" \
      "$ROOT/Diagnostics.qml" "$ROOT/Setup.qml" "$ROOT/PDFtoScore.qml" \
      "$ROOT/pdfclone.qml" "$ROOT/clone.qml"

cp "$HERE/bin/pdfscore_helper.py" "$SUB/bin/pdfscore_helper.py"
cp "$HERE/bin/preprocess.py" "$SUB/bin/preprocess.py"
cp "$HERE/bin/enable_plugins.py" "$SUB/bin/enable_plugins.py"
chmod +x "$SUB/bin/pdfscore_helper.py" "$SUB/bin/preprocess.py" "$SUB/bin/enable_plugins.py"
for script in run_diag.sh run_setup.sh run_setup_homr.sh run_convert_quick.sh run_convert_review.sh run_compare.sh run_merge.sh; do
  cp "$HERE/$script" "$SUB/$script"
  chmod +x "$SUB/$script"
done

# MuseScore 4.7 only exposes QML files placed at the Plugins root.
cp "$HERE/diagnostics.qml" "$ROOT/pdfscore_diagnostics.qml"
cp "$HERE/setup.qml"       "$ROOT/pdfscore_setup.qml"
cp "$HERE/pdfscore_setup_homr.qml" "$ROOT/pdfscore_setup_homr.qml"
cp "$HERE/pdftoscore.qml"      "$ROOT/pdfscore.qml"
cp "$HERE/pdfscore_compare.qml" "$ROOT/pdfscore_compare.qml"
cp "$HERE/pdfscore_review.qml" "$ROOT/pdfscore_review.qml"

echo "Installed PDF to Score to $ROOT"
echo "QML: pdfscore, pdfscore_compare, pdfscore_review, pdfscore_setup, pdfscore_setup_homr, pdfscore_diagnostics"
echo "Helper: $SUB/bin/pdfscore_helper.py"
echo
echo "Run Install.command for guided setup (it also enables the plugins)."
echo "Manual users: enable the entries in Plugins → Manage Plugins…"
