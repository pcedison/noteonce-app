import WidgetKit
import SwiftUI

private struct DayEntry: TimelineEntry { let date: Date }
private struct DayProvider: TimelineProvider {
    func placeholder(in context: Context) -> DayEntry { DayEntry(date: Date()) }
    func getSnapshot(in context: Context, completion: @escaping (DayEntry) -> Void) {
        completion(placeholder(in: context))
    }
    func getTimeline(in context: Context, completion: @escaping (Timeline<DayEntry>) -> Void) {
        completion(Timeline(entries: [DayEntry(date: Date())], policy: .never))
    }
}
struct OpenToday: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "OpenToday", provider: DayProvider()) { _ in
            VStack(alignment: .leading) {
                Label("記一筆", systemImage: "square.and.pencil").font(.headline)
                Text("noteonce").font(.caption)
            }
            .containerBackground(.fill.tertiary, for: .widget)
            .widgetURL(URL(string: "noteonce-r105://today"))
        }
        .configurationDisplayName("今天的記事")
        .description("開啟今天，不在鎖屏顯示記事。")
        .supportedFamilies([.systemSmall, .accessoryRectangular])
    }
}
