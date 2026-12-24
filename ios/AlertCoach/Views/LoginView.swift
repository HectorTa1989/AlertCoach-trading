import AuthenticationServices
import GoogleSignIn
import SwiftUI

struct LoginView: View {
    @EnvironmentObject private var session: SessionManager

    var body: some View {
        VStack(spacing: 22) {
            Spacer()
            Image(systemName: "bell.badge.fill")
                .font(.system(size: 54, weight: .bold))
                .foregroundStyle(.tint)
            Text("AlertCoach")
                .font(.largeTitle.bold())
            Text("Know exactly what to do when your price alert fires.")
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            Spacer()
            SignInWithAppleButton(.signIn) { request in
                request.requestedScopes = [.email, .fullName]
            } onCompletion: { result in
                guard case .success(let authorization) = result,
                      let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
                      let data = credential.identityToken,
                      let token = String(data: data, encoding: .utf8) else {
                    session.error = "Apple Sign-In did not return an identity token."
                    return
                }
                Task { await session.authenticate(provider: "apple", identityToken: token) }
            }
            .signInWithAppleButtonStyle(.white)
            .frame(height: 52)

            if let clientID = Bundle.main.object(forInfoDictionaryKey: "GIDClientID") as? String,
               !clientID.isEmpty, !clientID.hasPrefix("$(") {
                Button {
                    signInWithGoogle()
                } label: {
                    Label("Continue with Google", systemImage: "person.crop.circle")
                        .frame(maxWidth: .infinity)
                        .frame(height: 36)
                }
                .buttonStyle(.borderedProminent)
                .disabled(session.isLoading)
            }
            if session.isLoading { ProgressView() }
            if let error = session.error { Text(error).font(.footnote).foregroundStyle(.red) }
            Text("By continuing, you agree to use AI output as decision support—not financial advice.")
                .font(.caption)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding(28)
    }

    private func signInWithGoogle() {
        guard let scene = UIApplication.shared.connectedScenes.first as? UIWindowScene,
              let presenter = scene.keyWindow?.rootViewController else {
            session.error = "Could not open Google Sign-In."
            return
        }
        GIDSignIn.sharedInstance.signIn(withPresenting: presenter) { result, error in
            if let error { session.error = error.localizedDescription; return }
            guard let token = result?.user.idToken?.tokenString else {
                session.error = "Google Sign-In did not return an identity token."
                return
            }
            Task { await session.authenticate(provider: "google", identityToken: token) }
        }
    }
}

