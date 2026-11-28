#!/usr/bin/python3
"""Local helper for the MuseScore "PDF to Score" plugin.

The QML plugin is deliberately thin: it shows dialogs and calls this script.
Everything that touches the file system, external OMR engines, or the network
lives here so it can be tested from a terminal without running MuseScore.

Python 3.9 compatible (the macOS system Python).
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

APP_ID = "PDFtoScore"
HOME = Path.home()
DATA_DIR = HOME / "Library" / "Application Support" / APP_ID
ENGINES_DIR = DATA_DIR / "engines"
CACHE_DIR = DATA_DIR / "cache"
WORK_ROOT = HOME / "Library" / "Caches" / APP_ID
CONFIG_PATH = DATA_DIR / "config.json"

AUDIVERIS_VERSION = "5.11.0"
AUDIVERIS_ASSETS = {
    "arm64": (
        "Audiveris-5.11.0-macosx-arm64.dmg",
        "17491af8b6d40153b031dd1f0815e37213f0999ef23f10586af46706e59b2eb6",
    ),
    "x86_64": (
        "Audiveris-5.11.0-macosx-x86_64.dmg",
        "11794424c6f1698617836a77d2c5818c46405a3fe7388281c623c4e383fa33cb",
    ),
}

AUDIVERIS_APP = ENGINES_DIR / "Audiveris.app"
AUDIVERIS_CLI = AUDIVERIS_APP / "Contents" / "MacOS" / "Audiveris"

UV_VERSION = "0.13.10"
UV_ASSETS = {
    "arm64": (
        "uv-aarch64-apple-darwin.tar.gz",
        "e419bf07533bdbf48795fc793601c834dd79db57a8c49ce8e25cfe3a8639958d",
    ),
    "x86_64": (
        "uv-x86_64-apple-darwin.tar.gz",
        "153e03197588204c04fc4c81cc4bafbfa4280222a385e4ee36a87aeec0ae63b4",
    ),
}
HOMR_VENV = ENGINES_DIR / "homr-venv"
HOMR_CLI = HOMR_VENV / "bin" / "homr"
PREPROCESS_PY = Path(__file__).with_name("preprocess.py")
PREPROCESS_PYTHON = HOMR_VENV / "bin" / "python"

# Audiveris application constants (verified against the 5.11.0 jar).
CONSTANTS = [
    "-constant",
    "org.audiveris.omr.sheet.BookManager.useSeparateBookFolders=false",
    "-constant",
    "org.audiveris.omr.sheet.ProcessingSwitches.indentations=false",
]


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------


def ensure_dirs():
    for d in (DATA_DIR, ENGINES_DIR, CACHE_DIR, WORK_ROOT):
        d.mkdir(parents=True, exist_ok=True)


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default if default is not None else {}


def machine_arch():
    m = platform.machine().lower()
    if m in ("arm64", "aarch64"):
        return "arm64"
    return "x86_64"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, **kwargs):
    """Run a command, capture output, never raise for a non-zero exit."""
    kwargs.setdefault("stdout", subprocess.PIPE)
    kwargs.setdefault("stderr", subprocess.PIPE)
    kwargs.setdefault("text", True)
    try:
        return subprocess.run(cmd, **kwargs)
    except Exception as exc:  # noqa: BLE001 - report to caller
        class R:  # minimal stand-in
            returncode = -1
            stdout = ""
            stderr = str(exc)

        return R()


def progress(report_path, stage, pct, message, **extra):
    obj = {
        "ok": True,
        "done": False,
        "stage": stage,
        "progress": int(pct),
        "message": message,
    }
    obj.update(extra)
    write_json(report_path, obj)
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def finish(report_path, ok, message, **extra):
    obj = {
        "ok": bool(ok),
        "done": True,
        "stage": "done",
        "progress": 100 if ok else 0,
        "message": message,
    }
    obj.update(extra)
    write_json(report_path, obj)
    print(json.dumps(obj, ensure_ascii=False))
    return 0 if ok else 1


def clean_old_jobs(max_age_days=7):
    now = time.time()
    for child in WORK_ROOT.iterdir():
        try:
            if now - child.stat().st_mtime > max_age_days * 86400:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


def audiveris_version():
    if not AUDIVERIS_CLI.exists():
        return None
    r = run([str(AUDIVERIS_CLI), "-version"], timeout=60)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"Version:\s+([0-9.]+)", out)
    return m.group(1) if m else "unknown"


def cmd_status(args):
    ensure_dirs()
    info = {
        "ok": True,
        "done": True,
        "dataDir": str(DATA_DIR),
        "workRoot": str(WORK_ROOT),
        "arch": machine_arch(),
        "audiveris": {
            "installed": AUDIVERIS_CLI.exists(),
            "version": audiveris_version(),
            "cli": str(AUDIVERIS_CLI),
        },
        "homr": {"installed": HOMR_CLI.exists(), "version": "0.7.1" if HOMR_CLI.exists() else None},
    }
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# setup
# ---------------------------------------------------------------------------


def setup_audiveris(report_path):
    arch = machine_arch()
    if arch not in AUDIVERIS_ASSETS:
        return finish(report_path, False, "Unsupported Mac architecture: " + arch)

    filename, expected = AUDIVERIS_ASSETS[arch]
    url = "https://github.com/Audiveris/audiveris/releases/download/%s/%s" % (
        AUDIVERIS_VERSION,
        filename,
    )
    dmg = CACHE_DIR / filename
    mount = Path("/tmp/pdfscore-audiveris-mount")

    try:
        if not (AUDIVERIS_CLI.exists() and audiveris_version() == AUDIVERIS_VERSION):
            progress(report_path, "download", 5, "Downloading Audiveris %s (%s)…" % (AUDIVERIS_VERSION, arch))
            if not dmg.exists():
                r = run(
                    [
                        "/usr/bin/curl",
                        "-fL",
                        "--retry",
                        "2",
                        "-o",
                        str(dmg),
                        url,
                    ],
                    timeout=600,
                )
                if r.returncode != 0:
                    return finish(report_path, False, "Download failed: " + (r.stderr or "")[-1000:])

            progress(report_path, "verify", 35, "Verifying SHA-256 checksum…")
            actual = sha256(dmg)
            if actual.lower() != expected.lower():
                dmg.unlink(missing_ok=True)
                return finish(
                    report_path,
                    False,
                    "Checksum mismatch. Expected %s, got %s" % (expected, actual),
                )

            progress(report_path, "install", 55, "Extracting Audiveris (includes its own Java runtime)…")
            if mount.exists():
                run(["/usr/bin/hdiutil", "detach", str(mount), "-force"], timeout=60)
            mount.mkdir(parents=True, exist_ok=True)
            # The disk image carries an AGPL license prompt; answer it.
            r = run(
                ["/usr/bin/hdiutil", "attach", str(dmg), "-mountpoint", str(mount), "-nobrowse"],
                input="y\n" * 30,
                timeout=180,
            )
            src = mount / "Audiveris.app"
            if not src.exists():
                return finish(
                    report_path,
                    False,
                    "Could not mount disk image: " + (r.stderr or "")[-1000:],
                )

            target = ENGINES_DIR / "Audiveris.app"
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(src, target)
            run(["/usr/bin/hdiutil", "detach", str(mount), "-force"], timeout=60)
            dmg.unlink(missing_ok=True)
            os.chmod(AUDIVERIS_CLI, 0o755)

        progress(report_path, "check", 85, "Checking the installed engine…")
        version = audiveris_version()
        if not version:
            return finish(report_path, False, "Audiveris installed but could not be launched.")

        cfg = read_json(CONFIG_PATH, {})
        cfg["audiveris"] = {"installed": True, "version": version, "app": str(AUDIVERIS_APP)}
        write_json(CONFIG_PATH, cfg)
        return finish(
            report_path,
            True,
            "Audiveris %s is ready (bundled Java runtime, no separate Java install)." % version,
            version=version,
        )
    except Exception as exc:  # noqa: BLE001
        return finish(report_path, False, "Setup error: %s" % exc)


def setup_homr(report_path):
    arch = machine_arch()
    if arch not in UV_ASSETS:
        return finish(report_path, False, "Unsupported Mac architecture: " + arch)

    filename, expected = UV_ASSETS[arch]
    url = "https://github.com/astral-sh/uv/releases/download/%s/%s" % (UV_VERSION, filename)
    uv_archive = CACHE_DIR / filename
    uv_bin_dir = ENGINES_DIR / "uv"
    uv_bin = uv_bin_dir / "uv"

    try:
        if not HOMR_CLI.exists():
            progress(report_path, "download", 5, "Downloading uv (HOMR installer)…")
            if not uv_archive.exists():
                r = run(
                    ["/usr/bin/curl", "-fL", "--retry", "2", "-o", str(uv_archive), url],
                    timeout=600,
                )
                if r.returncode != 0:
                    return finish(report_path, False, "Download failed: " + (r.stderr or "")[-1000:])
            progress(report_path, "verify", 25, "Verifying SHA-256 checksum…")
            if sha256(uv_archive).lower() != expected.lower():
                uv_archive.unlink(missing_ok=True)
                return finish(report_path, False, "uv checksum mismatch")

            progress(report_path, "install", 40, "Installing uv, Python 3.12 and HOMR…")
            uv_bin_dir.mkdir(parents=True, exist_ok=True)
            r = run(
                ["/usr/bin/tar", "-xzf", str(uv_archive), "-C", str(uv_bin_dir), "--strip-components=1"],
                timeout=300,
            )
            if r.returncode != 0:
                return finish(report_path, False, "Could not extract uv")

            env = dict(os.environ)
            env["UV_PYTHON_INSTALL_DIR"] = str(ENGINES_DIR / "python")
            env["UV_CACHE_DIR"] = str(CACHE_DIR / "uv")

            for cmd in (
                [str(uv_bin), "python", "install", "3.12"],
                [str(uv_bin), "venv", str(HOMR_VENV), "--python", "3.12"],
                [str(uv_bin), "pip", "install", "--python", str(HOMR_VENV / "bin" / "python"),
                 "homr[cpu]"],
            ):
                r = run(cmd, timeout=1800, env=env)
                if r.returncode != 0:
                    return finish(report_path, False, "HOMR install failed: " + (r.stderr or "")[-1000:])

        if not HOMR_CLI.exists():
            return finish(report_path, False, "HOMR did not install correctly")

        cfg = read_json(CONFIG_PATH, {})
        cfg["homr"] = {"installed": True, "version": "0.7.1", "cli": str(HOMR_CLI)}
        write_json(CONFIG_PATH, cfg)
        return finish(report_path, True, "HOMR 0.7.1 is ready (local Python 3.12 environment).")
    except Exception as exc:  # noqa: BLE001
        return finish(report_path, False, "HOMR setup error: %s" % exc)


def cmd_setup(args):
    ensure_dirs()
    report = Path(args.report) if args.report else CACHE_DIR / "setup-status.json"
    if args.engine == "audiveris":
        return setup_audiveris(report)
    if args.engine == "homr":
        return setup_homr(report)
    return finish(report, False, "Unknown engine: " + str(args.engine))


# ---------------------------------------------------------------------------
# OMR helpers
# ---------------------------------------------------------------------------


def find_mxl(folder):
    out = []
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and p.suffix.lower() in (".mxl", ".musicxml", ".xml"):
            # Ignore internal Audiveris project XML files.
            if "sheet#" in p.name or p.name == "book.xml":
                continue
            out.append(p)
    return out


def run_audiveris_headless(pdf, out_dir, log_path, report_path, pct_start, pct_end):
    cmd = [
        str(AUDIVERIS_CLI),
        "-batch",
        "-transcribe",
        "-export",
    ] + CONSTANTS + [
        "-output",
        str(out_dir),
        str(pdf),
    ]
    progress(report_path, "recognize", pct_start, "Audiveris is reading the score…")
    r = run(cmd, timeout=7200)
    log_path.write_text((r.stdout or "") + "\n" + (r.stderr or ""), encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError("Audiveris failed (exit %s). See %s" % (r.returncode, log_path))
    return find_mxl(out_dir)


def run_preprocess(pdf, out_dir, report_path):
    """Render at 300 dpi, flatten background, deskew and crop. Returns images."""
    if not (PREPROCESS_PY.exists() and PREPROCESS_PYTHON.exists()):
        return []
    progress(report_path, "preprocess", 8, "Preparing a cleaned scan…")
    r = run(
        [str(PREPROCESS_PYTHON), str(PREPROCESS_PY), "--pdf", str(pdf), "--out-dir", str(out_dir)],
        timeout=1800,
    )
    try:
        info = json.loads((r.stdout or "").strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        info = {}
    return [Path(p) for p in info.get("images", [])] if info.get("ok") else []


def run_homr(pdf, out_dir, report_path, pct_start, pct_end):
    progress(report_path, "recognize", pct_start, "HOMR is reading the score…")
    r = run([str(HOMR_CLI), str(pdf)], cwd=str(out_dir), timeout=7200)
    (out_dir / "homr.log").write_text((r.stdout or "") + "\n" + (r.stderr or ""), encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError("HOMR failed (exit %s). See %s" % (r.returncode, out_dir / "homr.log"))
    return find_mxl(out_dir)


def open_audiveris_for_review(project, report_path):
    progress(report_path, "review", 45, "Audiveris is open. Correct the score, then quit Audiveris to continue…")
    r = run([str(AUDIVERIS_CLI), str(project)], timeout=86400)
    if r.returncode != 0:
        raise RuntimeError("Audiveris editor exited with code %s" % r.returncode)


def export_audiveris_project(project, out_dir):
    """Re-export MusicXML from a (possibly corrected) .omr project."""
    cmd = [str(AUDIVERIS_CLI), "-batch", "-export"] + CONSTANTS + [
        "-output",
        str(out_dir),
        str(project),
    ]
    r = run(cmd, timeout=1800)
    if r.returncode != 0:
        raise RuntimeError("Could not export corrected project: " + (r.stderr or "")[-1000:])
    return find_mxl(out_dir)


def choose_engine(pdf):
    """Prefer HOMR for scans/photos; keep Audiveris for clean engraved PDFs."""
    cfg = read_json(CONFIG_PATH, {})
    if not (cfg.get("homr", {}).get("installed") and HOMR_CLI.exists()):
        return "audiveris"

    try:
        data = Path(pdf).read_bytes()[:4_000_000]
        imagey = data.count(b"/Subtype /Image") + data.count(b"/DCTDecode")
        if imagey >= 2:
            return "homr"
    except OSError:
        pass
    return "audiveris"


def prepare_job(pdf, mode, engine):
    ensure_dirs()
    clean_old_jobs()
    src = Path(pdf)
    if not src.exists():
        raise RuntimeError("PDF not found: " + str(src))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    job = WORK_ROOT / ("%s-%s" % (re.sub(r"[^A-Za-z0-9_.-]", "_", src.stem), stamp))
    job.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, job / src.name)
    return job, job / src.name


def cmd_convert(args):
    report_path = Path(args.report) if args.report else CACHE_DIR / "convert-status.json"
    progress(report_path, "start", 1, "Preparing…")
    try:
        engine = args.engine
        if engine == "auto":
            engine = choose_engine(args.pdf)
        # Review-first mode needs Audiveris's correction editor.
        if args.mode == "review":
            engine = "audiveris"
        if engine == "homr" and not HOMR_CLI.exists():
            engine = "audiveris"

        job, pdf = prepare_job(args.pdf, args.mode, engine)
        (DATA_DIR / "latest_job.txt").write_text(str(job), encoding="utf-8")
        progress(report_path, "start", 2, "Preparing…", jobDir=str(job))
        out_dir = job / "out"
        out_dir.mkdir(exist_ok=True)
        log_path = job / "engine.log"
        parts = []

        if args.mode == "review":
            progress(report_path, "recognize", 8, "First recognition pass…", jobDir=str(job))
            parts = run_audiveris_headless(pdf, out_dir, log_path, report_path, 10, 40)
            if not parts:
                return finish(report_path, False, "Audiveris produced no MusicXML. See " + str(log_path))
            project = out_dir / (pdf.stem + ".omr")
            if not project.exists():
                projects = list(out_dir.glob("*.omr"))
                project = projects[0] if projects else None
            before = project.stat().st_mtime if project and project.exists() else 0
            if project:
                open_audiveris_for_review(project, report_path)
                progress(report_path, "reexport", 80, "Rebuilding MusicXML from your corrections…")
                after = project.stat().st_mtime
                if after > before + 1:
                    shutil.rmtree(out_dir / "corrected", ignore_errors=True)
                    corrected = out_dir / "corrected"
                    corrected.mkdir(exist_ok=True)
                    parts = export_audiveris_project(project, corrected)
        else:
            first_error = None
            try:
                if engine == "homr":
                    homr_pdf = out_dir / pdf.name
                    shutil.copy2(pdf, homr_pdf)
                    parts = run_homr(homr_pdf, out_dir, report_path, 10, 75)
                    log_path = out_dir / "homr.log"
                else:
                    parts = run_audiveris_headless(pdf, out_dir, log_path, report_path, 10, 75)
            except Exception as exc:  # noqa: BLE001
                first_error = str(exc)
            if not parts and not first_error:
                first_error = "first pass produced no MusicXML"
            if first_error and args.mode == "review":
                return finish(report_path, False, first_error + ". See " + str(log_path))

        # Fallback: if the first pass failed, retry on a cleaned scan.
        used_preprocess = False
        if not parts and args.mode != "review":
            progress(report_path, "retry", 20, "First pass produced nothing; trying a cleaned scan…")
            images = run_preprocess(pdf, job / "preprocessed", report_path)
            for img in images:
                try:
                    if engine == "homr":
                        parts.extend(run_homr(img, out_dir, report_path, 30, 70))
                    else:
                        parts.extend(run_audiveris_headless(img, out_dir, log_path, report_path, 30, 70))
                except Exception:  # noqa: BLE001
                    pass
            if parts:
                used_preprocess = True

        if not parts:
            return finish(report_path, False, "No MusicXML was produced. See " + str(log_path))

        copied = []
        target = job / "parts"
        target.mkdir(exist_ok=True)
        for i, p in enumerate(parts):
            dest = target / ("part%02d%s" % (i + 1, ".musicxml" if p.suffix != ".mxl" else ".mxl"))
            shutil.copy2(p, dest)
            copied.append(str(dest))
        copied = clean_parts(copied, pdf.stem)

        result = copied[0] if len(copied) == 1 else ""
        return finish(
            report_path,
            True,
            ("Recognition complete after cleaning the scan." if used_preprocess
             else "Recognition complete.") if len(copied) == 1
            else "Recognition produced %d parts%s." % (
                len(copied), " after cleaning the scan" if used_preprocess else ""),
            jobDir=str(job),
            engine=engine,
            result=result,
            parts=copied,
            needsMerge=len(copied) > 1,
            log=str(log_path),
        )
    except Exception as exc:  # noqa: BLE001
        if report_path:
            return finish(report_path, False, str(exc))
        print(json.dumps({"ok": False, "done": True, "message": str(exc)}))
        return 1


# ---------------------------------------------------------------------------
# MusicXML merge (used when Audiveris emits multiple "movements")
# ---------------------------------------------------------------------------


def read_musicxml(path):
    p = Path(path)
    if p.suffix.lower() == ".mxl":
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".xml")]
            if not names:
                raise RuntimeError("No XML inside " + str(p))
            return ET.fromstring(z.read(names[0]))
    return ET.parse(p).getroot()


def strip_first_measure_attributes(measure):
    """Avoid repeating clef/key/time when appending a new movement."""
    for child in list(measure):
        if child.tag in ("attributes", "direction", "sound"):
            measure.remove(child)


def merge_musicxml(parts, output):
    if not parts:
        raise RuntimeError("Nothing to merge")
    roots = [read_musicxml(p) for p in parts]
    base = roots[0]
    base_parts = base.findall("part")
    if not base_parts:
        raise RuntimeError("First MusicXML file has no parts")

    measure_no = 0
    for part_index, part in enumerate(base_parts):
        measures = part.findall("measure")
        for m in measures:
            measure_no += 1
            m.set("number", str(measure_no))

    for root in roots[1:]:
        incoming = root.findall("part")
        for idx, part in enumerate(incoming):
            target = base_parts[idx] if idx < len(base_parts) else base_parts[-1]
            for mi, measure in enumerate(part.findall("measure")):
                measure_no += 1
                measure.set("number", str(measure_no))
                if mi == 0:
                    strip_first_measure_attributes(measure)
                target.append(measure)

    tree = ET.ElementTree(base)
    Path(output).write_bytes(
        b'<?xml version="1.0" encoding="utf-8"?>\n'
        + ET.tostring(base, encoding="utf-8")
    )
    return str(output)


def musicxml_stats(part_files):
    measures = notes = rests = 0
    for p in part_files:
        try:
            root = read_musicxml(p)
        except Exception:  # noqa: BLE001
            continue
        measures += len(root.findall(".//measure"))
        all_notes = root.findall(".//note")
        notes += len([n for n in all_notes if n.find("pitch") is not None])
        rests += len([n for n in all_notes if n.find("rest") is not None])
    return {"measures": measures, "notes": notes, "rests": rests}


def choose_between_engines(results):
    """Ask the user which engine's draft to open, using a native dialog."""
    auto = os.environ.get("PDFSCORE_AUTO_CHOICE", "").lower()
    if auto in [r["engine"] for r in results]:
        return auto
    parts = []
    for r in results:
        s = r["stats"]
        parts.append("%s: %d notes, %d rests, %d measures" % (
            r["engine"].title(), s["notes"], s["rests"], s["measures"]))
    text = "Compare the two recognitions:\\n" + "\\n".join(parts) + "\\nWhich result should MuseScore open?"
    script = (
        'display dialog "%s" with title "PDF to Score" '
        'buttons {"Cancel", "Audiveris", "HOMR"} default button "HOMR"'
    ) % text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    r = run(["/usr/bin/osascript", "-e", script], timeout=300)
    match = re.search(r"button returned:([^,]+)", r.stdout or "")
    return match.group(1).strip() if match else ""


def cmd_compare(args):
    report_path = Path(args.report) if args.report else CACHE_DIR / "compare-status.json"
    progress(report_path, "start", 1, "Preparing comparison…")
    try:
        job, pdf = prepare_job(args.pdf, "quick", "compare")
        (DATA_DIR / "latest_job.txt").write_text(str(job), encoding="utf-8")
        results = []
        engines = ["audiveris"]
        if HOMR_CLI.exists():
            engines.append("homr")

        for index, engine in enumerate(engines):
            out_dir = job / ("out-" + engine)
            out_dir.mkdir(exist_ok=True)
            progress(report_path, "recognize", 5 + index * 40,
                     "Running %s…" % engine.title(), jobDir=str(job))
            try:
                if engine == "homr":
                    local = out_dir / pdf.name
                    shutil.copy2(pdf, local)
                    found = run_homr(local, out_dir, report_path, 10 + index * 40, 40 + index * 40)
                else:
                    found = run_audiveris_headless(pdf, out_dir, out_dir / "engine.log",
                                                   report_path, 10 + index * 40, 40 + index * 40)
            except Exception:  # noqa: BLE001
                found = []
            target = job / ("parts-" + engine)
            target.mkdir(exist_ok=True)
            copied = []
            for i, p in enumerate(found):
                dest = target / ("part%02d%s" % (i + 1, ".musicxml" if p.suffix != ".mxl" else ".mxl"))
                shutil.copy2(p, dest)
                copied.append(str(dest))
            results.append({"engine": engine, "parts": copied, "stats": musicxml_stats(copied)})

        if not any(r["parts"] for r in results):
            return finish(report_path, False, "Neither engine produced MusicXML.")

        progress(report_path, "choose", 90, "Waiting for your choice…")
        choice = choose_between_engines(results)
        chosen = next((r for r in results if r["engine"] == choice.lower()), None)
        if chosen is None:
            return finish(report_path, False, "No engine selected")

        final = job / "parts"
        if final.exists():
            shutil.rmtree(final)
        shutil.copytree(job / ("parts-" + chosen["engine"]), final)
        parts = [str(p) for p in sorted(final.iterdir())]
        parts = clean_parts(parts, Path(args.pdf).stem)
        return finish(
            report_path, True,
            "Using %s: %d notes, %d rests." % (
                chosen["engine"].title(), chosen["stats"]["notes"], chosen["stats"]["rests"]),
            jobDir=str(job), engine=chosen["engine"],
            result=parts[0] if len(parts) == 1 else "",
            parts=parts, needsMerge=len(parts) > 1,
            alternatives=[{"engine": r["engine"], **r["stats"]} for r in results],
        )
    except Exception as exc:  # noqa: BLE001
        return finish(report_path, False, str(exc))


def cmd_merge(args):
    report_path = Path(args.report) if args.report else CACHE_DIR / "merge-status.json"
    try:
        job = Path(args.job_dir)
        parts = [p for p in args.parts.split(",") if p]
        if args.all_parts:
            parts = [str(p) for p in find_mxl(job / "parts")]
        if not parts:
            return finish(report_path, False, "No parts to merge")
        output = job / "merged.musicxml"
        merge_musicxml(parts, output)
        cleaned = clean_parts([str(output)], job.name.split("-")[0])[0]
        return finish(report_path, True, "Merged %d parts." % len(parts), result=cleaned)
    except Exception as exc:  # noqa: BLE001
        return finish(report_path, False, "Merge failed: %s" % exc)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def cmd_diagnose(args):
    lines = []
    lines.append("PDF to Score diagnostics")
    lines.append("arch: " + machine_arch())
    lines.append("helper: " + str(Path(__file__).resolve()))
    lines.append("dataDir: " + str(DATA_DIR))
    lines.append("workRoot: " + str(WORK_ROOT))
    lines.append("audiverisInstalled: " + str(AUDIVERIS_CLI.exists()))
    lines.append("audiverisVersion: " + str(audiveris_version()))
    lines.append("python: " + sys.version.split()[0])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote " + str(out))
    return 0


def cmd_writefile(args):
    try:
        p = Path(args.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(args.text, encoding="utf-8")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(str(exc))
        return 1


def measure_signature(measure):
    """Content-only signature used to spot obviously duplicated measures."""
    forbidden = ("barline", "harmony", "lyrics", "sound")
    for child in measure:
        if child.tag in forbidden:
            return None
    events = []
    for note in measure.findall("note"):
        pitch = note.find("pitch")
        if pitch is not None:
            events.append(("n", pitch.findtext("step"), pitch.findtext("alter"),
                           pitch.findtext("octave"), note.findtext("duration"),
                           note.findtext("type")))
        else:
            events.append(("r", note.findtext("duration"), note.findtext("type")))
    return tuple(events)


def clean_musicxml(root, title_hint):
    """Apply conservative fixes to an OMR MusicXML tree."""
    title_hint = re.sub(r"[_-]+", " ", title_hint).strip()

    if title_hint:
        for tag in ("work-title", "movement-title"):
            el = root.find(tag)
            if el is None:
                el = ET.Element(tag)
                root.insert(0, el)
            el.text = title_hint

        credits = root.findall("credit")
        # The largest top credit is almost always the title in OMR output.
        title_credit = None
        biggest = -1
        for credit in credits:
            for words in credit.findall("credit-words"):
                try:
                    size = float(words.get("font-size") or 0)
                except ValueError:
                    size = 0
                if size > biggest:
                    biggest = size
                    title_credit = credit
        if (title_credit is None and credits):
            title_credit = credits[0]
        for credit in credits:
            words = credit.findall("credit-words")
            text = " ".join((w.text or "") for w in words).strip()
            spaced_letters = len(re.findall(r"(?:^|\s)[A-Za-z](?=\s|$)", text))
            if credit is not title_credit and spaced_letters >= 4:
                root.remove(credit)  # garbled OCR of a subtitle
                continue
            if (credit.get("type") or "").lower() in ("title", "movement_title") or credit is title_credit:
                for w in words:
                    w.text = title_hint

    divisions = 1
    beats, beat_type = 4, 4
    for part in root.findall("part"):
        last_clef = None
        measures = part.findall("measure")
        for index, measure in enumerate(measures):
            attrs = measure.find("attributes")
            if attrs is not None:
                d = attrs.findtext("divisions")
                if d:
                    divisions = int(float(d))
                time_el = attrs.find("time")
                if time_el is not None:
                    try:
                        beats = int(time_el.findtext("beats"))
                        beat_type = int(time_el.findtext("beat-type"))
                    except (TypeError, ValueError):
                        pass
                clefs = attrs.findall("clef")
                kept = []
                for clef in clefs:
                    sig = (clef.findtext("sign"), clef.findtext("line"))
                    if sig == last_clef:
                        continue
                    kept.append(clef)
                    last_clef = sig
                for clef in clefs:
                    if clef not in kept:
                        attrs.remove(clef)
                if not list(attrs):
                    measure.remove(attrs)

            # Fill measures that the OMR engine left completely empty.
            if not measure.findall("note"):
                total = max(1, int(round(divisions * beats * 4.0 / beat_type)))
                note = ET.SubElement(measure, "note")
                ET.SubElement(note, "rest")
                ET.SubElement(note, "duration").text = str(total)
                if total == divisions * 4:
                    ET.SubElement(note, "type").text = "whole"

        # Remove runs of 3+ identical consecutive measures (a common OMR
        # artifact), but keep genuine repeated figures of 1 or 2 measures.
        # Find maximal identical runs directly.
        to_remove = []
        i = 0
        while i < len(measures):
            sig = measure_signature(measures[i])
            j = i + 1
            if sig is not None:
                while j < len(measures) and measure_signature(measures[j]) == sig:
                    j += 1
            if sig is not None and j - i >= 3:
                to_remove.extend(measures[i + 1:j])
            i = max(j, i + 1)
        for measure in to_remove:
            part.remove(measure)

        for number, measure in enumerate(part.findall("measure"), 1):
            measure.set("number", str(number))
    return root


def clean_parts(parts, title_hint):
    """Write cleaned copies and return their paths."""
    result = []
    for index, path in enumerate(parts):
        p = Path(path)
        try:
            root = read_musicxml(p)
            clean_musicxml(root, title_hint)
            out = p.with_name("part%02d_cleaned.musicxml" % (index + 1))
            out.write_bytes(
                b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
            )
            result.append(str(out))
        except Exception:  # noqa: BLE001
            result.append(str(p))
    return result


def cmd_readfile(args):
    try:
        print(Path(args.path).read_text(encoding="utf-8"), end="")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(str(exc))
        return 1


def main():
    parser = argparse.ArgumentParser(description="PDF to Score helper")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("status")
    p.add_argument("--report")

    p = sub.add_parser("setup")
    p.add_argument("--engine", default="audiveris")
    p.add_argument("--report")

    p = sub.add_parser("convert")
    p.add_argument("--pdf", required=True)
    p.add_argument("--mode", choices=["quick", "review"], default="quick")
    p.add_argument("--engine", default="auto")
    p.add_argument("--report")

    p = sub.add_parser("compare")
    p.add_argument("--pdf", required=True)
    p.add_argument("--report")

    p = sub.add_parser("merge")
    p.add_argument("--job-dir", required=True)
    p.add_argument("--parts", default="")
    p.add_argument("--all-parts", action="store_true")
    p.add_argument("--report")

    p = sub.add_parser("diagnose")
    p.add_argument("--out", required=True)

    p = sub.add_parser("writefile")
    p.add_argument("--path", required=True)
    p.add_argument("--text", default="")

    p = sub.add_parser("readfile")
    p.add_argument("--path", required=True)

    args = parser.parse_args()
    if args.command == "status":
        return cmd_status(args)
    if args.command == "setup":
        return cmd_setup(args)
    if args.command == "convert":
        return cmd_convert(args)
    if args.command == "compare":
        return cmd_compare(args)
    if args.command == "merge":
        return cmd_merge(args)
    if args.command == "diagnose":
        return cmd_diagnose(args)
    if args.command == "writefile":
        return cmd_writefile(args)
    if args.command == "readfile":
        return cmd_readfile(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
