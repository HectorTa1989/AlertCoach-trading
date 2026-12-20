import SwiftUI

struct AlertDetailView: View {
    @Environment(\.dismiss) private var dismiss
    @EnvironmentObject private var repository: AlertRepository
    let alertID: String
    @State private var alert: TradeAlert?
    @State private var loading = true
    @State private var error: String?
    @State private var outcomeMode: OutcomeMode?

    enum OutcomeMode: String, Identifiable { case taken, skipped; var id: String { rawValue } }

    var body: some View {
        NavigationStack {
            Group {
                if loading { ProgressView() }
                else if let alert { content(alert) }
                else { ContentUnavailableView("Alert unavailable", systemImage: "exclamationmark.triangle", description: Text(error ?? "Try again.")) }
            }
            .navigationTitle(alert.map { "\($0.ticker) · \($0.status.uppercased())" } ?? "Alert")
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Close") { dismiss() } } }
        }
        .task { await load() }
        .sheet(item: $outcomeMode) { mode in
            if let alert { OutcomeView(alert: alert, tookTrade: mode == .taken) { input in await save(input) } }
        }
    }

    private func content(_ alert: TradeAlert) -> some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                VStack(alignment: .leading, spacing: 6) {
                    Text("TRIGGER").font(.caption.bold()).foregroundStyle(.tint)
                    Text("$\(alert.firedPrice ?? alert.triggerPrice, specifier: "%.2f")").font(.largeTitle.bold())
                    Text("\(alert.triggerCondition) $\(alert.triggerPrice, specifier: "%.2f") · Live $\(alert.livePrice ?? alert.firedPrice ?? alert.triggerPrice, specifier: "%.2f")")
                        .foregroundStyle(.secondary)
                }
                .card()
                Text("YOUR PLAN").font(.caption.bold()).foregroundStyle(.tint)
                keyValue("Direction", alert.direction.uppercased())
                keyValue("Entry / Stop", "$\(alert.entryPrice, specifier: "%.2f") / $\(alert.stopPrice, specifier: "%.2f")")
                keyValue("Targets", "$\(alert.targetPrice1R, specifier: "%.2f") / $\(alert.targetPrice2R, specifier: "%.2f")")
                keyValue("Risk / share", "$\(abs(alert.entryPrice - alert.stopPrice), specifier: "%.2f")")
                VStack(alignment: .leading, spacing: 9) {
                    Text("THESIS").font(.caption.bold())
                    Text(alert.thesis)
                    if let rules = alert.rules, !rules.isEmpty {
                        Text("ONLY TAKE IF").font(.caption.bold()).foregroundStyle(.secondary)
                        Text(rules)
                    }
                }.card()
                assessment(alert)
                if alert.status == "fired" {
                    HStack {
                        Button("Took the trade") { outcomeMode = .taken }.buttonStyle(.borderedProminent)
                        Button("Skipped") { outcomeMode = .skipped }.buttonStyle(.bordered)
                    }.frame(maxWidth: .infinity)
                }
                if alert.status == "logged" {
                    Text("OUTCOME LOGGED").font(.caption.bold()).foregroundStyle(.green)
                    if let r = alert.rMultiple { Text("\(r, specifier: "%+.2f")R achieved").font(.title.bold()) }
                    if let notes = alert.outcomeNotes { Text(notes) }
                }
            }.padding()
        }
    }

    private func assessment(_ alert: TradeAlert) -> some View {
        VStack(alignment: .leading, spacing: 9) {
            Text("AI ASSESSMENT · PRO").font(.caption.bold()).foregroundStyle(.tint)
            if let analysis = alert.analysis {
                Text(analysis.setupQuality.uppercased())
                    .font(.title2.bold())
                    .foregroundStyle(analysis.takeTrade ? .green : .orange)
                Text(analysis.takeTrade ? "RECOMMENDATION: TAKE THE TRADE" : "RECOMMENDATION: DO NOT TAKE")
                    .font(.headline)
                Text(analysis.reasoning)
                Text("Key risk: \(analysis.keyRisk)").foregroundStyle(.secondary)
                if let note = analysis.slippageNote { Text(note).foregroundStyle(.orange) }
            } else {
                Text(alert.status == "fired" ? "Assessment is being prepared." : "Available after a Pro alert fires.")
            }
        }.card()
    }

    private func keyValue(_ label: String, _ value: String) -> some View {
        HStack { Text(label).foregroundStyle(.secondary); Spacer(); Text(value).bold() }
    }

    private func load() async {
        do { alert = try await repository.detail(id: alertID) }
        catch { self.error = error.localizedDescription }
        loading = false
    }

    private func save(_ input: OutcomeInput) async -> Bool {
        do { alert = try await repository.log(id: alertID, input: input); return true }
        catch { self.error = error.localizedDescription; return false }
    }
}

private struct OutcomeView: View {
    @Environment(\.dismiss) private var dismiss
    let alert: TradeAlert
    let tookTrade: Bool
    let onSave: (OutcomeInput) async -> Bool
    @State private var entry = ""
    @State private var exit = ""
    @State private var notes = ""
    @State private var reason = ""
    @State private var saving = false

    var body: some View {
        NavigationStack {
            Form {
                if tookTrade {
                    TextField("Actual entry", text: $entry).keyboardType(.decimalPad)
                    TextField("Actual exit · blank if open", text: $exit).keyboardType(.decimalPad)
                    TextField("Notes", text: $notes, axis: .vertical)
                } else {
                    TextField("Missed entry, low volume…", text: $reason)
                    TextField("Notes", text: $notes, axis: .vertical)
                }
            }
            .navigationTitle(tookTrade ? "Log the trade" : "Why did you skip?")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") { Task { await save() } }
                        .disabled(saving || (tookTrade ? Double(entry) == nil : reason.isEmpty))
                }
            }
            .onAppear { entry = String(format: "%.2f", alert.entryPrice) }
        }
    }

    private func save() async {
        saving = true
        let input = OutcomeInput(
            tradeTaken: tookTrade,
            actualEntry: tookTrade ? Double(entry) : nil,
            actualExit: tookTrade ? Double(exit) : nil,
            outcomeNotes: notes.isEmpty ? nil : notes,
            skippedReason: reason.isEmpty ? nil : reason
        )
        if await onSave(input) { dismiss() } else { saving = false }
    }
}
