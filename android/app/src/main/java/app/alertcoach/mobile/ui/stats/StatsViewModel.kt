package app.alertcoach.mobile.ui.stats

import android.app.Activity
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.AlertRepository
import app.alertcoach.mobile.data.model.StatsDto
import app.alertcoach.mobile.billing.BillingManager
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class StatsUiState(val stats: StatsDto? = null, val loading: Boolean = true, val error: String? = null)

@HiltViewModel
class StatsViewModel @Inject constructor(
    private val repository: AlertRepository,
    private val billingManager: BillingManager,
) : ViewModel() {
    private val _state = MutableStateFlow(StatsUiState())
    val state: StateFlow<StatsUiState> = _state.asStateFlow()
    init { viewModelScope.launch {
        _state.value = runCatching { repository.stats() }.fold(
            { StatsUiState(stats = it, loading = false) },
            { StatsUiState(loading = false, error = it.message ?: "Stats require AlertCoach Pro") },
        )
    } }

    fun upgrade(activity: Activity) {
        billingManager.purchasePro(activity) { message ->
            _state.value = _state.value.copy(error = message)
        }
    }
}
