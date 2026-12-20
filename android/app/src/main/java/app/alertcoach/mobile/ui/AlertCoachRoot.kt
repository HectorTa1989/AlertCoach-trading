package app.alertcoach.mobile.ui

import android.net.Uri
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.BarChart
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Link
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import app.alertcoach.mobile.data.SessionStore
import app.alertcoach.mobile.ui.auth.LoginScreen
import app.alertcoach.mobile.ui.create.CreateAlertScreen
import app.alertcoach.mobile.ui.detail.AlertDetailScreen
import app.alertcoach.mobile.ui.home.HomeScreen
import app.alertcoach.mobile.ui.stats.StatsScreen
import app.alertcoach.mobile.ui.webhook.WebhookScreen
import javax.inject.Inject

class RootSession @Inject constructor(val store: SessionStore)

@Composable
fun AlertCoachRoot(
    deepLink: Uri?,
    onDeepLinkHandled: () -> Unit,
    sessionStore: SessionStore = hiltViewModel<RootViewModel>().sessionStore,
) {
    val session by sessionStore.session.collectAsStateWithLifecycle(initialValue = null)
    if (session == null) {
        LoginScreen()
        return
    }
    val nav = rememberNavController()
    val entry by nav.currentBackStackEntryAsState()
    val bottomRoutes = listOf("home", "stats", "webhook")
    LaunchedEffect(deepLink) {
        val id = deepLink?.pathSegments?.firstOrNull()
        if (id != null) {
            nav.navigate("detail/$id")
            onDeepLinkHandled()
        }
    }
    Scaffold(
        bottomBar = {
            if (entry?.destination?.route in bottomRoutes) {
                NavigationBar {
                    listOf(
                        Triple("home", "Alerts", Icons.Default.Home),
                        Triple("stats", "Stats", Icons.Default.BarChart),
                        Triple("webhook", "Webhook", Icons.Default.Link),
                    ).forEach { (route, label, icon) ->
                        NavigationBarItem(
                            selected = entry?.destination?.route == route,
                            onClick = {
                                nav.navigate(route) {
                                    popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            },
                            icon = { Icon(icon, contentDescription = label) },
                            label = { Text(label) },
                        )
                    }
                }
            }
        },
    ) { padding ->
        NavHost(navController = nav, startDestination = "home", modifier = Modifier.padding(padding)) {
            composable("home") { HomeScreen(onNew = { nav.navigate("create") }, onAlert = { nav.navigate("detail/$it") }) }
            composable("create") { CreateAlertScreen(onDone = { nav.popBackStack() }) }
            composable("detail/{id}") { AlertDetailScreen(onBack = { nav.popBackStack() }) }
            composable("stats") { StatsScreen() }
            composable("webhook") { WebhookScreen(session = session!!) }
        }
    }
}

