# PDF to Score — MuseScore plugin (working prototype)

A free, offline, Plugins-menu workflow that turns a sheet-music PDF into an
editable MuseScore score. No website, no account, no upload, no payment.

Repository: https://github.com/e-farias-m/musescore-pdf-to-score

## Status

Verified on **macOS arm64 / MuseScore Studio 4.7.7**: conversion runs locally
and the resulting score opens in MuseScore. Both engines are installed and
available:

- **Audiveris 5.11.0** — has a correction editor; used by the Review entry.
- **HOMR 0.7.1** — better on scans/photos; auto-selected for image-heavy PDFs.

On your three sample trumpet parts, Audiveris failed outright on one page and
produced weak results on the others; HOMR produced a usable draft on all three
(though still needing correction).

### Plugins-menu entries

- **PDF to Score Convert** — asks for a PDF, picks an engine automatically,
  converts, and opens the result in MuseScore.
- **PDF to Score Review** — uses Audiveris so you can correct the OMR result
  before the score is re-exported and opened.
- **PDF to Score Compare** — runs *both* engines on the same PDF, shows their
  note/rest/measure counts, and opens the result you choose.
- **PDF to Score Setup** — one-time, confirm-first install of Audiveris
  (about 85 MB, SHA-256 verified; bundles its own Java runtime).
- **PDF to Score Setup HOMR** — one-time, confirm-first install of HOMR
  (uv, Python 3.12, ONNX models; potentially several hundred MB).
- **PDF to Score Diagnostics** — writes a short environment report to
  `plugin-diagnostics.txt` in this folder.

If the engine splits a score into several "movements", a native dialog asks
whether to merge them into one score or open the first part.

## Install / update (easy way)

Download `pdf-to-score.dmg` from the GitHub release, open it, and
**double-click "Install PDF to Score.app"**. If macOS blocks it, right-click the
app and choose Open.

Alternatively, download `Install PDF to Score.command` from the release (or
from `src/plugins/PDFtoScore/Install.command` in this repo), place it in your
Downloads folder, and double-click it.

The installer will:

1. check that MuseScore Studio 4.7+ is installed and ask you to quit it if it's
   running;
2. copy the plugin into your MuseScore Plugins folder;
3. enable the menu entries automatically (no Plugin Manager step);
4. ask, once each, whether to install Audiveris and HOMR, then download and
   verify them;
5. tell you when it's done — just open MuseScore. The entries appear even when
   no score is open.

A log is written to `~/Documents/MuseScore4/Plugins/PDFtoScore/install-log.txt`.

### Manual install

```bash
bash "src/plugins/PDFtoScore/install.sh"
```

Then enable the entries in Plugins → Manage Plugins and run the two Setup menu
items.

To rebuild the DMG yourself: `bash src/plugins/PDFtoScore/build_dmg.sh`.


MuseScore 4.7 only exposes QML files placed directly in
`~/Documents/MuseScore4/Plugins/`, so the script installs the `pdfscore*.qml`
files there. The Python helper and launcher scripts live in
`~/Documents/MuseScore4/Plugins/PDFtoScore/`.

Then enable the entries in **Plugins → Manage Plugins…**. A restart may be
needed after a fresh install.

## How it works

MuseScore 4.7's plugin `QProcess.start()` accepts only a program path, not
arguments, so each plugin starts a small no-argument shell script. Those
scripts use native macOS dialogs for confirmation, PDF selection and the
merge choice, then call the Python helper. The QML reads progress from process
stdout and finally opens the result with `MuseScore.readScore(path)`.

## Preprocessing

If the first recognition pass produces nothing (as happened with Audiveris on
one of your scanned pages), the helper automatically retries on a cleaned
image: 300 DPI grayscale, flattened background, deskew and crop. This is a
fallback only — conversions that already succeed are not altered, since
testing showed preprocessing can slightly hurt good scans. It requires the
HOMR environment (for its image libraries).

## Data locations

- Engine and config: `~/Library/Application Support/PDFtoScore/`
- Temporary conversion jobs: `~/Library/Caches/PDFtoScore/` (7-day cleanup)
- QML and launchers: `~/Documents/MuseScore4/Plugins/`

## Cleanup pass

Before a result is opened, a conservative post-processing pass:
- replaces garbled OCR titles with the PDF's filename, and removes spaced-letter
  OCR junk while keeping the composer credit;
- removes redundant clef changes (same clef repeated);
- collapses runs of three or more identical, note-free measures (a common OMR
  artifact) — genuine one- and two-measure repeats are preserved;
- fills completely empty measures with a whole-measure rest.

On the Sleigh Ride sample this reduced 83 measures to 76 without removing any
notes, and fixed the title from "RIDE *LEIGH" to "Sleigh Ride Trumpet 2".

## Dialog appearance

All status text uses MuseScore's own `ui.theme.fontPrimaryColor`, so it stays
readable in light, dark and high-contrast themes.

## Honest limitations

OMR is never perfect. On your marked-up orchestral scans both engines still
produce drafts with wrong notes, extra rests and occasional wrong staves.
Use **Review** when accuracy matters; treat quick conversion as a starting
point, not a finished score. Clean, flat, unmarked scores work best.

## Licensing

No monetisation. Audiveris and HOMR are separate AGPL-3.0 programs; their
licences are unchanged by this plugin.

See `docs/ARCHITECTURE.md` and `docs/ENGINES.md` for design details.
