package app.alertcoach.mobile.ui.stats

import android.app.Activity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@Composable
fun StatsScreen(viewModel: StatsViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val activity = LocalContext.current as Activity
    Column(
        Modifier.fillMaxSize().padding(20.dp).verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("Alert expectancy", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Black)
        Text("Measure the quality of your alert process—not just P&L.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        when {
            state.loading -> CircularProgressIndicator()
            state.stats == null -> Card {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("PRO STATS", color = MaterialTheme.colorScheme.primary)
                    Text(state.error ?: "Upgrade to unlock outcome analytics.")
                    androidx.compose.material3.Button(onClick = { viewModel.upgrade(activity) }) { Text("Unlock Pro · $6.99/mo") }
                }
            }
            else -> with(state.stats!!) {
                Stat("Alerts armed", alerts_armed.toString())
                Stat("Alerts fired", "$alerts_fired · ${(hit_rate * 100).toInt()}% hit rate")
                Stat("Trades taken", trades_taken.toString())
                Stat("Trades skipped", trades_skipped.toString())
                Stat("Win rate", "${(win_rate * 100).toInt()}%")
                Stat("Average R", "${"%.2f".format(average_r)}R")
                Card { Column(Modifier.fillMaxWidth().padding(20.dp)) { Text("EXPECTANCY", color = MaterialTheme.colorScheme.primary); Text("${"%+.2f".format(expectancy_r)}R", style = MaterialTheme.typography.displaySmall, fontWeight = FontWeight.Black) } }
                if (skipped_reasons.isNotEmpty()) {
                    Text("Top skipped reasons", style = MaterialTheme.typography.titleMedium)
                    skipped_reasons.entries.sortedByDescending { it.value }.forEach { Text("• ${it.key} — ${it.value}") }
                }
                if (strategy_breakdown.isNotEmpty()) {
                    Text("Strategy breakdown", style = MaterialTheme.typography.titleMedium)
                    strategy_breakdown.forEach { (name, values) -> Text("${name.replaceFirstChar(Char::uppercase)} · ${((values["win_rate"] ?: 0.0) * 100).toInt()}% win · ${"%.2f".format(values["average_r"] ?: 0.0)}R") }
                }
            }
        }
    }
}

@Composable
private fun Stat(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(value, fontWeight = FontWeight.Bold)
    }
}
