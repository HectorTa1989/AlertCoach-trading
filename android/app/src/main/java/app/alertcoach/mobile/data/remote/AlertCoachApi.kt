package app.alertcoach.mobile.data.remote

import app.alertcoach.mobile.data.model.AlertDto
import app.alertcoach.mobile.data.model.AlertInput
import app.alertcoach.mobile.data.model.DeviceInput
import app.alertcoach.mobile.data.model.OutcomeInput
import app.alertcoach.mobile.data.model.StatsDto
import com.squareup.moshi.JsonClass
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path
import retrofit2.http.Query

@JsonClass(generateAdapter = true)
data class AuthInput(val identity_token: String)

@JsonClass(generateAdapter = true)
data class UserDto(val id: String, val email: String, val plan: String, val webhook_token: String)

@JsonClass(generateAdapter = true)
data class AuthResponse(val access_token: String, val token_type: String, val user: UserDto)

@JsonClass(generateAdapter = true)
data class MessageResponse(val status: String)

@JsonClass(generateAdapter = true)
data class FireInput(val price: Double? = null)

@JsonClass(generateAdapter = true)
data class QuoteDto(val ticker: String, val price: Double)

interface AlertCoachApi {
    @POST("auth/google")
    suspend fun googleAuth(@Body input: AuthInput): AuthResponse

    @GET("alerts")
    suspend fun alerts(@Query("status") status: String? = null): List<AlertDto>

    @GET("alerts/{id}")
    suspend fun alert(@Path("id") id: String): AlertDto

    @POST("alerts")
    suspend fun createAlert(@Body input: AlertInput): AlertDto

    @PUT("alerts/{id}")
    suspend fun updateAlert(@Path("id") id: String, @Body input: AlertInput): AlertDto

    @DELETE("alerts/{id}")
    suspend fun cancelAlert(@Path("id") id: String): MessageResponse

    @POST("alerts/{id}/fire")
    suspend fun fireAlert(@Path("id") id: String, @Body input: FireInput = FireInput()): MessageResponse

    @POST("alerts/{id}/log-outcome")
    suspend fun logOutcome(@Path("id") id: String, @Body input: OutcomeInput): AlertDto

    @GET("stats")
    suspend fun stats(): StatsDto

    @GET("market/quote/{ticker}")
    suspend fun quote(@Path("ticker") ticker: String): QuoteDto

    @POST("devices/register")
    suspend fun registerDevice(@Body input: DeviceInput): MessageResponse

    @POST("webhooks/test")
    suspend fun testWebhook(): MessageResponse
}
