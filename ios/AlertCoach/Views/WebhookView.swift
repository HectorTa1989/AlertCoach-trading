import RevenueCatUI
import SwiftUI

struct WebhookView: View {
    @EnvironmentObject private var session: SessionManager
    @State private var status: String?
    @State private var showingPaywall = false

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
                }.padding()
            }
            .navigationTitle("TradingView webhook")
            .sheet(isPresented: $showingPaywall) { PaywallView(displayCloseButton: true) }
        }
    }

    private func test() async {
        status = "Testing…"
        do { status = try await APIClient.shared.testWebhook() }
        catch { status = error.localizedDescription }
    }
}

