package app.alertcoach.mobile.ui.create

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.AlertRepository
import app.alertcoach.mobile.data.model.AlertInput
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import java.time.Instant
import java.time.temporal.ChronoUnit
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class AlertDraft(
    val ticker: String = "",
    val condition: String = "above",
    val trigger: String = "",
    val source: String = "manual",
    val expiry: String = "3d",
    val direction: String = "long",
    val entry: String = "",
    val stop: String = "",
    val target1: String = "",
    val target2: String = "",
    val strategy: String = "breakout",
    val thesis: String = "",
    val rules: String = "",
    val timeframe: String = "daily",
)

data class CreateUiState(
    val step: Int = 1,
    val draft: AlertDraft = AlertDraft(),
    val saving: Boolean = false,
    val lookingUp: Boolean = false,
    val livePrice: Double? = null,
    val error: String? = null,
    val done: Boolean = false,
)

@HiltViewModel
class CreateAlertViewModel @Inject constructor(private val repository: AlertRepository) : ViewModel() {
    private val _state = MutableStateFlow(CreateUiState())
    val state: StateFlow<CreateUiState> = _state.asStateFlow()

    fun update(transform: (AlertDraft) -> AlertDraft) { _state.value = _state.value.copy(draft = transform(_state.value.draft), error = null) }
    fun next() {
        val draft = _state.value.draft
        if (draft.ticker.isBlank() || draft.trigger.toDoubleOrNull() == null) {
            _state.value = _state.value.copy(error = "Enter a ticker and valid trigger price")
        } else _state.value = _state.value.copy(step = 2, error = null)
    }
    fun back() { _state.value = _state.value.copy(step = 1, error = null) }

    fun lookup() = viewModelScope.launch {
        val ticker = _state.value.draft.ticker.trim()
        if (ticker.isBlank()) return@launch
        _state.value = _state.value.copy(lookingUp = true, error = null)
        _state.value = runCatching { repository.quote(ticker) }.fold(
            { _state.value.copy(lookingUp = false, livePrice = it) },
            { _state.value.copy(lookingUp = false, error = it.message ?: "Live price unavailable") },
        )
    }

    fun save() = viewModelScope.launch {
        val draft = _state.value.draft
        val entry = draft.entry.toDoubleOrNull()
        val stop = draft.stop.toDoubleOrNull()
        val one = draft.target1.toDoubleOrNull()
        val two = draft.target2.toDoubleOrNull()
        val validGeometry = if (draft.direction == "long") {
            stop != null && entry != null && one != null && two != null && stop < entry && entry < one && one <= two
        } else {
            stop != null && entry != null && one != null && two != null && stop > entry && entry > one && one >= two
        }
        if (!validGeometry || draft.thesis.length !in 10..280) {
            _state.value = _state.value.copy(error = "Check stop/entry/targets and write a 10–280 character thesis")
            return@launch
        }
        _state.value = _state.value.copy(saving = true, error = null)
        val input = AlertInput(
            ticker = draft.ticker.trim().uppercase(),
            trigger_price = draft.trigger.toDouble(),
            trigger_condition = draft.condition,
            entry_price = entry!!,
            stop_price = stop!!,
            target_price_1r = one!!,
            target_price_2r = two!!,
            direction = draft.direction,
            strategy_tag = draft.strategy,
            thesis = draft.thesis.trim(),
            rules = draft.rules.trim().ifBlank { null },
            timeframe = draft.timeframe,
            expires_at = when (draft.expiry) {
                "1d" -> Instant.now().plus(1, ChronoUnit.DAYS).toString()
                "3d" -> Instant.now().plus(3, ChronoUnit.DAYS).toString()
                "1w" -> Instant.now().plus(7, ChronoUnit.DAYS).toString()
                else -> null
            },
            webhook_source = draft.source,
        )
        _state.value = runCatching { repository.create(input) }.fold(
            { _state.value.copy(saving = false, done = true) },
            { _state.value.copy(saving = false, error = it.message ?: "Could not arm alert") },
        )
    }
}
