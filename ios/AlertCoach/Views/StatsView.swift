import RevenueCatUI
import SwiftUI

struct StatsView: View {
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @State private var stats: Stats?
    @State private var loading = true
    @State private var error: String?
    @State private var showingPaywall = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 15) {
                    Text("Measure the quality of your alert process—not just P&L.").foregroundStyle(.secondary)
                    if loading { ProgressView() }
                    else if let stats {
                        metric("Alerts armed", "\(stats.alertsArmed)")
                        metric("Alerts fired", "\(stats.alertsFired) · \(Int(stats.hitRate * 100))% hit")
                        metric("Trades taken", "\(stats.tradesTaken)")
                        metric("Trades skipped", "\(stats.tradesSkipped)")
                        metric("Win rate", "\(Int(stats.winRate * 100))%")
                        metric("Average R", String(format: "%.2fR", stats.averageR))
                        VStack(alignment: .leading) {
                            Text("EXPECTANCY").font(.caption.bold()).foregroundStyle(.tint)
                            Text(String(format: "%+.2fR", stats.expectancyR)).font(.largeTitle.bold())
                        }.card()
                        if !stats.skippedReasons.isEmpty {
                            Text("Top skipped reasons").font(.headline)
                            ForEach(stats.skippedReasons.keys.sorted { stats.skippedReasons[$0, default: 0] > stats.skippedReasons[$1, default: 0] }, id: \.self) { key in
                                Text("• \(key) — \(stats.skippedReasons[key, default: 0])")
                            }
                        }
                        if !stats.strategyBreakdown.isEmpty {
                            Text("Strategy breakdown").font(.headline)
                            ForEach(stats.strategyBreakdown.keys.sorted(), id: \.self) { key in
                                let values = stats.strategyBreakdown[key, default: [:]]
                                Text("\(key.capitalized) · \(Int((values["win_rate"] ?? 0) * 100))% win · \(values["average_r"] ?? 0, specifier: "%.2f")R")
                            }
                        }
                    } else {
                        VStack(alignment: .leading, spacing: 12) {
                            Text("PRO STATS").font(.caption.bold()).foregroundStyle(.tint)
                            Text(error ?? "Upgrade to unlock outcome analytics.")
                            Button("View Pro") { showingPaywall = true }.buttonStyle(.borderedProminent)
                        }.card()
                    }
                }.padding()
            }
            .navigationTitle("Alert expectancy")
            .task { await load() }
            .sheet(isPresented: $showingPaywall) { PaywallView(displayCloseButton: true) }
            .onChange(of: showingPaywall) { _, presented in
                if !presented { Task { await subscriptions.refresh() } }
            }
        }
    }

    private func metric(_ label: String, _ value: String) -> some View {
        HStack { Text(label).foregroundStyle(.secondary); Spacer(); Text(value).bold() }
    }

    private func load() async {
        do { stats = try await APIClient.shared.stats() }
        catch { self.error = error.localizedDescription }
        loading = false
    }
}
