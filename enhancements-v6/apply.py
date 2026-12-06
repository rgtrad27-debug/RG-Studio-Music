from pathlib import Path
import shutil

project = Path("source/MusicOrganizer")
if not project.exists():
    project = Path(".")
src = project / "app/src/main/java/com/musicorganizer/app"
assets = Path("enhancements-v6")
shutil.copy2(assets / "Online.kt", src / "Online.kt")
shutil.copy2(assets / "NowPlayingBar.kt", src / "NowPlayingBar.kt")

# Replace the old compact player with the dedicated professional player component.
app = src / "App.kt"
text = app.read_text()
start = text.find("@Composable\nfun NowPlayingBar(vm: MusicViewModel) {")
if start < 0:
    raise SystemExit("Old NowPlayingBar function not found")
end = text.find("\n@Composable\nfun Cover", start)
if end < 0:
    raise SystemExit("Cover function marker not found")
text = text[:start] + text[end + 1:]
app.write_text(text)

# Keep the player position/duration in Compose state so the seek slider stays live.
vm = src / "MusicViewModel.kt"
text = vm.read_text()
if "import kotlinx.coroutines.delay" not in text:
    text = text.replace("import kotlinx.coroutines.withContext", "import kotlinx.coroutines.withContext\nimport kotlinx.coroutines.delay")
text = text.replace(
    "    var isPlaying by mutableStateOf(false); private set\n",
    "    var isPlaying by mutableStateOf(false); private set\n    var playbackPositionMs by mutableStateOf(0L); private set\n    var playbackDurationMs by mutableStateOf(0L); private set\n"
)
if "playbackPositionMs = player.currentPosition" not in text:
    text = text.replace(
        "    init {\n        player.addListener",
        "    init {\n        viewModelScope.launch {\n            while (true) {\n                playbackPositionMs = player.currentPosition.coerceAtLeast(0L)\n                playbackDurationMs = player.duration.takeIf { it > 0L } ?: 0L\n                delay(250)\n            }\n        }\n        player.addListener"
    )
text = text.replace(
    "    fun togglePlay() { if (player.isPlaying) player.pause() else player.play() }",
    """    fun togglePlay() { if (player.isPlaying) player.pause() else player.play() }

    fun seekTo(positionMs: Long) {
        val duration = player.duration.takeIf { it > 0L } ?: return
        player.seekTo(positionMs.coerceIn(0L, duration))
        playbackPositionMs = player.currentPosition
    }

    fun skipBy(deltaMs: Long) {
        val duration = player.duration.takeIf { it > 0L } ?: return
        seekTo((player.currentPosition + deltaMs).coerceIn(0L, duration))
    }"""
)
old = """    fun downloadOnline(t: OnlineTrack) {
        viewModelScope.launch {
            busy = "Baixando ${t.title}..."
            val u = try {
                withContext(Dispatchers.IO) { Online.resolve(t)?.let { Online.download(ctx, it) } }
            } catch (e: Exception) {
                null
            } finally {
                busy = null
            }
            message = if (u != null) "Baixada em Music/MusicOrganizer" else "Não foi possível baixar esta faixa; a fonte pode não permitir o download"
            if (u != null) loadFiles()
        }
    }"""
new = """    fun downloadOnline(t: OnlineTrack) {
        viewModelScope.launch {
            busy = "Preparando download: ${t.title}..."
            try {
                val resolved = withContext(Dispatchers.IO) { Online.resolve(t) }
                    ?: throw IllegalStateException("Não encontrei um arquivo de áudio público para esta faixa.")
                if (resolved.downloadUrl.isNullOrBlank() || resolved.downloadUrl == "pending")
                    throw IllegalStateException("Esta fonte não libera o download desta música.")
                busy = "Baixando ${t.title}..."
                withContext(Dispatchers.IO) { Online.download(ctx, resolved) }
                message = "Download concluído! Arquivo salvo em Música/MusicOrganizer."
                loadFiles()
            } catch (e: Exception) {
                message = "Falha no download: ${e.message ?: "verifique sua conexão e tente novamente"}"
            } finally {
                busy = null
            }
        }
    }"""
if old in text:
    text = text.replace(old, new)
elif "Falha no download:" not in text:
    raise SystemExit("Old downloadOnline function not found; aborting to avoid partial patch")
vm.write_text(text)

gradle = project / "app/build.gradle.kts"
text = gradle.read_text().replace("versionCode = 5", "versionCode = 6").replace('versionName = "1.2.0"', 'versionName = "1.3.0"')
gradle.write_text(text)
print("RG Music Organizer 1.3.0: download reforçado e player com barra de busca temporal instalado.")
