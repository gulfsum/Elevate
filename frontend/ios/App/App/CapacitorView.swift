import SwiftUI
import Capacitor

public struct CapacitorView: UIViewControllerRepresentable {
    // EUNOIA: our subclass registers the Daily Thought widget plugin.
    public func makeUIViewController(context: Context) -> CAPBridgeViewController {
        EunoiaBridgeViewController()
    }

    public func updateUIViewController(_ vc: CAPBridgeViewController, context: Context) {}
}
