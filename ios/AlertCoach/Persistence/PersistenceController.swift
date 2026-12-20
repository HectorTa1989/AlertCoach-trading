import CoreData
import Foundation

final class PersistenceController {
    static let shared = PersistenceController()
    let container: NSPersistentContainer

    init(inMemory: Bool = false) {
        container = NSPersistentContainer(name: "AlertCoach")
        if inMemory { container.persistentStoreDescriptions.first?.url = URL(fileURLWithPath: "/dev/null") }
        container.loadPersistentStores { _, error in
            if let error { assertionFailure("Core Data failed: \(error.localizedDescription)") }
        }
        container.viewContext.automaticallyMergesChangesFromParent = true
        container.viewContext.mergePolicy = NSMergeByPropertyObjectTrumpMergePolicy
    }

    func loadAlerts() -> [TradeAlert] {
        let request = NSFetchRequest<NSManagedObject>(entityName: "CachedAlertEntity")
        request.sortDescriptors = [NSSortDescriptor(key: "armedAt", ascending: false)]
        return (try? container.viewContext.fetch(request))?.compactMap { object in
            guard let data = object.value(forKey: "json") as? Data else { return nil }
            return try? JSONDecoder().decode(TradeAlert.self, from: data)
        } ?? []
    }

    func replace(with alerts: [TradeAlert]) {
        let context = container.newBackgroundContext()
        context.performAndWait {
            let request = NSFetchRequest<NSFetchRequestResult>(entityName: "CachedAlertEntity")
            try? context.execute(NSBatchDeleteRequest(fetchRequest: request))
            let encoder = JSONEncoder()
            for alert in alerts {
                guard let entity = NSEntityDescription.insertNewObject(forEntityName: "CachedAlertEntity", into: context) as NSManagedObject?,
                      let data = try? encoder.encode(alert) else { continue }
                entity.setValue(alert.id, forKey: "id")
                entity.setValue(alert.status, forKey: "status")
                entity.setValue(alert.armedAt, forKey: "armedAt")
                entity.setValue(data, forKey: "json")
            }
            try? context.save()
        }
    }
}
