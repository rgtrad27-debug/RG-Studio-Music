package com.musicorganizer.app

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Environment
import android.provider.MediaStore
import okhttp3.Request
import org.json.JSONObject
import java.net.URLEncoder
import java.util.Locale

/** Catálogo de áudio autorizado para streaming e download quando a fonte permite. */
object Online {
    private fun enc(s: String) = URLEncoder.encode(s, "UTF-8")
    private const val APP = "MusicOrganizer"
    private val audioExtensions = listOf("mp3", "m4a", "aac", "ogg", "opus", "flac", "wav")

    fun search(jamendoClientId: String, q: String): List<OnlineTrack> {
        val jam = if (jamendoClientId.isNotBlank()) searchJamendo(jamendoClientId, q) else emptyList()
        return jam + searchAudius(q) + searchArchive(q)
    }

    private fun searchArchive(q: String): List<OnlineTrack> = runCatching {
        val query = "($q) AND mediatype:audio"
        val txt = Net.getString("https://archive.org/advancedsearch.php?q=${enc(query)}&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=creator&rows=15&output=json")
            ?: return emptyList()
        val docs = JSONObject(txt).optJSONObject("response")?.optJSONArray("docs") ?: return emptyList()
        (0 until docs.length()).map { i ->
            val o = docs.getJSONObject(i)
            val creator = o.opt("creator").let { c -> if (c is org.json.JSONArray) c.optString(0) else (c as? String ?: "") }
            OnlineTrack("Internet Archive", o.optString("identifier"), o.optString("title"), creator,
                null, "https://archive.org/services/img/${o.optString("identifier")}", "", "pending")
        }
    }.getOrDefault(emptyList())

    /** Resolve o melhor arquivo de áudio público, sem presumir que todo item tenha MP3. */
    fun resolve(t: OnlineTrack): OnlineTrack? {
        if (t.source != "Internet Archive") return t
        return runCatching {
            val txt = Net.getString("https://archive.org/metadata/${enc(t.id)}") ?: return null
            val files = JSONObject(txt).optJSONArray("files") ?: return null
            data class Candidate(val name: String, val ext: String, val size: Long)
            val candidates = mutableListOf<Candidate>()
            for (i in 0 until files.length()) {
                val f = files.optJSONObject(i) ?: continue
                if (f.optString("private") == "true") continue
                val name = f.optString("name")
                val ext = name.substringAfterLast('.', "").lowercase(Locale.ROOT)
                if (ext !in audioExtensions) continue
                val size = f.optString("size").toLongOrNull() ?: 0L
                if (size > 0L) candidates += Candidate(name, ext, size)
            }
            val chosen = candidates.sortedWith(compareBy<Candidate> {
                when (it.ext) { "mp3" -> 0; "m4a", "aac" -> 1; "flac" -> 2; "ogg", "opus" -> 3; else -> 4 }
            }.thenByDescending { it.size }).firstOrNull() ?: return null
            val encodedName = enc(chosen.name).replace("+", "%20")
            val url = "https://archive.org/download/${enc(t.id)}/$encodedName"
            t.copy(streamUrl = url, downloadUrl = url)
        }.getOrNull()
    }

    private fun searchJamendo(clientId: String, q: String): List<OnlineTrack> = runCatching {
        val txt = Net.getString("https://api.jamendo.com/v3.0/tracks/?client_id=${enc(clientId)}&format=json&limit=25&search=${enc(q)}")
            ?: return emptyList()
        val arr = JSONObject(txt).optJSONArray("results") ?: return emptyList()
        (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            OnlineTrack("Jamendo", o.optString("id"), o.optString("name"), o.optString("artist_name"),
                o.optString("album_name").ifBlank { null }, o.optString("image").ifBlank { null },
                o.optString("audio"), if (o.optBoolean("audiodownload_allowed", false)) o.optString("audiodownload").ifBlank { null } else null)
        }.filter { it.streamUrl.isNotBlank() }
    }.getOrDefault(emptyList())

    private fun searchAudius(q: String): List<OnlineTrack> = runCatching {
        val txt = Net.getString("https://api.audius.co/v1/tracks/search?query=${enc(q)}&app_name=$APP") ?: return emptyList()
        val arr = JSONObject(txt).optJSONArray("data") ?: return emptyList()
        (0 until minOf(arr.length(), 25)).map { i ->
            val o = arr.getJSONObject(i); val id = o.optString("id")
            OnlineTrack("Audius", id, o.optString("title"), o.optJSONObject("user")?.optString("name") ?: "", null,
                o.optJSONObject("artwork")?.optString("480x480")?.ifBlank { null },
                "https://api.audius.co/v1/tracks/$id/stream?app_name=$APP", null)
        }
    }.getOrDefault(emptyList())

    /** Salva em Music/MusicOrganizer e informa o progresso; lança erro legível em caso de falha. */
    fun download(ctx: Context, t: OnlineTrack, onProgress: (Long, Long) -> Unit = { _, _ -> }): Uri {
        val url = t.downloadUrl?.takeIf { it.isNotBlank() && it != "pending" }
            ?: throw IllegalStateException("Esta faixa não tem download autorizado pela fonte.")
        val ext = url.substringBefore('?').substringAfterLast('.', "mp3").lowercase(Locale.ROOT).let { if (it in audioExtensions) it else "mp3" }
        val mime = when (ext) { "m4a" -> "audio/mp4"; "aac" -> "audio/aac"; "ogg", "opus" -> "audio/ogg"; "flac" -> "audio/flac"; "wav" -> "audio/wav"; else -> "audio/mpeg" }
        val name = Tagger.sanitize("${t.artist} - ${t.title}").ifBlank { "RG-Music-Organizer" } + ".$ext"
        val values = ContentValues().apply {
            put(MediaStore.Audio.Media.DISPLAY_NAME, name)
            put(MediaStore.Audio.Media.MIME_TYPE, mime)
            put(MediaStore.Audio.Media.RELATIVE_PATH, Environment.DIRECTORY_MUSIC + "/MusicOrganizer")
            put(MediaStore.Audio.Media.IS_PENDING, 1)
        }
        val uri = ctx.contentResolver.insert(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, values)
            ?: throw IllegalStateException("O Android não permitiu criar o arquivo na pasta Música.")
        var published = false
        try {
            val request = Request.Builder().url(url).header("User-Agent", Net.UA)
                .header("Accept", "audio/*,application/octet-stream,*/*").build()
            Net.client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) throw IllegalStateException("Servidor recusou o download (HTTP ${response.code}).")
                val body = response.body ?: throw IllegalStateException("A fonte retornou um arquivo vazio.")
                val type = body.contentType()?.toString()?.lowercase(Locale.ROOT).orEmpty()
                if (type.contains("text/html") || type.contains("application/json"))
                    throw IllegalStateException("A fonte retornou uma página, não o áudio. Tente outra faixa ou fonte.")
                val total = body.contentLength()
                var done = 0L
                ctx.contentResolver.openOutputStream(uri, "w")?.use { output ->
                    body.byteStream().use { input ->
                        val buffer = ByteArray(64 * 1024)
                        while (true) {
                            val count = input.read(buffer)
                            if (count < 0) break
                            output.write(buffer, 0, count)
                            done += count
                            onProgress(done, total)
                        }
                    }
                } ?: throw IllegalStateException("Não foi possível gravar o arquivo no aparelho.")
                if (done < 1024L) throw IllegalStateException("O arquivo recebido está incompleto ou não contém áudio.")
            }
            val doneValues = ContentValues().apply { put(MediaStore.Audio.Media.IS_PENDING, 0) }
            if (ctx.contentResolver.update(uri, doneValues, null, null) <= 0)
                throw IllegalStateException("O Android não conseguiu finalizar o arquivo baixado.")
            published = true
            return uri
        } finally {
            if (!published) runCatching { ctx.contentResolver.delete(uri, null, null) }
        }
    }
}
