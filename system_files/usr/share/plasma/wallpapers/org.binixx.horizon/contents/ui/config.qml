import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: page
    twinFormLayouts: parentLayout

    property string cfg_Moment
    property string cfg_MomentDefault: "heure"
    property alias formLayout: page

    QQC2.ComboBox {
        Kirigami.FormData.label: "Moment :"
        textRole: "text"
        valueRole: "value"
        model: [
            { value: "heure", text: "Suivre l'heure" },
            { value: "aube", text: "Toujours l'aube" },
            { value: "midi", text: "Toujours le jour" },
            { value: "soir", text: "Toujours le soir" },
            { value: "nuit", text: "Toujours la nuit" }
        ]
        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(page.cfg_Moment))
        onActivated: page.cfg_Moment = currentValue
    }
}
