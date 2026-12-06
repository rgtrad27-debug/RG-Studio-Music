from pathlib import Path
root = Path("source/MusicOrganizer/app/src/main/java/com/musicorganizer/app")
p = root / "MusicViewModel.kt"
s = p.read_text()
s = s.replace("import androidx.media3.common.AudioListener\n", "import androidx.media3.exoplayer.analytics.AnalyticsListener\nimport androidx.media3.common.util.UnstableApi\n")
s = s.replace("class MusicViewModel(app: Application) : AndroidViewModel(app) {", "@UnstableApi\nclass MusicViewModel(app: Application) : AndroidViewModel(app) {", 1)
s = s.replace("""        player.addAudioListener(object : AudioListener {
            override fun onAudioSessionIdChanged(audioSessionId: Int) { attachVisualizer(audioSessionId) }
        })""", """        player.addAnalyticsListener(object : AnalyticsListener {
            override fun onAudioSessionIdChanged(eventTime: AnalyticsListener.EventTime, audioSessionId: Int) {
                attachVisualizer(audioSessionId)
            }
        })""")
p.write_text(s)
v = root / "SpectrumVisualizer.kt"
s = v.read_text().replace("import androidx.compose.foundation.Canvas\n", "import androidx.compose.foundation.Canvas\nimport androidx.compose.animation.core.animateFloat\n", 1)
v.write_text(s)
