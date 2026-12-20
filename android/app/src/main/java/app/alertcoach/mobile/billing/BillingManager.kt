package app.alertcoach.mobile.billing

import android.app.Activity
import app.alertcoach.mobile.BuildConfig
import com.revenuecat.purchases.CustomerInfo
import com.revenuecat.purchases.Offerings
import com.revenuecat.purchases.PurchaseParams
import com.revenuecat.purchases.Purchases
import com.revenuecat.purchases.PurchasesError
import com.revenuecat.purchases.getCustomerInfoWith
import com.revenuecat.purchases.interfaces.LogInCallback
import com.revenuecat.purchases.interfaces.PurchaseCallback
import com.revenuecat.purchases.interfaces.ReceiveOfferingsCallback
import com.revenuecat.purchases.models.StoreTransaction
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow

@Singleton
class BillingManager @Inject constructor() {
    val isPro: Flow<Boolean> = callbackFlow {
        if (BuildConfig.REVENUECAT_API_KEY.isBlank()) {
            trySend(false)
            close()
            return@callbackFlow
        }
        Purchases.sharedInstance.getCustomerInfoWith(
            onError = { trySend(false) },
            onSuccess = { trySend(it.entitlements["pro"]?.isActive == true) },
        )
        awaitClose { }
    }

    fun identify(userId: String) {
        if (BuildConfig.REVENUECAT_API_KEY.isBlank()) return
        Purchases.sharedInstance.logIn(userId, object : LogInCallback {
            override fun onReceived(customerInfo: CustomerInfo, created: Boolean) = Unit
            override fun onError(error: com.revenuecat.purchases.PurchasesError) = Unit
        })
    }

    fun purchasePro(activity: Activity, onResult: (String) -> Unit) {
        if (BuildConfig.REVENUECAT_API_KEY.isBlank()) {
            onResult("Set REVENUECAT_ANDROID_API_KEY to enable purchases.")
            return
        }
        Purchases.sharedInstance.getOfferings(object : ReceiveOfferingsCallback {
            override fun onReceived(offerings: Offerings) {
                val selected = offerings.current?.monthly
                    ?: offerings.current?.availablePackages?.firstOrNull()
                if (selected == null) {
                    onResult("No Pro package is configured in RevenueCat.")
                    return
                }
                val params = PurchaseParams.Builder(activity, selected).build()
                Purchases.sharedInstance.purchase(params, object : PurchaseCallback {
                    override fun onCompleted(
                        storeTransaction: StoreTransaction,
                        customerInfo: CustomerInfo,
                    ) {
                        val active = customerInfo.entitlements["pro"]?.isActive == true
                        onResult(if (active) "Pro unlocked" else "Purchase completed; entitlement is syncing")
                    }

                    override fun onError(error: PurchasesError, userCancelled: Boolean) {
                        if (!userCancelled) onResult(error.message)
                    }
                })
            }

            override fun onError(error: PurchasesError) { onResult(error.message) }
        })
    }
}
