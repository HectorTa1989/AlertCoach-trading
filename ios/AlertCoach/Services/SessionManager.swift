import Foundation
import RevenueCat

@MainActor
final class SessionManager: ObservableObject {
    @Published private(set) var session: Session?
    @Published var isLoading = false
    @Published var error: String?

    init() {
        if let data = KeychainStore.read(account: "session") {
            session = try? JSONDecoder().decode(Session.self, from: data)
        }
    }

    func authenticate(provider: String, identityToken: String) async {
        isLoading = true
        error = nil
        do {
            let response = try await APIClient.shared.authenticate(provider: provider, token: identityToken)
            let value = Session(accessToken: response.accessToken, user: response.user)
            let data = try JSONEncoder().encode(value)
            try KeychainStore.save(data, account: "session")
            session = value
            try? await Purchases.shared.logIn(response.user.id)
            await SubscriptionManager.shared.refresh()
            await PushRegistration.registerPendingToken()
        } catch {
            self.error = error.localizedDescription
        }
        isLoading = false
    }

    func signOut() {
        KeychainStore.delete(account: "session")
        session = nil
        SubscriptionManager.shared.clearForSignOut()
        Task { try? await Purchases.shared.logOut() }
    }

    func deleteAccount() async {
        isLoading = true
        error = nil
        do {
            try await APIClient.shared.deleteAccount()
            KeychainStore.delete(account: "session")
            session = nil
            SubscriptionManager.shared.clearForSignOut()
            try? await Purchases.shared.logOut()
        } catch {
            self.error = error.localizedDescription
        }
        isLoading = false
    }
}
