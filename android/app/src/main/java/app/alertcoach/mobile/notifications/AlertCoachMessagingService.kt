package app.alertcoach.mobile.notifications

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Intent
import android.content.pm.PackageManager
import androidx.core.app.ActivityCompat
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.net.toUri
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.workDataOf
import app.alertcoach.mobile.MainActivity
import app.alertcoach.mobile.R
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class AlertCoachMessagingService : FirebaseMessagingService() {
    override fun onNewToken(token: String) {
        val work = OneTimeWorkRequestBuilder<DeviceRegistrationWorker>()
            .setInputData(workDataOf(DeviceRegistrationWorker.KEY_TOKEN to token))
            .build()
        WorkManager.getInstance(this).enqueue(work)
    }

    override fun onMessageReceived(message: RemoteMessage) {
        val manager = getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(
            NotificationChannel(CHANNEL_ID, "Trade alerts", NotificationManager.IMPORTANCE_HIGH)
        )
        val alertId = message.data["alert_id"] ?: return
        val intent = Intent(
            Intent.ACTION_VIEW,
            "alertcoach://alerts/$alertId".toUri(),
            this,
            MainActivity::class.java,
        ).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val pending = PendingIntent.getActivity(
            this,
            alertId.hashCode(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentTitle(message.notification?.title ?: "AlertCoach")
            .setContentText(message.notification?.body ?: "Your alert fired. Review your plan.")
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(pending)
            .build()
        if (ActivityCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) {
            NotificationManagerCompat.from(this).notify(alertId.hashCode(), notification)
        }
    }

    companion object { private const val CHANNEL_ID = "trade_alerts" }
}

