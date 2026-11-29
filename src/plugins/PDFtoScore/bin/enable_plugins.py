#!/usr/bin/python3
"""Enable the PDF to Score plugins in MuseScore's legacy plugin config.

Run while MuseScore is closed. Safe to run repeatedly.
"""

import json
import sys
from pathlib import Path

QML_FILES = [
    "pdfscore.qml",
    "pdfscore_compare.qml",
    "pdfscore_review.qml",
    "pdfscore_setup.qml",
    "pdfscore_setup_homr.qml",
    "pdfscore_diagnostics.qml",
]

CONFIG = (Path.home() / "Library" / "Application Support" / "MuseScore"
          / "MuseScore4" / "extensions" / "config.json")


def main():
    try:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(CONFIG.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            data = []
        if not isinstance(data, list):
            data = []

        # Drop stale entries from earlier layouts (modern extension and subfolder).
        stale = ("pdfscore", "pdftoscore", "/setup.qml", "/diagnostics.qml")
        data = [e for e in data if not (
            isinstance(e, dict) and any(s in e.get("uri", "") for s in stale)
        )]

        for name in QML_FILES:
            uri = "musescore://extensions/v1/" + name.lower()
            entry = next((e for e in data if isinstance(e, dict) and e.get("uri") == uri), None)
            if entry is None:
                entry = {"actions": [], "uri": uri}
                data.append(entry)
            action = next((a for a in entry.get("actions", [])
                           if isinstance(a, dict) and a.get("code") == "main"), None)
            if action is None:
                entry.setdefault("actions", []).append({"code": "main", "exec_point": "manually"})
            else:
                action["exec_point"] = "manually"

        CONFIG.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Enabled %d PDF to Score plugins in %s" % (len(QML_FILES), CONFIG))
        return 0
    except Exception as exc:  # noqa: BLE001
        print("Could not enable plugins: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
