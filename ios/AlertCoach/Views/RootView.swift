import SwiftUI

struct RootView: View {
    @EnvironmentObject private var session: SessionManager

    var body: some View {
        Group {
            if session.session == nil { LoginView() }
            else { MainTabView() }
        }
        .animation(.easeInOut, value: session.session?.user.id)
    }
}

private struct MainTabView: View {
    @EnvironmentObject private var router: AppRouter

    var body: some View {
        TabView {
            HomeView()
                .tabItem { Label("Alerts", systemImage: "bell.badge") }
            StatsView()
                .tabItem { Label("Stats", systemImage: "chart.bar") }
            WebhookView()
                .tabItem { Label("Webhook", systemImage: "link") }
            SettingsView()
                .tabItem { Label("Settings", systemImage: "gearshape") }
        }
        .sheet(
            isPresented: Binding(
                get: { router.selectedAlertID != nil },
                set: { if !$0 { router.selectedAlertID = nil } }
            )
        ) {
            if let id = router.selectedAlertID { AlertDetailView(alertID: id) }
        }
    }
}

