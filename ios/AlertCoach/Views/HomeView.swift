import SwiftUI

struct HomeView: View {
    @EnvironmentObject private var repository: AlertRepository
    @EnvironmentObject private var router: AppRouter
    @State private var showingCreate = false

    private var armed: [TradeAlert] { repository.alerts.filter { $0.status == "armed" } }
    private var fired: [TradeAlert] { repository.alerts.filter { $0.status == "fired" } }

    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 14) {
                    Text("Trade the plan, not the impulse")
                        .foregroundStyle(.secondary)
                    section("ARMED", alerts: armed, empty: "No armed alerts. Build your plan before the setup arrives.")
                    section("FIRED", alerts: fired, empty: "Fired alerts wait here until you log an outcome.")
                    Text("HISTORY · PRO (\(repository.alerts.filter { ["logged", "expired", "cancelled"].contains($0.status) }.count))")
                        .font(.caption.bold())
                        .foregroundStyle(.secondary)
                }
                .padding()
            }
            .navigationTitle("AlertCoach")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button { showingCreate = true } label: { Label("New alert", systemImage: "plus") }
                }
            }
            .refreshable { await repository.refresh() }
            .task { await repository.refresh() }
            .overlay { if repository.isLoading && repository.alerts.isEmpty { ProgressView() } }
            .sheet(isPresented: $showingCreate) { CreateAlertView() }
        }
    }

    @ViewBuilder
    private func section(_ title: String, alerts: [TradeAlert], empty: String) -> some View {
        Text("\(title) (\(alerts.count))")
            .font(.caption.bold())
            .foregroundStyle(.secondary)
            .padding(.top, 8)
        if alerts.isEmpty {
            Text(empty)
                .foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 16))
        } else {
            ForEach(alerts) { alert in
                Button { router.selectedAlertID = alert.id } label: { AlertCard(alert: alert) }
                    .buttonStyle(.plain)
            }
        }
    }
}

private struct AlertCard: View {
    let alert: TradeAlert
    var body: some View {
        VStack(alignment: .leading, spacing: 9) {
            HStack {
                Image(systemName: alert.status == "fired" ? "bell.badge.fill" : "bell.fill")
                    .foregroundStyle(alert.status == "fired" ? .red : .tint)
                Text("\(alert.ticker) \(alert.triggerCondition) $\(alert.triggerPrice, specifier: "%.2f")")
                    .font(.headline)
            }
            Text("\(alert.direction.uppercased()) · \(alert.strategyTag.capitalized) · \(alert.timeframe)")
                .foregroundStyle(.secondary)
            Text("Entry $\(alert.entryPrice, specifier: "%.2f") · Stop $\(alert.stopPrice, specifier: "%.2f")")
            Text("Targets $\(alert.targetPrice1R, specifier: "%.2f") / $\(alert.targetPrice2R, specifier: "%.2f")")
            if let analysis = alert.analysis {
                Text("\(analysis.setupQuality.uppercased()) · \(analysis.takeTrade ? "TAKE TRADE" : "HOLD")")
                    .font(.caption.bold())
                    .foregroundStyle(analysis.takeTrade ? .green : .orange)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(18)
        .background(Color(uiColor: .secondarySystemBackground), in: RoundedRectangle(cornerRadius: 18))
    }
}

