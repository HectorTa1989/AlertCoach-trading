package app.alertcoach.mobile.data.model

import androidx.room.Entity
import androidx.room.PrimaryKey
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class AnalysisDto(
    val setup_quality: String,
    val take_trade: Boolean,
    val reasoning: String,
    val key_risk: String,
    val slippage_note: String?,
    val created_at: String,
)

@JsonClass(generateAdapter = true)
data class AlertDto(
    val id: String,
    val user_id: String,
    val ticker: String,
    val trigger_price: Double,
    val trigger_condition: String,
    val entry_price: Double,
    val stop_price: Double,
    val target_price_1r: Double,
    val target_price_2r: Double,
    val direction: String,
    val strategy_tag: String,
    val thesis: String,
    val rules: String?,
    val timeframe: String,
    val status: String,
    val armed_at: String,
    val fired_at: String?,
    val fired_price: Double?,
    val expires_at: String?,
    val webhook_source: String,
    val live_price: Double?,
    val trade_taken: Boolean?,
    val actual_entry: Double?,
    val actual_exit: Double?,
    val actual_pnl: Double?,
    val r_multiple: Double?,
    val outcome_notes: String?,
    val skipped_reason: String?,
    val analysis: AnalysisDto?,
)

@Entity(tableName = "alerts")
data class CachedAlert(
    @PrimaryKey val id: String,
    val json: String,
    val status: String,
    val armedAt: String,
)

@JsonClass(generateAdapter = true)
data class AlertInput(
    val ticker: String,
    val trigger_price: Double,
    val trigger_condition: String,
    val entry_price: Double,
    val stop_price: Double,
    val target_price_1r: Double,
    val target_price_2r: Double,
    val direction: String,
    val strategy_tag: String,
    val thesis: String,
    val rules: String?,
    val timeframe: String,
    val expires_at: String?,
    val webhook_source: String,
)

@JsonClass(generateAdapter = true)
data class OutcomeInput(
    val trade_taken: Boolean,
    val actual_entry: Double? = null,
    val actual_exit: Double? = null,
    val outcome_notes: String? = null,
    val skipped_reason: String? = null,
)

@JsonClass(generateAdapter = true)
data class DeviceInput(val platform: String = "android", val token: String)

@JsonClass(generateAdapter = true)
data class StatsDto(
    val alerts_armed: Int,
    val alerts_fired: Int,
    val hit_rate: Double,
    val trades_taken: Int,
    val trades_skipped: Int,
    val win_rate: Double,
    val average_r: Double,
    val expectancy_r: Double,
    val skipped_reasons: Map<String, Int>,
    val strategy_breakdown: Map<String, Map<String, Double>>,
)

