import Foundation
import RevenueCat

@MainActor
final class SubscriptionManager: ObservableObject {
    static let shared = SubscriptionManager()
    static let entitlementID = "alertcoach_pro"
    static let productIDs = [
        "app.alertcoach.mobile.monthly",
        "app.alertcoach.mobile.yearly",
        "app.alertcoach.mobile.lifetime"
    ]

    @Published private(set) var customerInfo: CustomerInfo?
    @Published private(set) var offerings: Offerings?
    @Published private(set) var isPro = false
    @Published var errorMessage: String?
    @Published var isLoading = false

    private init() {}

    func refresh() async {
        guard Purchases.isConfigured else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            async let info = Purchases.shared.customerInfo()
            async let available = Purchases.shared.offerings()
            let (newInfo, newOfferings) = try await (info, available)
            apply(info: newInfo)
            offerings = newOfferings
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func purchase(_ package: Package) async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            let result = try await Purchases.shared.purchase(package: package)
            apply(info: result.customerInfo)
        } catch let error as ErrorCode {
            if error != .purchaseCancelledError { errorMessage = error.localizedDescription }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func restore() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do { apply(info: try await Purchases.shared.restorePurchases()) }
        catch { errorMessage = error.localizedDescription }
    }

    func clearForSignOut() {
        customerInfo = nil
        offerings = nil
        isPro = false
        errorMessage = nil
    }

    private func apply(info: CustomerInfo) {
        customerInfo = info
        isPro = info.entitlements[Self.entitlementID]?.isActive == true
    }
}
