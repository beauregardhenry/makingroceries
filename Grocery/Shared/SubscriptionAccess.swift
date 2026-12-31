import Foundation

/// What the yearly subscription is called in App Store Connect, and whether this person has it. The app asks
/// StoreKit and leaves the answer here, in the shared app group, for Siri and the share sheet.
enum SubscriptionAccess {
    /// Must match the Product ID in App Store Connect exactly.
    static let yearlyID = "com.beauregardhenry.makingroceries.yearly"

    static let neededMessage = "Open Makin' Groceries to subscribe first."

    private static let key = "subscriptionActive"
    static var shared: UserDefaults { UserDefaults(suiteName: Storage.groupID) ?? .standard }

    /// The app's last answer. It isn't dated: a renewal can go through while the app is closed, and turning away
    /// someone who has paid is worse than Siri working a little longer for someone who hasn't.
    static func isActive(in defaults: UserDefaults = shared) -> Bool {
        Storage.isUITesting || defaults.bool(forKey: key)
    }

    static func record(_ active: Bool, in defaults: UserDefaults = shared) {
        defaults.set(active, forKey: key)
    }

    /// One purchase as StoreKit reports it.
    struct Entitlement {
        var productID: String
        var isVerified = true
        var revoked: Date?
    }

    /// StoreKit lists only what's current, including the extra days Apple gives a failed payment, so an expiry
    /// date in the past is not checked again here.
    static func grantsAccess(_ entitlements: [Entitlement]) -> Bool {
        entitlements.contains { $0.productID == yearlyID && $0.isVerified && $0.revoked == nil }
    }
}
