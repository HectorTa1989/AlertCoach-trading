import SwiftUI

struct CreateAlertView: View {
    @Environment(\.dismiss) private var dismiss
    @EnvironmentObject private var repository: AlertRepository
    @State private var step = 1
    @State private var ticker = ""
    @State private var condition = "above"
    @State private var trigger = ""
    @State private var source = "manual"
    @State private var expiry = "3d"
    @State private var livePrice: Double?
    @State private var lookingUp = false
    @State private var direction = "long"
    @State private var entry = ""
    @State private var stop = ""
    @State private var target1 = ""
    @State private var target2 = ""
    @State private var strategy = "breakout"
    @State private var thesis = ""
    @State private var rules = ""
    @State private var timeframe = "daily"
    @State private var error: String?
    @State private var saving = false

    var body: some View {
        NavigationStack {
            Form {
                if step == 1 { triggerSection } else { planSection }
                if let error { Text(error).foregroundStyle(.red) }
                Section {
                    HStack {
                        if step == 2 { Button("Back") { step = 1 }.buttonStyle(.bordered) }
                        Button(step == 1 ? "Build the plan" : saving ? "Arming…" : "Arm alert") {
                            if step == 1 { validateTrigger() } else { Task { await save() } }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(saving)
                    }
                }
            }
            .navigationTitle("New alert · \(step)/2")
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Close") { dismiss() } } }
        }
    }

    private var triggerSection: some View {
        Group {
            Section("The trigger") {
                TextField("Ticker", text: $ticker).textInputAutocapitalization(.characters)
                Button(lookingUp ? "Checking…" : livePrice.map { String(format: "Live: $%.2f", $0) } ?? "Check live price") {
                    Task { await lookup() }
                }.disabled(lookingUp || ticker.isEmpty)
                Picker("Condition", selection: $condition) {
                    ForEach(["above", "below", "crosses"], id: \.self) { Text($0.capitalized) }
                }.pickerStyle(.segmented)
                TextField("Trigger price", text: $trigger).keyboardType(.decimalPad)
            }
            Section("Source") {
                Picker("Source", selection: $source) {
                    Text("Manual").tag("manual")
                    Text("TradingView · Pro").tag("tradingview")
                }.pickerStyle(.segmented)
            }
            Section("Expires") {
                Picker("Expiry", selection: $expiry) {
                    Text("1 day").tag("1d"); Text("3 days").tag("3d")
                    Text("1 week").tag("1w"); Text("Never · Pro").tag("never")
                }.pickerStyle(.segmented)
            }
        }
    }

    private var planSection: some View {
        Group {
            Section("Your plan") {
                Picker("Direction", selection: $direction) {
                    Text("Long").tag("long"); Text("Short").tag("short")
                }.pickerStyle(.segmented)
                price("Entry", value: $entry)
                price("Stop", value: $stop)
                price("Target 1R", value: $target1)
                price("Target 2R", value: $target2)
            }
            Section("Why this trade?") {
                Picker("Strategy", selection: $strategy) {
                    ForEach(["breakout", "pullback", "reversal", "earnings", "custom"], id: \.self) { Text($0.capitalized) }
                }
                TextField("Thesis · required, 10–280 chars", text: $thesis, axis: .vertical).lineLimit(3...6)
                TextField("Only take if…", text: $rules, axis: .vertical).lineLimit(2...4)
                Picker("Timeframe", selection: $timeframe) {
                    ForEach(["1h", "4h", "daily", "weekly"], id: \.self) { Text($0.uppercased()) }
                }.pickerStyle(.segmented)
            }
        }
    }

    private func price(_ title: String, value: Binding<String>) -> some View {
        TextField(title, text: value).keyboardType(.decimalPad).onChange(of: value.wrappedValue) { _, _ in calculateTargets() }
    }

    private func calculateTargets() {
        guard let entryValue = Double(entry), let stopValue = Double(stop) else { return }
        let risk = abs(entryValue - stopValue)
        target1 = String(format: "%.2f", direction == "long" ? entryValue + risk : entryValue - risk)
        target2 = String(format: "%.2f", direction == "long" ? entryValue + 2 * risk : entryValue - 2 * risk)
    }

    private func validateTrigger() {
        guard !ticker.isEmpty, Double(trigger) != nil else { error = "Enter a ticker and valid trigger price."; return }
        error = nil; step = 2
    }

    private func save() async {
        guard let triggerValue = Double(trigger), let entryValue = Double(entry), let stopValue = Double(stop),
              let one = Double(target1), let two = Double(target2), thesis.count >= 10, thesis.count <= 280 else {
            error = "Complete the prices and write a 10–280 character thesis."; return
        }
        let valid = direction == "long" ? stopValue < entryValue && entryValue < one && one <= two : stopValue > entryValue && entryValue > one && one >= two
        guard valid else { error = "Stop, entry, and targets do not match the selected direction."; return }
        saving = true
        do {
            try await repository.create(
                AlertInput(
                    ticker: ticker.uppercased(), triggerPrice: triggerValue, triggerCondition: condition,
                    entryPrice: entryValue, stopPrice: stopValue, targetPrice1R: one, targetPrice2R: two,
                    direction: direction, strategyTag: strategy, thesis: thesis, rules: rules.isEmpty ? nil : rules,
                    timeframe: timeframe, expiresAt: expirationDate(), webhookSource: source
                )
            )
            dismiss()
        } catch { self.error = error.localizedDescription; saving = false }
    }

    private func lookup() async {
        lookingUp = true
        do { livePrice = try await APIClient.shared.quote(ticker: ticker) }
        catch { self.error = error.localizedDescription }
        lookingUp = false
    }

    private func expirationDate() -> String? {
        let days: Int
        switch expiry { case "1d": days = 1; case "3d": days = 3; case "1w": days = 7; default: return nil }
        return ISO8601DateFormatter().string(from: Calendar.current.date(byAdding: .day, value: days, to: Date())!)
    }
}
