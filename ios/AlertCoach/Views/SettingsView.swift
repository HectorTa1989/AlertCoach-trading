import SwiftUI

struct SettingsView: View {
    @EnvironmentObject private var session: SessionManager
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @State private var confirmingDeletion = false

    var body: some View {
        NavigationStack {
            Form {
                Section("Purchases") {
                    HStack {
                        Text("AlertCoach Pro")
                        Spacer()
                        Text(subscriptions.isPro ? "Active" : "Inactive")
                            .foregroundStyle(.secondary)
                    }
                    Button("Restore Purchases") {
                        Task { await subscriptions.restore() }
                    }
                    .disabled(subscriptions.isLoading)
                    Link("Manage Subscription", destination: URL(string: "https://apps.apple.com/account/subscriptions")!)
                    if let error = subscriptions.errorMessage {
                        Text(error).font(.footnote).foregroundStyle(.red)
                    }
                }

                Section("Account") {
                    if let email = session.session?.user.email {
                        LabeledContent("Email", value: email)
                    }
                    Button("Sign Out") { session.signOut() }
                    Button("Delete Account", role: .destructive) {
                        confirmingDeletion = true
                    }
                    .disabled(session.isLoading)
                    if let error = session.error {
                        Text(error).font(.footnote).foregroundStyle(.red)
                    }
                }

                Section("Legal & Support") {
                    Link("Privacy Policy", destination: URL(string: "https://github.com/HectorTa1989/AlertCoach-trading-public-URL/blob/master/privacy-policy.md")!)
                    Link("Terms of Service", destination: URL(string: "https://github.com/HectorTa1989/AlertCoach-trading-public-URL/blob/master/terms-of-service.md")!)
                    Link("Support", destination: URL(string: "https://github.com/HectorTa1989/AlertCoach-trading-public-URL/blob/master/support.md")!)
                }
            }
            .navigationTitle("Settings")
            .alert("Delete Account?", isPresented: $confirmingDeletion) {
                Button("Delete Account", role: .destructive) {
                    Task { await session.deleteAccount() }
                }
            } message: {
                Text("Your account and saved alerts will be permanently deleted. Active App Store subscriptions must be cancelled separately in Manage Subscription.")
            }
        }
    }
}
