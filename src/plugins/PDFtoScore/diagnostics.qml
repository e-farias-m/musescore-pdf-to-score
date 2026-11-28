import QtQuick 2.9
import QtQuick.Controls 2.2
import QtQuick.Layouts 1.3
import Muse.Ui
import MuseScore 3.0

MuseScore {
    id: pluginRoot

    title:        "PDF to Score Diagnostics"
    description:  "Writes a short environment report for the PDF to Score plugin."
    version:      "0.4"
    categoryCode: "color"
    pluginType:   "dialog"
    requiresScore: false

    width:  300
    height: 90

    property string launcher: toPath(Qt.resolvedUrl("PDFtoScore/run_diag.sh"))

    function toPath(url) {
        var s = url.toString();
        if (s.indexOf("file://") === 0)
            s = s.substring(7);
        return decodeURIComponent(s);
    }

    QProcess { id: diagProc }

    onRun: {
        diagProc.start(launcher);
    }

    Text {
        anchors.centerIn: parent
        color: ui.theme.fontPrimaryColor
        text: "Writing diagnostics report…"
    }
}
