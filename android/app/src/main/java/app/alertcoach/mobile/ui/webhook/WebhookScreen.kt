package app.alertcoach.mobile.ui.webhook

import android.app.Activity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import app.alertcoach.mobile.BuildConfig
import app.alertcoach.mobile.data.Session

@Composable
fun WebhookScreen(session: Session, viewModel: WebhookViewModel = hiltViewModel()) {
    val status by viewModel.status.collectAsStateWithLifecycle()
    val clipboard = LocalClipboardManager.current
    val activity = LocalContext.current as Activity
    val base = BuildConfig.API_BASE_URL.removeSuffix("/")
    val url = "$base/webhooks/alert/${session.webhookToken}"
    Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("TradingView webhook", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Black)
        Text("Available on Pro. Keep this URL private—it identifies your account.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        Card {
            Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(url, fontFamily = FontFamily.Monospace)
                OutlinedButton(onClick = { clipboard.setText(AnnotatedString(url)) }) { Icon(Icons.Default.ContentCopy, null); Text("Copy URL") }
            }
        }
        Text("1. Create or edit a TradingView alert.\n2. Paste the URL into Webhook URL.\n3. Paste this JSON into Message:")
        Card { Text("""{"ticker":"{{ticker}}","price":{{close}},"alert_name":"{{alert_name}}"}""", modifier = Modifier.padding(16.dp), fontFamily = FontFamily.Monospace) }
        Button(onClick = viewModel::test, modifier = Modifier.fillMaxWidth()) { Text("Test webhook") }
        OutlinedButton(onClick = { viewModel.upgrade(activity) }, modifier = Modifier.fillMaxWidth()) { Text("Unlock Pro · $6.99/mo") }
        status?.let { Text(it, color = MaterialTheme.colorScheme.primary) }
    }
}
