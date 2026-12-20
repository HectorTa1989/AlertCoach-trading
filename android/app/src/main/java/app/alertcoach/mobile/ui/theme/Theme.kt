package app.alertcoach.mobile.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val Amber = Color(0xFFF59E0B)
val Ink = Color(0xFF09090B)
val Surface = Color(0xFF18181B)
val Muted = Color(0xFFA1A1AA)
val Success = Color(0xFF34D399)
val Danger = Color(0xFFFB7185)

private val AlertCoachColors = darkColorScheme(
    primary = Amber,
    onPrimary = Ink,
    background = Ink,
    onBackground = Color(0xFFFAFAFA),
    surface = Surface,
    onSurface = Color(0xFFFAFAFA),
    surfaceVariant = Color(0xFF27272A),
    onSurfaceVariant = Muted,
    error = Danger,
)

@Composable
fun AlertCoachTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = AlertCoachColors, content = content)
}

