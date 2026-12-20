import Foundation

@MainActor
final class AppRouter: ObservableObject {
    static let shared = AppRouter()
    @Published var selectedAlertID: String?

    func handle(url: URL) {
        guard url.scheme == "alertcoach", url.host == "alerts" else { return }
        selectedAlertID = url.pathComponents.dropFirst().first
    }
}

