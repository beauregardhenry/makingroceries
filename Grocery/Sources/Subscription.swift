import StoreKit
import SwiftUI

/// Keeps track of whether the yearly subscription is paid up.
@MainActor
@Observable
final class SubscriptionStatus {
    enum State { case checking, active, inactive }

    private(set) var state: State
    @ObservationIgnored private var listener: Task<Void, Never>?
    /// UI tests skip the purchase screen, except the ones about it.
    private let usesStoreKit = !Storage.isUITesting || ProcessInfo.processInfo.arguments.contains("-use-storekit")

    init() {
        // Someone who had it last time goes straight in, and the check runs behind the list.
        state = !usesStoreKit || (!Storage.isUITesting && SubscriptionAccess.isActive()) ? .active : .checking
    }

    /// Hears about renewals, refunds, and purchases approved or made elsewhere, for as long as the app runs.
    func start() async {
        guard usesStoreKit, listener == nil else { return }
        listener = Task { [weak self] in
            for await update in Transaction.updates {
                if case .verified(let transaction) = update { await transaction.finish() }
                await self?.refresh()
            }
        }
        await refresh()
    }

    func refresh() async {
        guard usesStoreKit else { return }
        var found: [SubscriptionAccess.Entitlement] = []
        for await result in Transaction.currentEntitlements {
            let transaction = result.unsafePayloadValue
            var verified = false
            if case .verified = result { verified = true }
            found.append(.init(productID: transaction.productID, isVerified: verified, revoked: transaction.revocationDate))
        }
        let active = SubscriptionAccess.grantsAccess(found)
        if !Storage.isUITesting { SubscriptionAccess.record(active) }
        state = active ? .active : .inactive
    }

    func finish(_ result: Result<Product.PurchaseResult, any Error>) async {
        if case .success(.success(.verified(let transaction))) = result { await transaction.finish() }
        await refresh()
    }
}

/// The app once there's a subscription, and the purchase screen until then.
struct SubscriptionGate<Content: View>: View {
    @Environment(SubscriptionStatus.self) private var subscription
    @ViewBuilder let content: Content

    var body: some View {
        switch subscription.state {
        case .active: content
        case .checking: ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
        case .inactive: SubscribeView()
        }
    }
}

/// Apple's own purchase screen, which fills in the price, any free trial, and the renewal terms from App Store Connect.
struct SubscribeView: View {
    @Environment(GroceryStore.self) private var store
    @Environment(SubscriptionStatus.self) private var subscription
    @State private var backingUp = false

    private static let privacy = URL(string: "https://software.withsasquatch.com/makingroceries/privacy/")
    /// Apple's standard license agreement, which covers any app that doesn't supply its own.
    private static let terms = URL(string: "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/")

    /// Someone who has used the app before still has their lists here.
    private var hasLists: Bool { !store.isFirstRun }

    var body: some View {
        SubscriptionStoreView(productIDs: [SubscriptionAccess.yearlyID]) {
            VStack(spacing: 22) {
                Image("IconPreview-Orange")
                    .resizable()
                    .frame(width: 84, height: 84)
                    .clipShape(RoundedRectangle(cornerRadius: 19, style: .continuous))
                    .accessibilityHidden(true)
                Text(hasLists ? "Pick up where you left off" : "Walk the store once")
                    .font(.largeTitle.weight(.bold))
                    .multilineTextAlignment(.center)
                VStack(alignment: .leading, spacing: 14) {
                    if hasLists {
                        point("lock.open", "Your lists are safe on this device. Subscribe to keep using them.")
                    }
                    point("point.topleft.down.to.point.bottomright.curvepath", "Your list in the order you walk each store's aisles.")
                    point("receipt", "Prices from a photo of your receipt, compared between your stores.")
                    point("refrigerator", "What's at home, what to use soon, and meals to make with it.")
                    point("hand.raised", "No ads, no tracking and no account to make.")
                }
                if hasLists {
                    Button("Back Up My Lists") { backingUp = true }
                }
            }
            .padding(24)
        }
        .subscriptionStoreButtonLabel(.multiline.action)
        .storeButton(.visible, for: .restorePurchases, .policies)
        .storeButton(.hidden, for: .cancellation)
        .modifier(PolicyLinks(privacy: Self.privacy, terms: Self.terms))
        .onInAppPurchaseCompletion { _, result in await subscription.finish(result) }
        .tint(.brand)
        .sheet(isPresented: $backingUp) { BackupView() }
    }

    private func point(_ symbol: String, _ text: String) -> some View {
        HStack(alignment: .top, spacing: 14) {
            Image(systemName: symbol)
                .font(.title3).foregroundStyle(Color.brand)
                .frame(width: 28)
                .accessibilityHidden(true)
            Text(text)
            Spacer(minLength: 0)
        }
    }
}

private struct PolicyLinks: ViewModifier {
    let privacy: URL?
    let terms: URL?

    func body(content: Content) -> some View {
        if let privacy, let terms {
            content
                .subscriptionStorePolicyDestination(url: privacy, for: .privacyPolicy)
                .subscriptionStorePolicyDestination(url: terms, for: .termsOfService)
        } else {
            content
        }
    }
}
