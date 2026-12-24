import RevenueCatUI
import SwiftUI

struct WebhookView: View {
    @EnvironmentObject private var session: SessionManager
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @State private var status: String?
    @State private var showingPaywall = false
    @State private var showingDeleteConfirmation = false

    private var webhookURL: String {
        let base = (Bundle.main.object(forInfoDictionaryKey: "API_BASE_URL") as? String ?? "").trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        return "\(base)/webhooks/alert/\(session.session?.user.webhookToken ?? "")"
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text("Available on Pro. Keep this URL private—it identifies your account.").foregroundStyle(.secondary)
                    VStack(alignment: .leading, spacing: 12) {
                        Text(webhookURL).font(.system(.footnote, design: .monospaced)).textSelection(.enabled)
                        Button { UIPasteboard.general.string = webhookURL } label: { Label("Copy URL", systemImage: "doc.on.doc") }
                    }.card()
                    Text("1. Create or edit a TradingView alert.\n2. Paste the URL into Webhook URL.\n3. Paste this JSON into Message:")
                    Text(#"{"ticker":"{{ticker}}","price":{{close}},"alert_name":"{{alert_name}}"}"#)
                        .font(.system(.footnote, design: .monospaced)).textSelection(.enabled).card()
                    Button("Test webhook") { Task { await test() } }.buttonStyle(.borderedProminent)
                    Button("View Pro") { showingPaywall = true }.buttonStyle(.bordered)
                    if let status { Text(status).foregroundStyle(.tint) }
                    Divider().padding(.vertical, 4)
                    VStack(alignment: .leading, spacing: 12) {
                        Text("Account").font(.headline)
                        if let email = session.session?.user.email {
                            Text(email).foregroundStyle(.secondary)
                        }
                        HStack(spacing: 12) {
                            Button("Sign out") { session.signOut() }.buttonStyle(.bordered)
                            Button("Delete account", role: .destructive) {
                                showingDeleteConfirmation = true
                            }
                            .buttonStyle(.bordered)
                            .disabled(session.isLoading)
                        }
                        if let error = session.error {
                            Text(error).foregroundStyle(.red).font(.footnote)
                        }
                    }
                }.padding()
            }
            .navigationTitle("TradingView webhook")
            .sheet(isPresented: $showingPaywall) { PaywallView(displayCloseButton: true) }
            .onChange(of: showingPaywall) { _, presented in
                if !presented { Task { await subscriptions.refresh() } }
            }
            .alert("Delete account?", isPresented: $showingDeleteConfirmation) {
                Button("Cancel", role: .cancel) {}
                Button("Delete", role: .destructive) {
                    Task { await session.deleteAccount() }
                }
            } message: {
                Text("This permanently deletes your account, alerts, and trade history. This action cannot be undone.")
            }
        }
    }

    private func test() async {
        status = "Testing…"
        do { status = try await APIClient.shared.testWebhook() }
        catch { status = error.localizedDescription }
    }
}

