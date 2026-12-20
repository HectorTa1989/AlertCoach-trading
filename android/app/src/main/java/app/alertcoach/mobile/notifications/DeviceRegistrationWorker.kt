package app.alertcoach.mobile.notifications

import android.content.Context
import androidx.hilt.work.HiltWorker
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import app.alertcoach.mobile.data.model.DeviceInput
import app.alertcoach.mobile.data.remote.AlertCoachApi
import dagger.assisted.Assisted
import dagger.assisted.AssistedInject

@HiltWorker
class DeviceRegistrationWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val api: AlertCoachApi,
) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val token = inputData.getString(KEY_TOKEN) ?: return Result.failure()
        return runCatching { api.registerDevice(DeviceInput(token = token)) }
            .fold(onSuccess = { Result.success() }, onFailure = { Result.retry() })
    }

    companion object { const val KEY_TOKEN = "token" }
}

