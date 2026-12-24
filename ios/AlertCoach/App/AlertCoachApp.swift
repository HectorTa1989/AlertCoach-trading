import GoogleSignIn
import RevenueCat
import SwiftUI

@main
struct AlertCoachApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @StateObject private var session = SessionManager()
    @StateObject private var repository = AlertRepository()
    @StateObject private var router = AppRouter.shared
    @StateObject private var subscriptions = SubscriptionManager.shared

    init() {
        if let key = Bundle.main.object(forInfoDictionaryKey: "REVENUECAT_IOS_API_KEY") as? String,
           !key.isEmpty, !key.hasPrefix("$(") {
            Purchases.logLevel = .warn
            Purchases.configure(withAPIKey: key)
        }
    }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(session)
                .environmentObject(repository)
                .environmentObject(router)
                .environmentObject(subscriptions)
                .task {
                    if Purchases.isConfigured, let userID = session.session?.user.id {
                        try? await Purchases.shared.logIn(userID)
                    }
                    await subscriptions.refresh()
                }
                .preferredColorScheme(.dark)
                .tint(Color(red: 0.961, green: 0.620, blue: 0.043))
                .onOpenURL { url in
                    if GIDSignIn.sharedInstance.handle(url) { return }
                    router.handle(url: url)
                }
        }
    }
}

