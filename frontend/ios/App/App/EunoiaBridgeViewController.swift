import Capacitor
import UIKit

/// The app's Capacitor screen, with EUNOIA's own native plugin (the Daily Thought widget bridge) registered.
class EunoiaBridgeViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(EunoiaWidgetPlugin())
    }
}
