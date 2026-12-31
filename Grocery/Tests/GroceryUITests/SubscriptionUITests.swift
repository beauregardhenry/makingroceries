import StoreKitTest
import XCTest

/// Buying, restoring, expiring and refunding, against the pretend App Store in Subscription.storekit.
/// Skipped on simulators where that store is broken, which includes GitHub's; run them on iOS 26.2 before a release.
@MainActor
final class SubscriptionUITests: XCTestCase {
    private static let yearly = "com.beauregardhenry.makingroceries.yearly"
    private var app: XCUIApplication!
    private var session: SKTestSession!

    override func setUp() async throws {
        try await super.setUp()
        continueAfterFailure = false
        let os = ProcessInfo.processInfo.operatingSystemVersion
        try XCTSkipIf(os.majorVersion == 26 && (3...5).contains(os.minorVersion),
                      "The pretend App Store refuses every purchase (notEntitled) on iOS 26.3 to 26.5 simulators")
        session = try SKTestSession(configurationFileNamed: "Subscription")
        session.resetToDefaultState()
        session.clearTransactions()
        session.disableDialogs = true
        app = XCUIApplication()
        app.launchArguments = ["-ui-testing", "-use-storekit"]
    }

    override func tearDown() async throws {
        session?.clearTransactions()
        try await super.tearDown()
    }

    private var list: XCUIElement { app.navigationBars["Groceries"] }
    private var subscribe: XCUIElement { app.buttons.matching(NSPredicate(format: "label CONTAINS[c] 'subscribe'")).firstMatch }

    func testTheAppOpensOnlyAfterSubscribing() {
        app.launch()
        XCTAssertTrue(subscribe.waitForExistence(timeout: 30), "the purchase screen opens")
        XCTAssertFalse(list.exists)
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS '20.00'")).firstMatch.exists, "the price is shown")
        XCTAssertTrue(app.buttons["Restore Purchases"].exists || app.buttons["Restore Subscription"].exists, "restoring is offered")
        let shot = XCTAttachment(screenshot: app.screenshot())
        shot.name = "purchase-screen"
        shot.lifetime = .keepAlways
        add(shot)
        subscribe.tap()
        XCTAssertTrue(list.waitForExistence(timeout: 30), "the list opens once it's bought")
    }

    func testASubscriberGoesStraightInUntilItEnds() async throws {
        try await session.buyProduct(identifier: Self.yearly)
        app.launch()
        XCTAssertTrue(list.waitForExistence(timeout: 30), "a subscription bought before is recognized")

        try session.expireSubscription(productIdentifier: Self.yearly)
        app.terminate()
        app.launch()
        XCTAssertTrue(subscribe.waitForExistence(timeout: 30), "an ended subscription brings the purchase screen back")
    }

    func testARefundClosesTheApp() async throws {
        let transaction = try await session.buyProduct(identifier: Self.yearly)
        app.launch()
        XCTAssertTrue(list.waitForExistence(timeout: 30))
        try session.refundTransaction(identifier: UInt(transaction.id))
        XCTAssertTrue(subscribe.waitForExistence(timeout: 30), "a refund is noticed while the app is open")
    }
}
