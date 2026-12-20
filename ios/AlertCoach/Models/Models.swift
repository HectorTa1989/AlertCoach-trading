import Foundation

struct AlertAnalysis: Codable, Equatable {
    let setupQuality: String
    let takeTrade: Bool
    let reasoning: String
    let keyRisk: String
    let slippageNote: String?
    let createdAt: String

    enum CodingKeys: String, CodingKey {
        case setupQuality = "setup_quality", takeTrade = "take_trade", reasoning
        case keyRisk = "key_risk", slippageNote = "slippage_note", createdAt = "created_at"
    }
}

struct TradeAlert: Codable, Identifiable, Equatable {
    let id: String
    let userID: String
    let ticker: String
    let triggerPrice: Double
    let triggerCondition: String
    let entryPrice: Double
    let stopPrice: Double
    let targetPrice1R: Double
    let targetPrice2R: Double
    let direction: String
    let strategyTag: String
    let thesis: String
    let rules: String?
    let timeframe: String
    let status: String
    let armedAt: String
    let firedAt: String?
    let firedPrice: Double?
    let expiresAt: String?
    let webhookSource: String
    let livePrice: Double?
    let tradeTaken: Bool?
    let actualEntry: Double?
    let actualExit: Double?
    let actualPnl: Double?
    let rMultiple: Double?
    let outcomeNotes: String?
    let skippedReason: String?
    let analysis: AlertAnalysis?

    enum CodingKeys: String, CodingKey {
        case id, ticker, direction, thesis, rules, timeframe, status, analysis
        case userID = "user_id", triggerPrice = "trigger_price", triggerCondition = "trigger_condition"
        case entryPrice = "entry_price", stopPrice = "stop_price"
        case targetPrice1R = "target_price_1r", targetPrice2R = "target_price_2r"
        case strategyTag = "strategy_tag", armedAt = "armed_at", firedAt = "fired_at"
        case firedPrice = "fired_price", expiresAt = "expires_at", webhookSource = "webhook_source"
        case livePrice = "live_price", tradeTaken = "trade_taken", actualEntry = "actual_entry"
        case actualExit = "actual_exit", actualPnl = "actual_pnl", rMultiple = "r_multiple"
        case outcomeNotes = "outcome_notes", skippedReason = "skipped_reason"
    }
}

struct AlertInput: Encodable {
    let ticker: String
    let triggerPrice: Double
    let triggerCondition: String
    let entryPrice: Double
    let stopPrice: Double
    let targetPrice1R: Double
    let targetPrice2R: Double
    let direction: String
    let strategyTag: String
    let thesis: String
    let rules: String?
    let timeframe: String
    let expiresAt: String?
    let webhookSource: String

    enum CodingKeys: String, CodingKey {
        case ticker, direction, thesis, rules, timeframe
        case triggerPrice = "trigger_price", triggerCondition = "trigger_condition"
        case entryPrice = "entry_price", stopPrice = "stop_price"
        case targetPrice1R = "target_price_1r", targetPrice2R = "target_price_2r"
        case strategyTag = "strategy_tag", expiresAt = "expires_at", webhookSource = "webhook_source"
    }
}

struct OutcomeInput: Encodable {
    let tradeTaken: Bool
    let actualEntry: Double?
    let actualExit: Double?
    let outcomeNotes: String?
    let skippedReason: String?

    enum CodingKeys: String, CodingKey {
        case tradeTaken = "trade_taken", actualEntry = "actual_entry", actualExit = "actual_exit"
        case outcomeNotes = "outcome_notes", skippedReason = "skipped_reason"
    }
}

struct Stats: Decodable {
    let alertsArmed, alertsFired, tradesTaken, tradesSkipped: Int
    let hitRate, winRate, averageR, expectancyR: Double
    let skippedReasons: [String: Int]
    let strategyBreakdown: [String: [String: Double]]

    enum CodingKeys: String, CodingKey {
        case alertsArmed = "alerts_armed", alertsFired = "alerts_fired", tradesTaken = "trades_taken"
        case tradesSkipped = "trades_skipped", hitRate = "hit_rate", winRate = "win_rate"
        case averageR = "average_r", expectancyR = "expectancy_r"
        case skippedReasons = "skipped_reasons", strategyBreakdown = "strategy_breakdown"
    }
}

struct User: Codable {
    let id, email, plan, webhookToken: String
    enum CodingKeys: String, CodingKey { case id, email, plan; case webhookToken = "webhook_token" }
}

struct Session: Codable {
    let accessToken: String
    let user: User
}

struct AuthResponse: Decodable {
    let accessToken: String
    let user: User
    enum CodingKeys: String, CodingKey { case accessToken = "access_token", user }
}

