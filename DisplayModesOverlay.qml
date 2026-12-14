import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.Commons as Commons

PanelWindow {
  id: overlayWindow

  property bool shown: false
  property var status: null
  property int selectedIndex: 0

  signal modeSelected(string modeId)
  signal swapRequested()
  signal closeRequested()

  readonly property var modesList: status && status.modes ? status.modes : []
  readonly property bool canSwap: status !== null && status.canSwap === true
  readonly property string swapLabel: {
    if (!canSwap || !status.swapPair || status.swapPair.length < 2)
      return "Requires 2+ active monitors"
    return status.swapPair[0] + " ↔ " + status.swapPair[1]
  }
  readonly property int monitorCount: status && status.monitors ? status.monitors.length : 0

  visible: shown
  color: "transparent"
  WlrLayershell.layer: WlrLayer.Overlay
  WlrLayershell.keyboardFocus: shown ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
  WlrLayershell.namespace: "omarchy-display-modes"

  anchors {
    top: true
    bottom: true
    left: true
    right: true
  }

  function syncSelectionToActive() {
    for (var i = 0; i < modesList.length; i++) {
      if (modesList[i].active) {
        selectedIndex = i
        return
      }
    }
    for (var j = 0; j < modesList.length; j++) {
      if (modesList[j].available) {
        selectedIndex = j
        return
      }
    }
    selectedIndex = 0
  }

  function moveSelection(delta) {
    var count = modesList.length
    if (count === 0) return
    for (var step = 1; step <= count; step++) {
      var candidate = (selectedIndex + delta * step + count * 4) % count
      if (modesList[candidate].available) {
        selectedIndex = candidate
        return
      }
    }
  }

  function activateIndex(idx) {
    if (idx < 0 || idx >= modesList.length) return
    var item = modesList[idx]
    if (!item || !item.available) return
    modeSelected(item.id)
  }

  onShownChanged: {
    if (shown) {
      syncSelectionToActive()
      keyScope.forceActiveFocus()
    }
  }

  onStatusChanged: {
    if (shown) syncSelectionToActive()
  }

  MouseArea {
    anchors.fill: parent
    onClicked: overlayWindow.closeRequested()
  }

  Item {
    id: keyScope
    anchors.fill: parent
    focus: overlayWindow.shown

    Keys.onEscapePressed: overlayWindow.closeRequested()
    Keys.onUpPressed: overlayWindow.moveSelection(-1)
    Keys.onLeftPressed: overlayWindow.moveSelection(-1)
    Keys.onDownPressed: overlayWindow.moveSelection(1)
    Keys.onRightPressed: overlayWindow.moveSelection(1)
    Keys.onTabPressed: overlayWindow.moveSelection(1)
    Keys.onReturnPressed: overlayWindow.activateIndex(overlayWindow.selectedIndex)
    Keys.onEnterPressed: overlayWindow.activateIndex(overlayWindow.selectedIndex)
    Keys.onSpacePressed: overlayWindow.activateIndex(overlayWindow.selectedIndex)

    Keys.onPressed: function(event) {
      if (event.key === Qt.Key_P) {
        overlayWindow.moveSelection(1)
        event.accepted = true
      } else if (event.key === Qt.Key_S) {
        if (overlayWindow.canSwap) overlayWindow.swapRequested()
        event.accepted = true
      } else if (event.key === Qt.Key_1) {
        overlayWindow.activateIndex(0)
        event.accepted = true
      } else if (event.key === Qt.Key_2) {
        overlayWindow.activateIndex(1)
        event.accepted = true
      } else if (event.key === Qt.Key_3) {
        overlayWindow.activateIndex(2)
        event.accepted = true
      } else if (event.key === Qt.Key_4) {
        overlayWindow.activateIndex(3)
        event.accepted = true
      }
    }

    Rectangle {
      id: panel
      width: 440
      implicitHeight: contentCol.implicitHeight + 36
      anchors.centerIn: parent
      radius: Commons.Style && Commons.Style.cornerRadius > 0 ? Commons.Style.cornerRadius : 14
      color: Commons.Color ? Commons.Color.popups.background : "#161822"
      border.width: 1
      border.color: Commons.Style ? Commons.Style.normalBorderColor : "#2e3448"

      MouseArea {
        anchors.fill: parent
        onClicked: function(mouse) { mouse.accepted = true }
      }

      ColumnLayout {
        id: contentCol
        anchors {
          left: parent.left
          right: parent.right
          top: parent.top
          margins: 18
        }
        spacing: 12

        RowLayout {
          Layout.fillWidth: true
          spacing: 8

          Text {
            text: "Display Modes"
            color: Commons.Color ? Commons.Color.foreground : "#e6e9f2"
            font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
            font.pixelSize: 16
            font.bold: true
            Layout.fillWidth: true
          }

          Rectangle {
            radius: 6
            color: Commons.Style ? Commons.Style.normalFill : "#222638"
            border.width: 1
            border.color: Commons.Style ? Commons.Style.normalBorderColor : "#32384f"
            implicitWidth: badgeText.implicitWidth + 14
            implicitHeight: 24

            Text {
              id: badgeText
              anchors.centerIn: parent
              text: overlayWindow.monitorCount + (overlayWindow.monitorCount === 1 ? " display" : " displays")
              color: Commons.Color ? Commons.Color.muted : "#9aa3b8"
              font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
              font.pixelSize: 11
            }
          }
        }

        ColumnLayout {
          Layout.fillWidth: true
          spacing: 8

          Repeater {
            model: overlayWindow.modesList

            delegate: Rectangle {
              id: modeCard
              required property var modelData
              required property int index

              readonly property bool isAvailable: modelData.available === true
              readonly property bool isActive: modelData.active === true
              readonly property bool isSelected: index === overlayWindow.selectedIndex

              Layout.fillWidth: true
              implicitHeight: 58
              radius: Commons.Style ? Commons.Style.cornerRadius : 10
              opacity: isAvailable ? 1.0 : 0.42
              color: isSelected && isAvailable
                ? (Commons.Style ? Commons.Style.normalFill : "#24293d")
                : (Commons.Color ? Commons.Color.background : "#1b1e2b")
              border.width: (isActive || (isSelected && isAvailable)) ? 1.5 : 1
              border.color: isActive
                ? (Commons.Color ? Commons.Color.accent : "#7aa2f7")
                : (isSelected && isAvailable)
                  ? (Commons.Color ? Commons.Color.foreground : "#a9b1d6")
                  : (Commons.Style ? Commons.Style.normalBorderColor : "#2b3044")

              RowLayout {
                anchors {
                  fill: parent
                  leftMargin: 14
                  rightMargin: 14
                }
                spacing: 12

                Text {
                  text: modelData.icon || "▭"
                  color: modeCard.isActive
                    ? (Commons.Color ? Commons.Color.accent : "#7aa2f7")
                    : (Commons.Color ? Commons.Color.foreground : "#c0caf5")
                  font.pixelSize: 20
                  Layout.preferredWidth: 26
                  horizontalAlignment: Text.AlignHCenter
                }

                ColumnLayout {
                  Layout.fillWidth: true
                  spacing: 2

                  Text {
                    text: modelData.label || modelData.id
                    color: Commons.Color ? Commons.Color.foreground : "#e6e9f2"
                    font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
                    font.pixelSize: 13
                    font.bold: modeCard.isActive || modeCard.isSelected
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                  }

                  Text {
                    text: modeCard.isAvailable ? (modelData.subtitle || "") : (modelData.reason || "Unavailable")
                    color: Commons.Color ? Commons.Color.muted : "#8f98ad"
                    font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
                    font.pixelSize: 11
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                  }
                }

                Text {
                  visible: modeCard.isActive
                  text: "✓"
                  color: Commons.Color ? Commons.Color.accent : "#7aa2f7"
                  font.pixelSize: 16
                  font.bold: true
                }

                Text {
                  visible: !modeCard.isActive && modeCard.isAvailable
                  text: String(modeCard.index + 1)
                  color: Commons.Color ? Commons.Color.muted : "#6c758a"
                  font.family: Commons.Style ? Commons.Style.fontFamily : "monospace"
                  font.pixelSize: 11
                }
              }

              MouseArea {
                anchors.fill: parent
                enabled: modeCard.isAvailable
                hoverEnabled: true
                cursorShape: modeCard.isAvailable ? Qt.PointingHandCursor : Qt.ArrowCursor
                onEntered: {
                  if (modeCard.isAvailable) overlayWindow.selectedIndex = modeCard.index
                }
                onClicked: overlayWindow.activateIndex(modeCard.index)
              }
            }
          }
        }

        Rectangle {
          id: swapRow
          Layout.fillWidth: true
          implicitHeight: 46
          radius: Commons.Style ? Commons.Style.cornerRadius : 10
          opacity: overlayWindow.canSwap ? 1.0 : 0.42
          color: Commons.Style ? Commons.Style.normalFill : "#202436"
          border.width: 1
          border.color: Commons.Style ? Commons.Style.normalBorderColor : "#30364c"

          RowLayout {
            anchors {
              fill: parent
              leftMargin: 14
              rightMargin: 14
            }
            spacing: 10

            Text {
              text: "⇄"
              color: Commons.Color ? Commons.Color.accent : "#7aa2f7"
              font.pixelSize: 16
              font.bold: true
            }

            Text {
              text: "Swap Monitor Workspaces"
              color: Commons.Color ? Commons.Color.foreground : "#e6e9f2"
              font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
              font.pixelSize: 12
              font.bold: true
            }

            Text {
              text: overlayWindow.swapLabel
              color: Commons.Color ? Commons.Color.muted : "#8f98ad"
              font.family: Commons.Style ? Commons.Style.fontFamily : "monospace"
              font.pixelSize: 11
              elide: Text.ElideRight
              Layout.fillWidth: true
              horizontalAlignment: Text.AlignRight
            }

            Text {
              text: "S"
              color: Commons.Color ? Commons.Color.muted : "#6c758a"
              font.family: Commons.Style ? Commons.Style.fontFamily : "monospace"
              font.pixelSize: 11
            }
          }

          MouseArea {
            anchors.fill: parent
            enabled: overlayWindow.canSwap
            cursorShape: overlayWindow.canSwap ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: overlayWindow.swapRequested()
          }
        }

        Text {
          Layout.fillWidth: true
          horizontalAlignment: Text.AlignHCenter
          text: "↑↓ / P select  •  1-4 jump  •  Enter apply  •  S swap  •  Esc close"
          color: Commons.Color ? Commons.Color.muted : "#7a8399"
          font.family: Commons.Style ? Commons.Style.fontFamily : "sans-serif"
          font.pixelSize: 10
        }
      }
    }
  }
}
