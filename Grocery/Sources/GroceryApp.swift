import SwiftUI

@main
struct GroceryApp: App {
    @State private var store = GroceryStore()
    @State private var incoming: IncomingList?
    @State private var sync = HouseholdSync()
    @State private var cloud = CloudSync()
    @State private var family = FamilySync.shared
    @State private var subscription = SubscriptionStatus()
    // Hands Family Sharing invites opened from Messages or Mail to the app.
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("myName") private var myName = ""
    @AppStorage("theme") private var themeName = Theme.grey.rawValue

    init() {
        if Storage.isUITesting, let id = Bundle.main.bundleIdentifier {
            // Start every UI test with default settings too.
            UserDefaults.standard.removePersistentDomain(forName: id)
        }
        Theme.migrateLegacyAppearance()
        // Created at launch so iOS can wake the app for a store arrival.
        _ = ArrivalReminders.shared
    }

    var body: some Scene {
        WindowGroup {
            SubscriptionGate { RootView() }
                .environment(store)
                .environment(sync)
                .environment(cloud)
                .environment(family)
                .environment(subscription)
                .task { await subscription.start() }
                .task {
                    // Typing changes a list on every keystroke; write it once you pause instead.
                    store.saveDelay = 0.5
                    ArrivalReminders.shared.syncRegions(store.shops)
                    PhoneSession.shared.start(store: store)
                    sync.start(store: store, name: myName)
                    SpotlightIndex.update(from: store)
                    cloud.start(store: store)
                    family.start(store: store)
                }
                .onChange(of: store.items) { _, _ in
                    PhoneSession.shared.push()
                    sync.itemsChanged()
                    SpotlightIndex.update(from: store)
                }
                .onChange(of: store.meals) { _, _ in SpotlightIndex.update(from: store) }
                .onChange(of: store.revision) { _, _ in
                    cloud.scheduleUpload()
                    family.scheduleUpload()
                }
                .onChange(of: store.history) { _, _ in SpotlightIndex.update(from: store) }
                .onChange(of: scenePhase) { _, phase in
                    // Live sync only runs while the app is open; iOS stops it in the background anyway.
                    if phase == .active {
                        Task { await subscription.refresh() }
                        sync.start(store: store, name: myName)
                        cloud.start(store: store)
                        family.start(store: store)
                    } else {
                        // Leaving the app: write anything still waiting, so the widget, Siri and a relaunch see it.
                        store.savePendingChanges()
                    }
                    if phase == .background {
                        sync.stop()
                    }
                }
                .onOpenURL { url in
                    if let export = GroceryStore.readExport(from: url) { incoming = IncomingList(export: export) }
                }
                // A list opened before subscribing waits, and is offered once there's a subscription.
                .sheet(item: Binding(get: { subscription.state == .active ? incoming : nil }, set: { incoming = $0 })) { ImportListView(incoming: $0).environment(store) }
                .alert("Family Sharing", isPresented: Binding(get: { family.notice != nil }, set: { if !$0 { family.notice = nil } })) {
                    Button("OK") { family.notice = nil }
                } message: {
                    Text(family.notice ?? "")
                }
                .preferredColorScheme((Theme(rawValue: themeName) ?? .grey).scheme)
                .task { await ExpiryReminders.reschedule(store.stock) }
                .onChange(of: store.stock) { _, stock in Task { await ExpiryReminders.reschedule(stock) } }
                .onChange(of: store.shops) { _, shops in ArrivalReminders.shared.syncRegions(shops) }
        }
    }
}
