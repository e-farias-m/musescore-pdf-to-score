# MuseScore.org plugin catalog submission

## Where to submit

1. Create an account at https://musescore.org/en/user/register (or log in).
2. Go to https://musescore.org/en/plugins
3. Click the blue **+ Add new plugin** link (only visible when logged in).
4. Fill in the fields below and upload the files listed at the end.

The catalog warns that plugins are unvetted; that is expected for a community
repository.

## Form fields

**Project title**

```
PDF to Score - offline PDF to MusicXML conversion
```

**Short project name** (alphanumeric and underscores only)

```
pdf_to_score
```

**Category**

```
Import
```

**API compatibility**

```
4.x
```

**Description** (paste into the description field)

```
Converts a sheet-music PDF into an editable MuseScore score without leaving
MuseScore. Nothing is uploaded: recognition runs locally with Audiveris and/or
HOMR.

Features:
- Plugins menu entries: Convert, Compare, Review & correct, Setup, Setup HOMR,
  Diagnostics.
- Auto engine selection: HOMR for scanned/image-heavy PDFs, Audiveris for clean
  engraved PDFs. Compare mode runs both and lets you pick the better result.
- Review mode opens Audiveris so you can correct OMR errors before the score
  is re-exported and opened in MuseScore.
- Guided one-click installer (macOS DMG or double-clickable command file).
- Conservative cleanup pass: fixes garbled titles, redundant clefs, duplicate
  empty measures and empty measures.

Requirements: MuseScore Studio 4.7+, macOS (arm64 or Intel). The DMG installer
offers to download the engines on first setup (Audiveris ~85 MB, HOMR larger).
After setup, conversion works offline.

OMR is not perfect: always proofread the result, especially on scans with
handwritten markings. This plugin is free, non-commercial and MIT licensed.
The OMR engines are separate AGPL-3.0 programs.

Source and releases: https://github.com/e-farias-m/musescore-pdf-to-score
```

**Installation instructions** (paste if there is an instructions field)

```
Download pdf-to-score-v0.1.4.zip from the GitHub releases page, unzip it, and
double-click "Install PDF to Score.command" (right-click > Open if macOS blocks
it). The installer copies the plugin, enables it in MuseScore, and offers to
install Audiveris and HOMR. Open MuseScore and use the Plugins menu.

There is also a DMG with a double-clickable installer app.

Manual install: copy the QML files to ~/Documents/MuseScore4/Plugins/ and the
helper to ~/Documents/MuseScore4/Plugins/PDFtoScore/bin/, then enable the
entries in Plugins > Manage Plugins.
```

## Files to upload

- ZIP: `/Users/farias/Documents/MuseScore PDF/docs/submission/pdf-to-score-v0.1.4.zip`
  (copy from `work/../../pdf-to-score-v0.1.4.zip` if needed; regenerate from
  `src/plugins/PDFtoScore` with the same command used for the GitHub release)
- Thumbnail: `/Users/farias/Documents/MuseScore PDF/docs/submission/thumbnail.png`

## After submission

Paste the resulting catalog URL back to me so I can add it to the README and
GitHub release notes.
