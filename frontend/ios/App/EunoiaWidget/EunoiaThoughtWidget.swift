// WidgetKit extension: "A thought for today" on the Home Screen, small and medium sizes.
// Reads what the app saved in the shared App Group. Right to left when the thought is Arabic.
// If the saved thought is from an earlier day (the app hasn't been opened), it shows a gentle line instead of a stale one.
import SwiftUI
import WidgetKit

struct ThoughtEntry: TimelineEntry {
    let date: Date
    let text: String
    let source: String
    let caption: String
    let rtl: Bool
}

private let appGroup = "group.com.elevateproject.eunoia"
private let key = "eunoia.thought"

private func todayString(_ d: Date = Date()) -> String {
    let f = DateFormatter()
    f.calendar = Calendar(identifier: .gregorian)
    f.dateFormat = "yyyy-MM-dd"
    return f.string(from: d)
}

private func load() -> ThoughtEntry {
    let fallbackEN = ThoughtEntry(date: Date(), text: "Rest is not something you have to earn.", source: "EUNOIA",
                                  caption: "A thought for today", rtl: false)
    guard let data = UserDefaults(suiteName: appGroup)?.data(forKey: key),
          let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
          let text = obj["text"] as? String else { return fallbackEN }
    let rtl = obj["rtl"] as? Bool ?? false
    let caption = obj["caption"] as? String ?? "A thought for today"
    if (obj["date"] as? String) != todayString() {
        // Stale: keep the person's language, never show yesterday's thought as today's.
        return rtl
            ? ThoughtEntry(date: Date(), text: "افتح EUNOIA لترى فكرة اليوم.", source: "EUNOIA", caption: caption, rtl: true)
            : ThoughtEntry(date: Date(), text: "Open EUNOIA for today's thought.", source: "EUNOIA", caption: caption, rtl: false)
    }
    return ThoughtEntry(date: Date(), text: text, source: obj["source"] as? String ?? "", caption: caption, rtl: rtl)
}

struct Provider: TimelineProvider {
    func placeholder(in context: Context) -> ThoughtEntry { load() }
    func getSnapshot(in context: Context, completion: @escaping (ThoughtEntry) -> Void) { completion(load()) }
    func getTimeline(in context: Context, completion: @escaping (Timeline<ThoughtEntry>) -> Void) {
        // Redraw just after midnight, so a stale thought turns into the gentle "open the app" line.
        let midnight = Calendar.current.startOfDay(for: Date().addingTimeInterval(86_400)).addingTimeInterval(60)
        completion(Timeline(entries: [load()], policy: .after(midnight)))
    }
}

// EUNOIA palette: ivory #FAF8F2, deep forest #263D34, sage-teal #46675E, powder blue #A9C5D5.
private extension Color {
    static let ivory = Color(red: 0.98, green: 0.97, blue: 0.95)
    static let forest = Color(red: 0.15, green: 0.24, blue: 0.20)
    static let sage = Color(red: 0.27, green: 0.40, blue: 0.37)
    static let powder = Color(red: 0.66, green: 0.77, blue: 0.84)
}

// iOS 17 draws widget backgrounds with containerBackground; iOS 16 needs a plain background with padding.
private extension View {
    @ViewBuilder func widgetBackground(_ color: Color) -> some View {
        if #available(iOS 17.0, *) {
            containerBackground(color, for: .widget)
        } else {
            padding().background(color)
        }
    }
}

struct ThoughtView: View {
    @Environment(\.widgetFamily) var family
    let entry: ThoughtEntry
    var body: some View {
        let medium = family == .systemMedium
        VStack(alignment: .leading, spacing: 6) {
            Text(entry.caption).font(.caption2.weight(.semibold)).foregroundColor(medium ? .powder : .sage)
            Text(entry.rtl ? "«\(entry.text)»" : "“\(entry.text)”")
                .font(.system(medium ? .callout : .footnote, design: .serif))
                .foregroundColor(medium ? .ivory : .forest)
                .lineLimit(medium ? 4 : 6)
                .minimumScaleFactor(0.8)
            Spacer(minLength: 0)
            Text(medium ? entry.source : "EUNOIA").font(.caption2).foregroundColor(medium ? .powder : .sage)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .environment(\.layoutDirection, entry.rtl ? .rightToLeft : .leftToRight)
        .widgetBackground(medium ? Color.forest : Color.ivory)
        .widgetURL(URL(string: "eunoia://dashboard"))
    }
}

@main
struct EunoiaThoughtWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "EunoiaThoughtWidget", provider: Provider()) { entry in ThoughtView(entry: entry) }
            .configurationDisplayName("EUNOIA")
            .description("A thought for today. Only the thought, never anything personal.")
            .supportedFamilies([.systemSmall, .systemMedium])
    }
}
