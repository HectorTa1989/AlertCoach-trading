package app.alertcoach.mobile.ui.create

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CreateAlertScreen(onDone: () -> Unit, viewModel: CreateAlertViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    LaunchedEffect(state.done) { if (state.done) onDone() }
    Scaffold(topBar = { TopAppBar(title = { Text("New alert · ${state.step}/2") }) }) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(20.dp).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            if (state.step == 1) TriggerStep(state, viewModel::update, viewModel::lookup)
            else PlanStep(state.draft, viewModel::update)
            state.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                if (state.step == 2) OutlinedButton(onClick = viewModel::back, modifier = Modifier.weight(1f)) { Text("Back") }
                Button(
                    onClick = { if (state.step == 1) viewModel.next() else viewModel.save() },
                    enabled = !state.saving,
                    modifier = Modifier.weight(1f),
                ) { Text(if (state.step == 1) "Build the plan" else if (state.saving) "Arming…" else "Arm alert") }
            }
        }
    }
}

@Composable
private fun TriggerStep(state: CreateUiState, update: ((AlertDraft) -> AlertDraft) -> Unit, lookup: () -> Unit) {
    val draft = state.draft
    Text("THE TRIGGER", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
    Text("What should bring this setup back to your attention?", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
    OutlinedTextField(draft.ticker, { update { d -> d.copy(ticker = it) } }, label = { Text("Ticker") }, singleLine = true, modifier = Modifier.fillMaxWidth())
    OutlinedButton(onClick = lookup, enabled = !state.lookingUp && draft.ticker.isNotBlank()) {
        Text(state.livePrice?.let { "Live: $${"%.2f".format(it)}" } ?: if (state.lookingUp) "Checking…" else "Check live price")
    }
    ChoiceRow(listOf("above", "below", "crosses"), draft.condition) { update { d -> d.copy(condition = it) } }
    PriceField("Trigger price", draft.trigger) { update { d -> d.copy(trigger = it) } }
    Text("SOURCE", style = MaterialTheme.typography.labelLarge)
    ChoiceRow(listOf("manual", "tradingview"), draft.source) { update { d -> d.copy(source = it) } }
    if (draft.source == "tradingview") Text("TradingView webhooks require Pro.", color = MaterialTheme.colorScheme.primary)
    Text("EXPIRES", style = MaterialTheme.typography.labelLarge)
    ChoiceRow(listOf("1d", "3d", "1w", "never"), draft.expiry) { update { d -> d.copy(expiry = it) } }
    if (draft.expiry == "never") Text("Never expires requires Pro.", color = MaterialTheme.colorScheme.primary)
}

@Composable
private fun PlanStep(draft: AlertDraft, update: ((AlertDraft) -> AlertDraft) -> Unit) {
    Text("YOUR PLAN", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
    Text("Decide now. Execute calmly later.", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
    ChoiceRow(listOf("long", "short"), draft.direction) { update { d -> d.copy(direction = it) } }
    PriceField("Entry", draft.entry) { value ->
        update { d ->
            val entry = value.toDoubleOrNull()
            val stop = d.stop.toDoubleOrNull()
            val risk = if (entry != null && stop != null) kotlin.math.abs(entry - stop) else null
            d.copy(
                entry = value,
                target1 = risk?.let { if (d.direction == "long") entry!! + it else entry!! - it }?.toString() ?: d.target1,
                target2 = risk?.let { if (d.direction == "long") entry!! + 2 * it else entry!! - 2 * it }?.toString() ?: d.target2,
            )
        }
    }
    PriceField("Stop", draft.stop) { value ->
        update { d ->
            val entry = d.entry.toDoubleOrNull()
            val stop = value.toDoubleOrNull()
            val risk = if (entry != null && stop != null) kotlin.math.abs(entry - stop) else null
            d.copy(
                stop = value,
                target1 = risk?.let { if (d.direction == "long") entry!! + it else entry!! - it }?.toString() ?: d.target1,
                target2 = risk?.let { if (d.direction == "long") entry!! + 2 * it else entry!! - 2 * it }?.toString() ?: d.target2,
            )
        }
    }
    PriceField("Target 1R", draft.target1) { update { d -> d.copy(target1 = it) } }
    PriceField("Target 2R", draft.target2) { update { d -> d.copy(target2 = it) } }
    ChoiceRow(listOf("breakout", "pullback", "reversal", "earnings", "custom"), draft.strategy) { update { d -> d.copy(strategy = it) } }
    OutlinedTextField(
        draft.thesis,
        { if (it.length <= 280) update { d -> d.copy(thesis = it) } },
        label = { Text("Why are you taking this trade?") },
        supportingText = { Text("${draft.thesis.length}/280 · required") },
        minLines = 3,
        modifier = Modifier.fillMaxWidth(),
    )
    OutlinedTextField(draft.rules, { update { d -> d.copy(rules = it) } }, label = { Text("Only take if…") }, minLines = 2, modifier = Modifier.fillMaxWidth())
    ChoiceRow(listOf("1h", "4h", "daily", "weekly"), draft.timeframe) { update { d -> d.copy(timeframe = it) } }
}

@Composable
private fun PriceField(label: String, value: String, onValue: (String) -> Unit) {
    OutlinedTextField(value, onValue, label = { Text(label) }, prefix = { Text("$") }, singleLine = true, modifier = Modifier.fillMaxWidth())
}

@Composable
private fun ChoiceRow(options: List<String>, selected: String, onSelect: (String) -> Unit) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEach { option ->
            FilterChip(selected = selected == option, onClick = { onSelect(option) }, label = { Text(option.replaceFirstChar(Char::uppercase)) })
        }
    }
}
