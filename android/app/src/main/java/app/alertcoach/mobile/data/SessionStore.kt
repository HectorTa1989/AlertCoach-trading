package app.alertcoach.mobile.data

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.sessionDataStore by preferencesDataStore(name = "session")

data class Session(val token: String, val userId: String, val email: String, val plan: String, val webhookToken: String)

@Singleton
class SessionStore @Inject constructor(@ApplicationContext private val context: Context) {
    private object Keys {
        val token = stringPreferencesKey("token")
        val userId = stringPreferencesKey("user_id")
        val email = stringPreferencesKey("email")
        val plan = stringPreferencesKey("plan")
        val webhookToken = stringPreferencesKey("webhook_token")
    }

    val session: Flow<Session?> = context.sessionDataStore.data.map { values ->
        val token = values[Keys.token] ?: return@map null
        Session(
            token = token,
            userId = values[Keys.userId].orEmpty(),
            email = values[Keys.email].orEmpty(),
            plan = values[Keys.plan] ?: "free",
            webhookToken = values[Keys.webhookToken].orEmpty(),
        )
    }

    suspend fun token(): String? = session.first()?.token

    suspend fun save(value: Session) {
        context.sessionDataStore.edit {
            it[Keys.token] = value.token
            it[Keys.userId] = value.userId
            it[Keys.email] = value.email
            it[Keys.plan] = value.plan
            it[Keys.webhookToken] = value.webhookToken
        }
    }

    suspend fun clear() = context.sessionDataStore.edit { it.clear() }
}

