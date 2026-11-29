import QtQuick 2.9
import QtQuick.Controls 2.2
import QtQuick.Layouts 1.3
import MuseScore 3.0

MuseScore {
    id: pluginRoot

    title:        "PDF to Score Convert"
    description:  "Convert a sheet-music PDF into an editable MuseScore score, locally and offline."
    version:      "0.6"
    categoryCode: "color"
    pluginType:   "dialog"
    requiresScore: false

    implicitWidth: 520
    implicitHeight: 180
    width:  520
    height: 180

    property string launcher: toPath(Qt.resolvedUrl("PDFtoScore/run_convert_quick.sh"))
    property string mergeLauncher: toPath(Qt.resolvedUrl("PDFtoScore/run_merge.sh"))
    property string buffer: ""
    property string stage: "convert"
    property var parts: []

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

    function openScore(path) {
        var problems = "";
        if (typeof MuseScore.readScore === "function") {
            try {
                MuseScore.readScore(path);
                statusLabel.text = "Score ready — opening " + path;
                return;
            } catch (e) { problems += "readScore: " + e + "; "; }
        }
        if (typeof MuseScore.openScore === "function") {
            try {
                MuseScore.openScore(path);
                statusLabel.text = "Score ready — opening " + path;
                return;
            } catch (e) { problems += "openScore: " + e + "; "; }
        }
        if (typeof api !== "undefined" && api.engraving) {
            if (typeof api.engraving.readScore === "function") {
                try {
                    api.engraving.readScore(path);
                    statusLabel.text = "Score ready — opening " + path;
                    return;
                } catch (e) { problems += "api.readScore: " + e + "; "; }
            }
        }
        statusLabel.text = "Could not open score. " + problems + "Result: " + path;
    }

    QProcess { id: workProc }

    Timer {
        id: poll
        interval: 500
        repeat: true
        onTriggered: pluginRoot.check()
    }

    Timer {
        id: closeTimer
        interval: 400
        repeat: false
        onTriggered: Qt.quit()
    }

    function check() {
        var chunk = workProc.readAllStandardOutput();
        if (chunk)
            buffer += chunk;
        var info = lastJson(buffer);
        if (!info)
            return;

        statusLabel.text = info.stage + " — " + info.progress + "%\n" + info.message;
        if (!info.done)
            return;

        poll.stop();
        if (stage === "convert") {
            if (!info.ok) {
                statusLabel.text = "Conversion failed: " + info.message;
                return;
            }
            parts = info.parts || [];
            if (info.needsMerge && parts.length > 1) {
                // Auto-merge: the user asked to be consulted, so show parts
                // and merge in a second pass via the native dialog.
                statusLabel.text = "Found " + parts.length + " movements — merging into one score…";
                stage = "merging";
                buffer = "";
                workProc.start(pluginRoot.mergeLauncher);
                poll.start();
                return;
            }
            openScore(info.result);
            return;
        }

        if (stage === "merging") {
            if (info.ok)
                openScore(info.result);
            else
                statusLabel.text = "Merge failed: " + info.message;
        }
    }

    function main() {
        statusLabel.text = "Choose a PDF in the dialog that appears…";
        workProc.start(pluginRoot.launcher);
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
