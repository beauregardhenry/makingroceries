import XCTest

final class SubscriptionTests: XCTestCase {
    private typealias Entitlement = SubscriptionAccess.Entitlement

    func testOnlyAVerifiedUnrefundedYearlyPurchaseGrantsAccess() {
        let id = SubscriptionAccess.yearlyID
        XCTAssertTrue(SubscriptionAccess.grantsAccess([Entitlement(productID: id)]))
        XCTAssertFalse(SubscriptionAccess.grantsAccess([]))
        XCTAssertFalse(SubscriptionAccess.grantsAccess([Entitlement(productID: "something.else")]))
        XCTAssertFalse(SubscriptionAccess.grantsAccess([Entitlement(productID: id, isVerified: false)]))
        XCTAssertFalse(SubscriptionAccess.grantsAccess([Entitlement(productID: id, revoked: .now)]))
        XCTAssertTrue(SubscriptionAccess.grantsAccess([Entitlement(productID: id, revoked: .now), Entitlement(productID: id)]),
                      "buying again after a refund counts")
    }

    func testTheAnswerIsKeptForSiriAndTheShareSheet() throws {
        let defaults = try XCTUnwrap(UserDefaults(suiteName: "SubscriptionTests"))
        defaults.removePersistentDomain(forName: "SubscriptionTests")
        XCTAssertFalse(SubscriptionAccess.isActive(in: defaults), "nothing is unlocked before the app has checked")
        SubscriptionAccess.record(true, in: defaults)
        XCTAssertTrue(SubscriptionAccess.isActive(in: defaults))
        SubscriptionAccess.record(false, in: defaults)
        XCTAssertFalse(SubscriptionAccess.isActive(in: defaults))
        defaults.removePersistentDomain(forName: "SubscriptionTests")
    }
}
