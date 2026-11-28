# Architecture (as implemented)

## MuseScore 4.7 constraints found by testing

1. QML plugins must be **directly in the Plugins folder**. A QML file inside a
   subfolder is listed in Plugin Manager but gets no Plugins-menu entry.
2. `QProcess.start()` takes **one string: the program path**. Arguments are
   ignored. Launcher scripts with no arguments are used instead.
3. Local `XMLHttpRequest` reads are disabled, and `FileIO` was not usable.
   Progress is read from `QProcess.readAllStandardOutput()`.
4. `MuseScore.openScore()` does not exist; `MuseScore.readScore(path)` works.
5. With QML files at the Plugins root, `categoryCode: "color"` (no
   `menuPath`) produced working menu entries. Adding `menuPath` alongside it
   made entries disappear.

## Flow

```
Plugins menu (QML at Plugins root)
  └─ QProcess.start(<launcher script, no args>)
       ├─ osascript dialogs: confirm / choose PDF / merge choice
       └─ python3 PDFtoScore/bin/pdfscore_helper.py <command> --report ...
            ├─ setup audiveris / homr: curl + SHA-256 + hdiutil/uv
            ├─ convert: Audiveris or HOMR
            ├─ merge: combine split MusicXML "movements"
            └─ diagnose: environment report
  QML Timer polls process stdout (JSON) -> readScore(final path)
```

## Engine selection

`choose_engine()` returns HOMR for image-heavy PDFs (embedded `/Image` or
`/DCTDecode` streams) when HOMR is installed; otherwise Audiveris. Review mode
always uses Audiveris because it has the correction editor.

Audiveris command:

```
Audiveris -batch -transcribe -export \
  -constant org.audiveris.omr.sheet.BookManager.useSeparateBookFolders=false \
  -constant org.audiveris.omr.sheet.ProcessingSwitches.indentations=false \
  -output <job>/out <copy of PDF>
```

HOMR runs as `<venv>/bin/homr <copy of PDF>` inside the job output folder;
per-page outputs are merged with the helper's MusicXML merger.

`preprocess.py` (run with the HOMR venv Python) renders pages at 300 DPI,
flattens illumination with Gaussian blur division, deskews via Hough lines,
and crops margins. It is only used as a **fallback when the first pass fails**,
because comparison on your samples showed it can slightly reduce quality on
scans that were already recognized.

## Cleanup pass

`clean_parts()` runs on all converted/merged results before opening. It fixes
titles from the PDF filename (largest credit, garbled spaced-letter credits),
drops clef changes identical to the previous one, fills empty measures with
rests, and removes runs of 3+ identical note-free measures. It is deliberately
conservative so genuine repeats and real clef changes survive.

## Compare mode

`compare --pdf` runs Audiveris and HOMR in separate job folders, computes
note/rest/measure counts for each result, then asks (native dialog) which one
to open. The chosen parts are copied into the normal job folder so the merge
path works unchanged. `PDFSCORE_AUTO_CHOICE` can bypass the dialog for testing.

## Review-first mode

1. Headless pass creates `<job>/out/<name>.omr` and a draft `.mxl`.
2. Audiveris GUI opens the `.omr`; the helper waits for it to close.
3. If the `.omr` changed, it re-exports MusicXML from the corrections.
4. QML opens the final file with `readScore()`.

## File layout

- `~/Documents/MuseScore4/Plugins/pdfscore*.qml`
- `~/Documents/MuseScore4/Plugins/PDFtoScore/bin/pdfscore_helper.py`
- `~/Documents/MuseScore4/Plugins/PDFtoScore/run_*.sh`
- `~/Library/Application Support/PDFtoScore/` — engines, config, status JSON
- `~/Library/Caches/PDFtoScore/` — temporary jobs, 7-day cleanup

## Remaining work

- Further accuracy tuning (preprocessing: deskew/background removal for scans).
- Verify all menu entries after a fresh install with HOMR not yet installed.
