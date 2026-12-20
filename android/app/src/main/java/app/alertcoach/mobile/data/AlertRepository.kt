package app.alertcoach.mobile.data

import app.alertcoach.mobile.data.local.AlertDao
import app.alertcoach.mobile.data.model.AlertDto
import app.alertcoach.mobile.data.model.AlertInput
import app.alertcoach.mobile.data.model.CachedAlert
import app.alertcoach.mobile.data.model.OutcomeInput
import app.alertcoach.mobile.data.model.StatsDto
import app.alertcoach.mobile.data.remote.AlertCoachApi
import app.alertcoach.mobile.data.remote.AuthInput
import com.squareup.moshi.Moshi
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

@Singleton
class AlertRepository @Inject constructor(
    private val api: AlertCoachApi,
    private val dao: AlertDao,
    private val sessionStore: SessionStore,
    moshi: Moshi,
) {
    private val adapter = moshi.adapter(AlertDto::class.java)

    val alerts: Flow<List<AlertDto>> = dao.observeAll().map { cached ->
        cached.mapNotNull { adapter.fromJson(it.json) }
    }

    suspend fun authenticateWithGoogle(identityToken: String) {
        val response = api.googleAuth(AuthInput(identityToken))
        sessionStore.save(
            Session(
                token = response.access_token,
                userId = response.user.id,
                email = response.user.email,
                plan = response.user.plan,
                webhookToken = response.user.webhook_token,
            )
        )
    }

    suspend fun refresh(): List<AlertDto> {
        val remote = api.alerts()
        dao.upsertAll(remote.map { CachedAlert(it.id, adapter.toJson(it), it.status, it.armed_at) })
        if (remote.isEmpty()) dao.clear() else dao.deleteMissing(remote.map { it.id })
        return remote
    }

    suspend fun get(id: String): AlertDto {
        val value = api.alert(id)
        dao.upsertAll(listOf(CachedAlert(value.id, adapter.toJson(value), value.status, value.armed_at)))
        return value
    }

    suspend fun create(input: AlertInput) = api.createAlert(input).also { refresh() }
    suspend fun update(id: String, input: AlertInput) = api.updateAlert(id, input).also { refresh() }
    suspend fun cancel(id: String) = api.cancelAlert(id).also { refresh() }
    suspend fun fire(id: String) = api.fireAlert(id).also { refresh() }
    suspend fun log(id: String, input: OutcomeInput) = api.logOutcome(id, input).also { refresh() }
    suspend fun stats(): StatsDto = api.stats()
    suspend fun quote(ticker: String): Double = api.quote(ticker).price
}
