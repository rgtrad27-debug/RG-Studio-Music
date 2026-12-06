from pathlib import Path
import re
root = Path('source/MusicOrganizer')
app = root / 'app/src/main/java/com/musicorganizer/app/App.kt'
s = app.read_text()
s = s.replace('import androidx.compose.foundation.layout.*\n', '''import androidx.compose.foundation.layout.*
import androidx.compose.foundation.Canvas
import androidx.compose.animation.core.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.geometry.Offset
''', 1)
now = '''@Composable
fun NowPlayingBar(vm: MusicViewModel) {
    val title = vm.nowTitle ?: return
    Surface(tonalElevation = 6.dp, color = MaterialTheme.colorScheme.surfaceVariant) {
        Row(Modifier.fillMaxWidth().height(68.dp).padding(horizontal = 10.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
            Cover(vm.nowCover, 48)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(title, maxLines = 1, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.labelLarge)
                Text(if (vm.isPlaying) "REPRODUZINDO AGORA" else "PAUSADO", style = MaterialTheme.typography.labelSmall,
                    color = if (vm.isPlaying) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (vm.isPlaying) {
                SpectrumBars(vm.spectrumBars, Modifier.width(76.dp).height(34.dp))
                Spacer(Modifier.width(6.dp))
            }
            IconButton(onClick = { vm.togglePlay() }) {
                Icon(if (vm.isPlaying) Icons.Default.Pause else Icons.Default.PlayArrow, "Tocar/Pausar", tint = MaterialTheme.colorScheme.primary)
            }
        }
    }
}
'''
s = re.sub(r'@Composable\nfun NowPlayingBar\(vm: MusicViewModel\) \{.*?\n\}\n(?=\n@Composable\nfun Cover)', now, s, count=1, flags=re.S)
mic = '''@Composable
fun ListeningOrb(active: Boolean, identifying: Boolean, modifier: Modifier = Modifier) {
    val transition = rememberInfiniteTransition(label = "listening-pulse")
    val pulse by transition.animateFloat(0.88f, 1.12f, infiniteRepeatable(tween(1050, easing = FastOutSlowInEasing), RepeatMode.Reverse), label = "pulse")
    val glow by transition.animateFloat(0.12f, 0.38f, infiniteRepeatable(tween(1050, easing = FastOutSlowInEasing), RepeatMode.Reverse), label = "glow")
    Box(modifier.size(184.dp), contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val center = Offset(size.width / 2f, size.height / 2f)
            val radius = size.minDimension * 0.34f
            if (active) {
                drawCircle(Color(0xFF20D9FF).copy(alpha = glow), radius * pulse * 1.55f, center)
                drawCircle(Color(0xFF20D9FF).copy(alpha = 0.55f), radius * pulse * 1.25f, center, style = Stroke(3.dp.toPx()))
                drawCircle(Color(0xFFB54CFF).copy(alpha = 0.42f), radius * 1.55f, center, style = Stroke(2.dp.toPx()))
            } else {
                drawCircle(Color(0xFF20D9FF).copy(alpha = 0.12f), radius * 1.5f, center)
                drawCircle(Color(0xFF20D9FF).copy(alpha = 0.45f), radius * 1.5f, center, style = Stroke(2.dp.toPx()))
            }
        }
        Surface(shape = CircleShape, color = MaterialTheme.colorScheme.surfaceVariant, tonalElevation = 8.dp, modifier = Modifier.size(104.dp)) {
            Box(contentAlignment = Alignment.Center) {
                if (identifying) CircularProgressIndicator(Modifier.size(68.dp), strokeWidth = 2.dp)
                Icon(if (identifying) Icons.Default.GraphicEq else Icons.Default.Mic,
                    contentDescription = if (active) "Ouvindo" else "Microfone", modifier = Modifier.size(48.dp), tint = MaterialTheme.colorScheme.primary)
            }
        }
    }
}

@Composable
fun MicScreen(vm: MusicViewModel, onSearchOnline: (String) -> Unit) {
    val permLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        if (it) vm.listen() else vm.message = "Permissão do microfone negada"
    }
    val ctx = LocalContext.current
    val active = vm.micStatus != null
    val identifying = vm.micStatus?.contains("Identificando", ignoreCase = true) == true
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 18.dp),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text("RECONHECIMENTO DE ÁUDIO", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
        Text("Descubra qual música está tocando", style = MaterialTheme.typography.headlineSmall)
        Text("Aproxime o aparelho da música e deixe o RG Music Organizer analisar o som.",
            style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(4.dp))
        ListeningOrb(active, identifying)
        if (active) {
            Text(vm.micStatus ?: "", style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
            if (!identifying) {
                ListeningWaveform(true, Modifier.fillMaxWidth(0.72f).height(34.dp))
                Text("Capturando o áudio ambiente…", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            } else Text("Comparando impressão acústica com a base de músicas…", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        } else {
            Text("Pronto para ouvir", style = MaterialTheme.typography.titleMedium)
            Text("Toque no botão abaixo para iniciar a identificação por 10 segundos.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Button(enabled = !active, onClick = {
            if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) vm.listen()
            else permLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }, modifier = Modifier.fillMaxWidth().height(54.dp)) {
            Icon(Icons.Default.Mic, null); Spacer(Modifier.width(10.dp)); Text(if (active) "ANALISANDO ÁUDIO" else "IDENTIFICAR MÚSICA")
        }
        vm.micInfo?.let { info ->
            Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
                Column(Modifier.fillMaxWidth().padding(18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Cover(info.cover, 156); Spacer(Modifier.height(12.dp))
                    Text(info.title, style = MaterialTheme.typography.titleLarge)
                    Text(info.artist, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
                    info.album?.let { Text(it + (info.year?.let { y -> " (" + y + ")" } ?: ""), style = MaterialTheme.typography.bodySmall) }
                    Spacer(Modifier.height(12.dp))
                    Button(onClick = { onSearchOnline(info.artist + " " + info.title) }) {
                        Icon(Icons.Default.Search, null); Spacer(Modifier.width(8.dp)); Text("Buscar música online")
                    }
                }
            }
        }
    }
}
'''
s = re.sub(r'@Composable\nfun MicScreen\(vm: MusicViewModel, onSearchOnline: \(String\) -> Unit\) \{.*?\n\}\n(?=\n// ---------------- Configurações)', mic, s, count=1, flags=re.S)
app.write_text(s)

vm = root / 'app/src/main/java/com/musicorganizer/app/MusicViewModel.kt'
s = vm.read_text()
s = s.replace('import android.net.Uri\n', 'import android.net.Uri\nimport android.media.audiofx.Visualizer\n', 1)
s = s.replace('import androidx.media3.common.Player\n', 'import androidx.media3.common.Player\nimport androidx.media3.common.AudioListener\n', 1)
s = s.replace('    var isPlaying by mutableStateOf(false); private set\n', '    var isPlaying by mutableStateOf(false); private set\n    var spectrumBars by mutableStateOf(List(40) { 0.06f }); private set\n    private var audioVisualizer: Visualizer? = null\n', 1)
s = s.replace('''        player.addListener(object : Player.Listener {
            override fun onIsPlayingChanged(playing: Boolean) { isPlaying = playing }
        })
''', '''        player.addListener(object : Player.Listener {
            override fun onIsPlayingChanged(playing: Boolean) {
                isPlaying = playing
                runCatching { audioVisualizer?.enabled = playing }
            }
        })
        player.addAudioListener(object : AudioListener {
            override fun onAudioSessionIdChanged(audioSessionId: Int) { attachVisualizer(audioSessionId) }
        })
''', 1)
attach = '''    private fun attachVisualizer(sessionId: Int) {
        runCatching { audioVisualizer?.release() }
        audioVisualizer = null
        if (sessionId <= 0) return
        runCatching {
            val captureSize = Visualizer.getCaptureSizeRange()[1].coerceAtMost(1024)
            Visualizer(sessionId).also { visualizer ->
                visualizer.captureSize = captureSize
                visualizer.setDataCaptureListener(object : Visualizer.OnDataCaptureListener {
                    override fun onWaveFormDataCapture(v: Visualizer?, waveform: ByteArray?, samplingRate: Int) = Unit
                    override fun onFftDataCapture(v: Visualizer?, fft: ByteArray?, samplingRate: Int) {
                        if (fft == null || fft.size < 8) return
                        val count = spectrumBars.size
                        val bins = (fft.size / 2).coerceAtLeast(2)
                        spectrumBars = List(count) { index ->
                            val start = (1 + (index * index * (bins - 2)) / (count * count)).coerceIn(1, bins - 1)
                            val end = (1 + ((index + 1) * (index + 1) * (bins - 2)) / (count * count)).coerceIn(start + 1, bins)
                            var peak = 0.0
                            for (bin in start until end) {
                                val real = fft[2 * bin].toInt()
                                val imaginary = fft[2 * bin + 1].toInt()
                                peak = maxOf(peak, kotlin.math.sqrt((real * real + imaginary * imaginary).toDouble()))
                            }
                            (kotlin.math.ln(1.0 + peak) / kotlin.math.ln(180.0)).toFloat().coerceIn(0.04f, 1f)
                        }
                    }
                }, (Visualizer.getMaxCaptureRate() / 2).coerceAtLeast(2000), false, true)
                visualizer.enabled = isPlaying
                audioVisualizer = visualizer
            }
        }
    }

'''
s = s.replace('    // ---------- Biblioteca ----------\n', attach + '    // ---------- Biblioteca ----------\n', 1)
s = s.replace('''    override fun onCleared() {
        player.release()
''', '''    override fun onCleared() {
        runCatching { audioVisualizer?.release() }
        audioVisualizer = null
        player.release()
''', 1)
vm.write_text(s)

(root / 'app/src/main/java/com/musicorganizer/app/SpectrumVisualizer.kt').write_text('''package com.musicorganizer.app

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

private val SpectrumCyan = Color(0xFF20D9FF)
private val SpectrumViolet = Color(0xFFB54CFF)

@Composable
fun SpectrumBars(values: List<Float>, modifier: Modifier = Modifier) {
    Canvas(modifier = modifier) {
        if (values.isEmpty()) return@Canvas
        val gap = size.width * 0.012f
        val barWidth = ((size.width - gap * (values.size - 1)) / values.size).coerceAtLeast(1f)
        val brush = Brush.horizontalGradient(listOf(SpectrumCyan, Color(0xFF438BFF), SpectrumViolet))
        values.forEachIndexed { index, value ->
            val h = (size.height * value.coerceIn(0.04f, 1f)).coerceAtLeast(size.height * 0.06f)
            drawRoundRect(brush, Offset(index * (barWidth + gap), (size.height - h) / 2f), Size(barWidth, h),
                androidx.compose.ui.geometry.CornerRadius(barWidth / 2f, barWidth / 2f))
        }
    }
}

@Composable
fun ListeningWaveform(active: Boolean, modifier: Modifier = Modifier) {
    val transition = androidx.compose.animation.core.rememberInfiniteTransition(label = "ambient-wave")
    val phase = transition.animateFloat(0f, (2.0 * Math.PI).toFloat(),
        androidx.compose.animation.core.infiniteRepeatable(
            androidx.compose.animation.core.tween(950, easing = androidx.compose.animation.core.LinearEasing),
            repeatMode = androidx.compose.animation.core.RepeatMode.Restart), label = "wave-phase").value
    Canvas(modifier) {
        val count = 34
        val gap = size.width * 0.014f
        val width = (size.width - gap * (count - 1)) / count
        val brush = Brush.horizontalGradient(listOf(SpectrumCyan, Color(0xFF438BFF), SpectrumViolet))
        repeat(count) { index ->
            val wave = kotlin.math.abs(kotlin.math.sin(phase + index * 0.36f))
            val h = size.height * (if (active) 0.22f + 0.78f * wave else 0.12f)
            drawRoundRect(brush, Offset(index * (width + gap), (size.height - h) / 2f), Size(width, h),
                androidx.compose.ui.geometry.CornerRadius(width / 2f, width / 2f))
        }
    }
}
''')

manifest = root / 'app/src/main/AndroidManifest.xml'
s = manifest.read_text().replace('    <uses-permission android:name="android.permission.RECORD_AUDIO" />', '    <uses-permission android:name="android.permission.RECORD_AUDIO" />\n    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />')
manifest.write_text(s)

gradle = root / 'app/build.gradle.kts'
s = gradle.read_text().replace('versionCode = 4', 'versionCode = 5').replace('versionName = "1.1.2"', 'versionName = "1.2.0"')
gradle.write_text(s)

# Remove the adaptive foreground resource that zoomed/cropped the approved square artwork.
import shutil
shutil.rmtree(root / 'app/src/main/res/mipmap-anydpi-v26', ignore_errors=True)
