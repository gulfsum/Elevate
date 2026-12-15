// Capacitor plugin (App target): receives today's Daily Thought from the web app and hands it to the widget.
// Only the thought text and its source are shared. Nothing about mood, journal or programme ever reaches the widget.
import Capacitor
import Foundation
import WidgetKit

@objc(EunoiaWidgetPlugin)
public class EunoiaWidgetPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "EunoiaWidgetPlugin"
    public let jsName = "EunoiaWidget"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "setThought", returnType: CAPPluginReturnPromise)
    ]

    // Must match the App Group enabled on both the App and the EunoiaWidget targets.
    static let appGroup = "group.com.elevateproject.eunoia"
    static let key = "eunoia.thought"

    @objc func setThought(_ call: CAPPluginCall) {
        guard let text = call.getString("text"), !text.isEmpty else {
            call.reject("Missing thought text")
            return
        }
        let payload: [String: Any] = [
            "text": text,
            "source": call.getString("source") ?? "",
            "date": call.getString("date") ?? "",
            "lang": call.getString("lang") ?? "en",
            "rtl": call.getBool("rtl") ?? false,
            "caption": call.getString("caption") ?? "A thought for today",
        ]
        guard let defaults = UserDefaults(suiteName: Self.appGroup),
              let data = try? JSONSerialization.data(withJSONObject: payload) else {
            call.reject("App Group not available")
            return
        }
        defaults.set(data, forKey: Self.key)
        WidgetCenter.shared.reloadTimelines(ofKind: "EunoiaThoughtWidget")
        call.resolve()
    }
}
