# OMR engine notes

## Audiveris 5.11.0 (current default)

- Free, open source, AGPL-3.0, cross-platform.
- macOS DMG bundles its own JRE and Tesseract OCR languages
  (`eng, fra, ita, por, spa`). No separate Java install.
- CLI and GUI; the GUI is a genuine correction editor, which is why it is used
  for the "review & correct" mode.
- Best on clean, flat scans around 300 DPI. A public benchmark
  (Sheetly, Oct 2026, reproducible) measured roughly 88% strict F1 on clean
  renders, ~50% on simulated phone photos and ~58% on real scanned systems.
  Treat its output as a draft.
- Known failure seen locally: a whole-measure rest was dropped from a simple
  8-measure test score.
- Its old issue #250 shows multi-movement splitting (`score.mvt1.mxl`, …).
  `indentations=false` and a merge fallback address this.

## HOMR (scaffolded, not enabled)

- Free, open source, AGPL-3.0. Active project (liebharc/homr).
- Two-stage pipeline: segmentation + transformer symbol recognition.
- Designed for camera photos as well as PDFs; merges multiple images into one
  MusicXML file itself.
- Requires Python 3.11/3.12 + uv + ONNX model weights (several hundred MB on
  first run). No interactive correction editor.
- Its own internal benchmarks are strong, but they are self-reported and use
  its own tokeniser; no independent head-to-head against Audiveris was found.
- Decision from the user: include it only if it is clearly better on the
  actual test PDFs.

## Not viable for this plugin

- Sheetly: very accurate published benchmark, but an iOS app with no local
  desktop CLI that a MuseScore plugin could drive.
- MuseScore Studio's built-in "Convert PDF": cloud/account based — exactly the
  workflow this plugin is meant to replace.
- Commercial scanners (PhotoScore, SmartScore, ScanScore): require licences and
  are outside the "free service" goal.

## Comparison to run with the user's PDFs

For each sample, run quick conversion with Audiveris and HOMR, open both in
MuseScore, and compare: missing measures, wrong pitches/rhythms, lyric/text
retention, multi-page continuity, and time taken. Keep HOMR only where it wins
clearly, and expose it through the same auto-selector.
