import XCTest
@testable import AlertCoach

final class TradeGeometryTests: XCTestCase {
    func testLongRiskTargets() {
        let entry = 100.0
        let stop = 96.0
        let risk = abs(entry - stop)
        XCTAssertEqual(entry + risk, 104.0)
        XCTAssertEqual(entry + risk * 2, 108.0)
    }

    func testShortRiskTargets() {
        let entry = 100.0
        let stop = 103.0
        let risk = abs(entry - stop)
        XCTAssertEqual(entry - risk, 97.0)
        XCTAssertEqual(entry - risk * 2, 94.0)
    }
}

