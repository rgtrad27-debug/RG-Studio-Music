package com.musicorganizer.app

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Forward10
import androidx.compose.material.icons.filled.PauseCircleFilled
import androidx.compose.material.icons.filled.PlayCircleFilled
import androidx.compose.material.icons.filled.Replay10
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp

private fun formatPlaybackTime(ms: Long): String {
    val seconds = ms.coerceAtLeast(0L) / 1000L
    return if (seconds >= 3600L) "%d:%02d:%02d".format(seconds / 3600, (seconds % 3600) / 60, seconds % 60)
    else "%d:%02d".format(seconds / 60, seconds % 60)
}

@Composable
fun NowPlayingBar(vm: MusicViewModel) {
    val title = vm.nowTitle ?: return
    var dragging by remember(title) { mutableStateOf(false) }
    var dragValue by remember(title) { mutableFloatStateOf(0f) }
    val duration = vm.playbackDurationMs
    val shownPosition = if (dragging) dragValue.toLong() else vm.playbackPositionMs
    Surface(
        tonalElevation = 8.dp,
        color = MaterialTheme.colorScheme.surfaceVariant,
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(Modifier.fillMaxWidth().padding(start = 12.dp, end = 10.dp, top = 8.dp, bottom = 5.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Cover(vm.nowCover, 46)
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Text(title, maxLines = 1, overflow = TextOverflow.Ellipsis,
                        style = MaterialTheme.typography.labelLarge)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.size(7.dp).clip(CircleShape).background(
                            if (vm.isPlaying) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outline
                        ))
                        Spacer(Modifier.width(5.dp))
                        Text(if (vm.isPlaying) "TOCANDO AGORA" else "PAUSADO",
                            style = MaterialTheme.typography.labelSmall,
                            color = if (vm.isPlaying) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                if (vm.isPlaying) {
                    SpectrumBars(vm.spectrumBars, Modifier.width(48.dp).height(27.dp))
                    Spacer(Modifier.width(2.dp))
                }
                IconButton(onClick = { vm.skipBy(-10_000L) }, enabled = duration > 0L) {
                    Icon(Icons.Default.Replay10, "Voltar 10 segundos")
                }
                IconButton(onClick = { vm.togglePlay() }) {
                    Icon(if (vm.isPlaying) Icons.Default.PauseCircleFilled else Icons.Default.PlayCircleFilled,
                        "Tocar ou pausar", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(34.dp))
                }
                IconButton(onClick = { vm.skipBy(10_000L) }, enabled = duration > 0L) {
                    Icon(Icons.Default.Forward10, "Avançar 10 segundos")
                }
            }
            if (duration > 0L) {
                Slider(
                    value = (if (dragging) dragValue else vm.playbackPositionMs.toFloat()).coerceIn(0f, duration.toFloat()),
                    onValueChange = { dragging = true; dragValue = it },
                    onValueChangeFinished = { vm.seekTo(dragValue.toLong()); dragging = false },
                    valueRange = 0f..duration.toFloat(),
                    modifier = Modifier.fillMaxWidth().height(25.dp)
                )
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text(formatPlaybackTime(shownPosition), style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text("-${formatPlaybackTime((duration - shownPosition).coerceAtLeast(0L))}",
                        style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            } else {
                LinearProgressIndicator(Modifier.fillMaxWidth().height(2.dp))
            }
        }
    }
}
