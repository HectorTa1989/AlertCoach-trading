import Foundation

@MainActor
final class AlertRepository: ObservableObject {
    @Published private(set) var alerts: [TradeAlert]
    @Published var isLoading = false
    @Published var error: String?
    private let persistence: PersistenceController

    init(persistence: PersistenceController = .shared) {
        self.persistence = persistence
        alerts = persistence.loadAlerts()
    }

    func refresh() async {
        isLoading = true
        error = nil
        do {
            let remote = try await APIClient.shared.alerts()
            alerts = remote
            persistence.replace(with: remote)
        } catch {
            self.error = error.localizedDescription
        }
        isLoading = false
    }

    func detail(id: String) async throws -> TradeAlert {
        let alert = try await APIClient.shared.alert(id: id)
        upsert(alert)
        persistence.replace(with: alerts)
        return alert
    }

    func create(_ input: AlertInput) async throws {
        let alert = try await APIClient.shared.create(input)
        upsert(alert)
        persistence.replace(with: alerts)
    }

    func log(id: String, input: OutcomeInput) async throws -> TradeAlert {
        let alert = try await APIClient.shared.log(id: id, input: input)
        upsert(alert)
        persistence.replace(with: alerts)
        return alert
    }

    private func upsert(_ alert: TradeAlert) {
        alerts.removeAll { $0.id == alert.id }
        alerts.append(alert)
        alerts.sort { $0.armedAt > $1.armedAt }
    }
}
