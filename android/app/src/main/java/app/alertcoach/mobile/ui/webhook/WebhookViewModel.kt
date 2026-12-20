package app.alertcoach.mobile.ui.webhook

import android.app.Activity
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.alertcoach.mobile.data.remote.AlertCoachApi
import app.alertcoach.mobile.billing.BillingManager
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

@HiltViewModel
class WebhookViewModel @Inject constructor(
    private val api: AlertCoachApi,
    private val billingManager: BillingManager,
) : ViewModel() {
    private val _status = MutableStateFlow<String?>(null)
    val status: StateFlow<String?> = _status.asStateFlow()
    fun test() = viewModelScope.launch {
        _status.value = "Testing…"
        _status.value = runCatching { api.testWebhook().status }.getOrElse { it.message ?: "Test failed" }
    }
    fun upgrade(activity: Activity) = billingManager.purchasePro(activity) { _status.value = it }
}
