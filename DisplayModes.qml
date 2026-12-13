import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "sumoward.display-modes"

  readonly property string program: decodeURIComponent(
    Qt.resolvedUrl("omarchy-display-modes").toString().replace(/^file:\/\//, "")
  )
  readonly property string stateDir: (
    Quickshell.env("XDG_STATE_HOME") || (Quickshell.env("HOME") + "/.local/state")
  ) + "/omarchy/display-modes"
  readonly property string statePath: stateDir + "/state.json"
  readonly property string triggerPath: stateDir + "/overlay-trigger"

  property var status: null
  property bool overlayOpen: false
  property bool triggerInitialized: false
  property bool refreshPending: false
  property bool error: false

  readonly property bool canSwap: status !== null && status.canSwap === true
  readonly property string swapPairLabel: {
    if (!canSwap || !status.swapPair || status.swapPair.length < 2)
      return "Requires 2+ active monitors"
    return "Swap workspaces: " + status.swapPair[0] + " ↔ " + status.swapPair[1]
  }

  implicitWidth: rowLayout.implicitWidth
  implicitHeight: rowLayout.implicitHeight

  function refresh() {
    if (statusProcess.running) {
      refreshPending = true
      return
    }
    statusProcess.running = true
  }

  function runAction(args) {
    if (actionProcess.running) return
    actionProcess.command = [root.program].concat(args)
    actionProcess.running = true
  }

  function toggleOverlay() {
    overlayOpen = !overlayOpen
    if (overlayOpen) refresh()
  }

  Component.onCompleted: refresh()

  FileView {
    id: stateWatcher
    path: root.status === null ? "" : root.statePath
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.refresh()
  }

  FileView {
    id: triggerWatcher
    path: root.triggerPath
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: {
      if (!root.triggerInitialized) {
        root.triggerInitialized = true
        return
      }
      root.toggleOverlay()
    }
  }

  Timer {
    interval: 5000
    repeat: true
    running: root.overlayOpen
    onTriggered: root.refresh()
  }

  Process {
    id: statusProcess
    command: [root.program, "status", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        var trimmed = text.trim()
        if (!trimmed) return
        try {
          root.status = JSON.parse(trimmed)
          root.error = false
        } catch (err) {
          root.error = true
        }
      }
    }
    onExited: function(exitCode) {
      if (exitCode !== 0) root.error = true
      if (root.refreshPending) {
        root.refreshPending = false
        Qt.callLater(root.refresh)
      }
    }
  }

  Process {
    id: actionProcess
    onExited: function(exitCode) {
      root.error = exitCode !== 0
      root.refresh()
    }
  }

  RowLayout {
    id: rowLayout
    anchors.fill: parent
    spacing: Commons.Theme ? Commons.Theme.spacingSmall : 4

    WidgetButton {
      id: modeButton
      bar: root.bar
      text: {
        if (root.error || !root.status) return "Displays"
        return root.status.text || root.status.shortLabel || "Displays"
      }
      fixedHeight: vertical ? labelWidth + 16 : -1
      textRotation: vertical ? 90 : 0
      tooltipText: root.error
        ? "Display Modes could not query Hyprland. Run omarchy-display-modes status in a terminal."
        : root.status ? root.status.tooltip : "Display Modes is loading"
      onPressed: function(mouseButton) {
        if (mouseButton === Qt.RightButton) {
          if (root.canSwap) root.runAction(["swap"])
        } else if (mouseButton === Qt.MiddleButton) {
          root.runAction(["cycle"])
        } else {
          root.toggleOverlay()
        }
      }
    }

    WidgetButton {
      id: swapButton
      bar: root.bar
      text: "⇄"
      dimmed: !root.canSwap
      tooltipText: root.swapPairLabel
      onPressed: function(mouseButton) {
        if (mouseButton === Qt.LeftButton && root.canSwap) {
          root.runAction(["swap"])
        }
      }
    }
  }

  DisplayModesOverlay {
    id: overlay
    shown: root.overlayOpen
    status: root.status
    onModeSelected: function(modeId) {
      root.overlayOpen = false
      root.runAction(["set", modeId])
    }
    onSwapRequested: {
      root.overlayOpen = false
      root.runAction(["swap"])
    }
    onCloseRequested: {
      root.overlayOpen = false
    }
  }
}
