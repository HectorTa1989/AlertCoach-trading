package app.alertcoach.mobile.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.AlertRepository
import app.alertcoach.mobile.data.model.AlertDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

data class HomeUiState(
    val alerts: List<AlertDto> = emptyList(),
    val refreshing: Boolean = true,
    val error: String? = null,
)

@HiltViewModel
class HomeViewModel @Inject constructor(private val repository: AlertRepository) : ViewModel() {
    private val loading = MutableStateFlow(true)
    private val error = MutableStateFlow<String?>(null)
    val state: StateFlow<HomeUiState> = combine(repository.alerts, loading, error) { alerts, busy, message ->
        HomeUiState(alerts, busy, message)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), HomeUiState())

    init { refresh() }

    fun refresh() = viewModelScope.launch {
        loading.value = true
        error.value = null
        runCatching { repository.refresh() }.onFailure { error.value = it.message ?: "Could not refresh alerts" }
        loading.value = false
    }
}

