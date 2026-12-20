package app.alertcoach.mobile.ui.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.AlertRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class AuthUiState(val loading: Boolean = false, val error: String? = null)

@HiltViewModel
class AuthViewModel @Inject constructor(private val repository: AlertRepository) : ViewModel() {
    private val _state = MutableStateFlow(AuthUiState())
    val state: StateFlow<AuthUiState> = _state.asStateFlow()

    fun authenticate(identityToken: String) = viewModelScope.launch {
        _state.value = AuthUiState(loading = true)
        _state.value = runCatching { repository.authenticateWithGoogle(identityToken) }
            .fold({ AuthUiState() }, { AuthUiState(error = it.message ?: "Sign-in failed") })
    }

    fun setError(message: String) { _state.value = AuthUiState(error = message) }
}

