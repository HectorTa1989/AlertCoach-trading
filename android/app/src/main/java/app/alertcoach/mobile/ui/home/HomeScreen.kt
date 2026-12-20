package app.alertcoach.mobile.ui.home

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import app.alertcoach.mobile.data.model.AlertDto
import app.alertcoach.mobile.ui.theme.Danger
import app.alertcoach.mobile.ui.theme.Success

@Composable
fun HomeScreen(
    onNew: () -> Unit,
    onAlert: (String) -> Unit,
    viewModel: HomeViewModel = hiltViewModel(),
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val armed = state.alerts.filter { it.status == "armed" }
    val fired = state.alerts.filter { it.status == "fired" }
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 20.dp, bottom = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Column {
                    Text("AlertCoach", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Black)
                    Text("Trade the plan, not the impulse", color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Button(onClick = onNew) { Icon(Icons.Default.Add, null); Text("New") }
            }
        }
        if (state.refreshing && state.alerts.isEmpty()) item { CircularProgressIndicator() }
        state.error?.let { message ->
            item {
                Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) {
                    Column(Modifier.padding(16.dp)) {
                        Text(message, color = MaterialTheme.colorScheme.onErrorContainer)
                        OutlinedButton(onClick = viewModel::refresh, modifier = Modifier.padding(top = 8.dp)) { Text("Retry") }
                    }
                }
            }
        }
        item { SectionTitle("ARMED", armed.size) }
        if (armed.isEmpty()) item { EmptyCard("No armed alerts. Build the plan before the setup arrives.") }
        items(armed, key = { it.id }) { AlertCard(it, onAlert) }
        item { SectionTitle("FIRED", fired.size) }
        if (fired.isEmpty()) item { EmptyCard("Fired alerts will appear here until you log the outcome.") }
        items(fired, key = { it.id }) { AlertCard(it, onAlert) }
        item {
            val history = state.alerts.count { it.status in setOf("logged", "expired", "cancelled") }
            SectionTitle("HISTORY · PRO", history)
            Spacer(Modifier.height(32.dp))
        }
    }
}

@Composable
private fun SectionTitle(label: String, count: Int) {
    Text("$label ($count)", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
}

@Composable
private fun EmptyCard(text: String) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
        Text(text, modifier = Modifier.padding(18.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun AlertCard(alert: AlertDto, onAlert: (String) -> Unit) {
    val fired = alert.status == "fired"
    Card(
        modifier = Modifier.fillMaxWidth().clickable { onAlert(alert.id) },
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Default.NotificationsActive, null, tint = if (fired) Danger else MaterialTheme.colorScheme.primary)
                Text(
                    "  ${alert.ticker} ${alert.trigger_condition} $${"%.2f".format(alert.trigger_price)}",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
            }
            Text(
                "${alert.direction.uppercase()} · ${alert.strategy_tag.replaceFirstChar(Char::uppercase)} · ${alert.timeframe}",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text("Entry $${"%.2f".format(alert.entry_price)}  ·  Stop $${"%.2f".format(alert.stop_price)}")
            Text("Targets $${"%.2f".format(alert.target_price_1r)} / $${"%.2f".format(alert.target_price_2r)}")
            if (fired) {
                val assessment = alert.analysis?.let { "${it.setup_quality.uppercase()} · ${if (it.take_trade) "TAKE TRADE" else "HOLD"}" } ?: "Assessment pending"
                Text(assessment, color = if (alert.analysis?.take_trade == true) Success else MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                Button(onClick = { onAlert(alert.id) }) { Text("Review & log") }
            }
        }
    }
}

