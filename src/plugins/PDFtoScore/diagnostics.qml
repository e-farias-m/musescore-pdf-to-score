import QtQuick 2.9
import QtQuick.Controls 2.2
import QtQuick.Layouts 1.3
import MuseScore 3.0

MuseScore {
    id: pluginRoot

    title:        "PDF to Score Diagnostics"
    description:  "Writes a short environment report for the PDF to Score plugin."
    version:      "0.4"
    categoryCode: "color"
    pluginType:   "dialog"
    requiresScore: false

    implicitWidth: 300
    implicitHeight: 90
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

    function main() {
        console.log("PDFSCORE DIAG main() called, launcher=" + launcher);
        diagProc.start(launcher);
    }

    Component.onCompleted: { console.log("PDFSCORE DIAG completed"); main(); }

    onRun: main()

    Rectangle {
        anchors.fill: parent
        color: (Qt.styleHints && Qt.styleHints.colorScheme === Qt.DarkColorScheme) ? "#202124" : "#ffffff"
    }
    Text {
        anchors.centerIn: parent
        color: (Qt.styleHints && Qt.styleHints.colorScheme === Qt.DarkColorScheme) ? "#f5f5f5" : "#111111"
        text: "Writing diagnostics report…"
    }
}
