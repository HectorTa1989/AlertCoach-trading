import Foundation

enum APIError: LocalizedError {
    case invalidURL
    case invalidResponse
    case message(String)

    var errorDescription: String? {
        switch self {
        case .invalidURL: "The server URL is invalid."
        case .invalidResponse: "The server returned an invalid response."
        case .message(let value): value
        }
    }
}

private struct ErrorEnvelope: Decodable { let detail: String? }
private struct MessageEnvelope: Decodable { let status: String }
private struct AuthInput: Encodable { let identity_token: String }
private struct DeviceInput: Encodable { let platform = "ios"; let token: String }
private struct QuoteEnvelope: Decodable { let ticker: String; let price: Double }

actor APIClient {
    static let shared = APIClient()
    private let baseURL: URL
    private let encoder = JSONEncoder()
    private let decoder = JSONDecoder()

    init() {
        let configured = Bundle.main.object(forInfoDictionaryKey: "API_BASE_URL") as? String
        baseURL = URL(string: configured ?? "http://localhost:8000")!
    }

    func authenticate(provider: String, token: String) async throws -> AuthResponse {
        try await request(path: "auth/\(provider)", method: "POST", body: AuthInput(identity_token: token), authenticated: false)
    }

    func alerts() async throws -> [TradeAlert] { try await request(path: "alerts") }
    func alert(id: String) async throws -> TradeAlert { try await request(path: "alerts/\(id)") }
    func create(_ input: AlertInput) async throws -> TradeAlert { try await request(path: "alerts", method: "POST", body: input) }
    func update(id: String, input: AlertInput) async throws -> TradeAlert { try await request(path: "alerts/\(id)", method: "PUT", body: input) }
    func log(id: String, input: OutcomeInput) async throws -> TradeAlert { try await request(path: "alerts/\(id)/log-outcome", method: "POST", body: input) }
    func stats() async throws -> Stats { try await request(path: "stats") }
    func quote(ticker: String) async throws -> Double {
        let value: QuoteEnvelope = try await request(path: "market/quote/\(ticker.uppercased())")
        return value.price
    }

    func cancel(id: String) async throws {
        let _: MessageEnvelope = try await request(path: "alerts/\(id)", method: "DELETE")
    }

    func registerDevice(token: String) async throws {
        let _: MessageEnvelope = try await request(path: "devices/register", method: "POST", body: DeviceInput(token: token))
    }

    func testWebhook() async throws -> String {
        let response: MessageEnvelope = try await request(path: "webhooks/test", method: "POST")
        return response.status
    }

    func deleteAccount() async throws {
        try await executeNoContent(path: "auth/account", method: "DELETE")
    }

    private func request<Response: Decodable>(
        path: String,
        method: String = "GET",
        authenticated: Bool = true
    ) async throws -> Response {
        try await execute(path: path, method: method, body: nil, authenticated: authenticated)
    }

    private func request<Response: Decodable, Body: Encodable>(
        path: String,
        method: String,
        body: Body,
        authenticated: Bool = true
    ) async throws -> Response {
        try await execute(path: path, method: method, body: encoder.encode(body), authenticated: authenticated)
    }

    private func execute<Response: Decodable>(
        path: String,
        method: String,
        body: Data?,
        authenticated: Bool
    ) async throws -> Response {
        guard let url = URL(string: path, relativeTo: baseURL.appendingPathComponent("/")) else { throw APIError.invalidURL }
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 30
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = body
        if authenticated,
           let data = KeychainStore.read(account: "session"),
           let session = try? decoder.decode(Session.self, from: data) {
            request.setValue("Bearer \(session.accessToken)", forHTTPHeaderField: "Authorization")
        }
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        guard 200..<300 ~= http.statusCode else {
            let detail = (try? decoder.decode(ErrorEnvelope.self, from: data).detail) ?? "Request failed (\(http.statusCode))"
            throw APIError.message(detail)
        }
        do { return try decoder.decode(Response.self, from: data) }
        catch { throw APIError.message("Could not decode server response: \(error.localizedDescription)") }
    }

    private func executeNoContent(path: String, method: String) async throws {
        guard let url = URL(string: path, relativeTo: baseURL.appendingPathComponent("/")) else { throw APIError.invalidURL }
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 30
        if let data = KeychainStore.read(account: "session"),
           let session = try? decoder.decode(Session.self, from: data) {
            request.setValue("Bearer \(session.accessToken)", forHTTPHeaderField: "Authorization")
        }
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        guard 200..<300 ~= http.statusCode else {
            let detail = (try? decoder.decode(ErrorEnvelope.self, from: data).detail) ?? "Request failed (\(http.statusCode))"
            throw APIError.message(detail)
        }
    }
}
