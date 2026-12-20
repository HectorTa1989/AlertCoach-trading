import Foundation

enum PushRegistration {
    static func registerPendingToken() async {
        guard KeychainStore.read(account: "session") != nil,
              let token = UserDefaults.standard.string(forKey: "pendingAPNSToken") else { return }
        do {
            try await APIClient.shared.registerDevice(token: token)
            UserDefaults.standard.removeObject(forKey: "pendingAPNSToken")
        } catch {
            // Keep the token for the next authenticated launch.
        }
    }
}

