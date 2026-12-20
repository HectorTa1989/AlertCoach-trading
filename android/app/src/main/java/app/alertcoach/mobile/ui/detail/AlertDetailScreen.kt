package app.alertcoach.mobile.ui.detail

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import app.alertcoach.mobile.data.model.AlertDto
import app.alertcoach.mobile.data.model.OutcomeInput
import app.alertcoach.mobile.ui.theme.Danger
import app.alertcoach.mobile.ui.theme.Success

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AlertDetailScreen(onBack: () -> Unit, viewModel: AlertDetailViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    var dialog by remember { mutableStateOf<String?>(null) }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(state.alert?.let { "${it.ticker} · ${it.status.uppercase()}" } ?: "Alert") },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
            )
        },
    ) { padding ->
        when {
            state.loading -> CircularProgressIndicator(Modifier.padding(padding).padding(24.dp))
            state.error != null && state.alert == null -> Text(state.error!!, modifier = Modifier.padding(padding).padding(24.dp), color = MaterialTheme.colorScheme.error)
            state.alert != null -> DetailContent(state.alert!!, Modifier.padding(padding)) { dialog = it }
        }
    }
    if (dialog != null) {
        OutcomeDialog(
            kind = dialog!!,
            alert = state.alert!!,
            saving = state.saving,
            onDismiss = { dialog = null },
            onSave = { viewModel.log(it); dialog = null },
        )
    }
}

@Composable
private fun DetailContent(alert: AlertDto, modifier: Modifier, onLog: (String) -> Unit) {
    Column(
        modifier.fillMaxSize().padding(20.dp).verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
            Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("TRIGGER", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                Text("$${money(alert.fired_price ?: alert.trigger_price)}", style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Black)
                Text("${alert.trigger_condition} $${money(alert.trigger_price)} · Live $${money(alert.live_price ?: alert.fired_price ?: alert.trigger_price)}")
            }
        }
        Text("YOUR PLAN", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
        KeyValue("Direction", alert.direction.uppercase())
        KeyValue("Entry / Stop", "$${money(alert.entry_price)}  /  $${money(alert.stop_price)}")
        KeyValue("Targets", "$${money(alert.target_price_1r)}  /  $${money(alert.target_price_2r)}")
        KeyValue("Risk per share", "$${money(kotlin.math.abs(alert.entry_price - alert.stop_price))}")
        Card {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("THESIS", style = MaterialTheme.typography.labelLarge)
                Text(alert.thesis)
                if (!alert.rules.isNullOrBlank()) {
                    Text("ONLY TAKE IF", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(alert.rules)
                }
            }
        }
        Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("AI ASSESSMENT · PRO", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                val analysis = alert.analysis
                if (analysis == null) {
                    Text(if (alert.status == "fired") "Assessment is being prepared. Pull back shortly." else "Available after a Pro alert fires.")
                } else {
                    Text(analysis.setup_quality.uppercase(), style = MaterialTheme.typography.headlineSmall, color = if (analysis.take_trade) Success else Danger, fontWeight = FontWeight.Black)
                    Text(if (analysis.take_trade) "RECOMMENDATION: TAKE THE TRADE" else "RECOMMENDATION: DO NOT TAKE")
                    Text(analysis.reasoning)
                    Text("Key risk: ${analysis.key_risk}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    analysis.slippage_note?.let { Text(it, color = Danger) }
                }
            }
        }
        if (alert.status == "fired") {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(onClick = { onLog("taken") }, modifier = Modifier.weight(1f)) { Text("Took trade") }
                OutlinedButton(onClick = { onLog("skipped") }, modifier = Modifier.weight(1f)) { Text("Skipped") }
            }
        }
        if (alert.status == "logged") {
            Text("OUTCOME LOGGED", color = Success, fontWeight = FontWeight.Bold)
            alert.r_multiple?.let { Text("${"%.2f".format(it)}R achieved", style = MaterialTheme.typography.headlineSmall) }
            alert.outcome_notes?.let { Text(it) }
        }
    }
}

@Composable
private fun KeyValue(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(value, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun OutcomeDialog(
    kind: String,
    alert: AlertDto,
    saving: Boolean,
    onDismiss: () -> Unit,
    onSave: (OutcomeInput) -> Unit,
) {
    var entry by remember { mutableStateOf(alert.entry_price.toString()) }
    var exit by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var reason by remember { mutableStateOf("") }
    val taken = kind == "taken"
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (taken) "Log the trade" else "Why did you skip?") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (taken) {
                    OutlinedTextField(entry, { entry = it }, label = { Text("Actual entry") })
                    OutlinedTextField(exit, { exit = it }, label = { Text("Actual exit · blank if open") })
                    OutlinedTextField(notes, { notes = it }, label = { Text("Notes") })
                } else {
                    OutlinedTextField(reason, { reason = it }, label = { Text("Missed entry, low volume…") })
                    OutlinedTextField(notes, { notes = it }, label = { Text("Notes") })
                }
            }
        },
        confirmButton = {
            Button(
                enabled = !saving && ((taken && entry.toDoubleOrNull() != null) || (!taken && reason.isNotBlank())),
                onClick = {
                    onSave(
                        OutcomeInput(
                            trade_taken = taken,
                            actual_entry = entry.toDoubleOrNull().takeIf { taken },
                            actual_exit = exit.toDoubleOrNull().takeIf { taken },
                            outcome_notes = notes.ifBlank { null },
                            skipped_reason = reason.ifBlank { null },
                        )
                    )
                },
            ) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

private fun money(value: Double): String = "%.2f".format(value)
