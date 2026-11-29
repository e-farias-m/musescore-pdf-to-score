import QtQuick 2.9
import QtQuick.Controls 2.2
import QtQuick.Layouts 1.3
import MuseScore 3.0

MuseScore {
    id: pluginRoot

    title:        "PDF to Score Setup HOMR"
    description:  "One-time local installation of the HOMR OMR engine for scans and photos."
    version:      "0.7"
    categoryCode: "color"
    pluginType:   "dialog"
    requiresScore: false

    implicitWidth: 520
    implicitHeight: 180
    width:  520
    height: 180

    property string launcher: toPath(Qt.resolvedUrl("PDFtoScore/run_setup_homr.sh"))
    property string buffer: ""

    function toPath(url) {
        var s = url.toString();
        if (s.indexOf("file://") === 0)
            s = s.substring(7);
        return decodeURIComponent(s);
    }

    function lastJson(text) {
        var lines = text.split("\n");
        for (var i = lines.length - 1; i >= 0; --i) {
            var s = lines[i].trim();
            if (s.charAt(0) !== "{")
                continue;
            try {
                return JSON.parse(s);
            } catch (e) {}
        }
        return null;
    }

    QProcess { id: setupProc }

    Timer {
        id: poll
        interval: 400
        repeat: true
        onTriggered: {
            var chunk = setupProc.readAllStandardOutput();
            if (chunk)
                pluginRoot.buffer += chunk;
            var info = lastJson(pluginRoot.buffer);
            if (!info)
                return;
            statusLabel.text = info.stage + " — " + info.progress + "%\n" + info.message;
            if (info.done)
                poll.stop();
        }
    }

    function main() {
        statusLabel.text = "Confirm the download in the dialog that appears…";
        setupProc.start(pluginRoot.launcher);
        poll.start();
    }

    Component.onCompleted: main()
    onRun: main()

    Rectangle {
        anchors.fill: parent
        color: (Qt.styleHints && Qt.styleHints.colorScheme === Qt.DarkColorScheme) ? "#202124" : "#ffffff"
    }
    Text {
        id: statusLabel
        anchors.fill: parent
        anchors.margins: 16
        wrapMode: Text.WordWrap
        color: (Qt.styleHints && Qt.styleHints.colorScheme === Qt.DarkColorScheme) ? "#f5f5f5" : "#111111"
        text: ""
    }
}
