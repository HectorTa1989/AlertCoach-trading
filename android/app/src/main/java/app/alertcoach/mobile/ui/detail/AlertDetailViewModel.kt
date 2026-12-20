package app.alertcoach.mobile.ui.detail

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.AlertRepository
import app.alertcoach.mobile.data.model.AlertDto
import app.alertcoach.mobile.data.model.OutcomeInput
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class DetailUiState(val alert: AlertDto? = null, val loading: Boolean = true, val saving: Boolean = false, val error: String? = null)

@HiltViewModel
class AlertDetailViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val repository: AlertRepository,
) : ViewModel() {
    private val id: String = checkNotNull(savedStateHandle["id"])
    private val _state = MutableStateFlow(DetailUiState())
    val state: StateFlow<DetailUiState> = _state.asStateFlow()

    init { load() }

    fun load() = viewModelScope.launch {
        _state.value = _state.value.copy(loading = true, error = null)
        _state.value = runCatching { repository.get(id) }.fold(
            { DetailUiState(alert = it, loading = false) },
            { DetailUiState(loading = false, error = it.message ?: "Could not load alert") },
        )
    }

    fun log(input: OutcomeInput) = viewModelScope.launch {
        _state.value = _state.value.copy(saving = true, error = null)
        _state.value = runCatching { repository.log(id, input) }.fold(
            { DetailUiState(alert = it, loading = false) },
            { _state.value.copy(saving = false, error = it.message ?: "Could not save outcome") },
        )
    }
}

