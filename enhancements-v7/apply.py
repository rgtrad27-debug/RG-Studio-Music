from pathlib import Path
project=Path("source/MusicOrganizer")
if not project.exists(): project=Path(".")
src=project/"app/src/main/java/com/musicorganizer/app"
def rep(file,old,new,label):
 p=src/file; s=p.read_text()
 if old not in s: raise SystemExit(f"Missing {label} in {file}")
 p.write_text(s.replace(old,new,1))
rep("Models.kt","    val confidence: Int = 60\n)","    val confidence: Int = 60,\n    val genre: String? = null\n)","genre")
rep("Models.kt","    val downloadUrl: String?\n)","    val downloadUrl: String?,\n    val license: String? = null\n)","license")
rep("Tagger.kt","        info.trackNo?.let { tag.setField(FieldKey.TRACK, it) }","        info.trackNo?.let { tag.setField(FieldKey.TRACK, it) }\n        info.genre?.let { tag.setField(FieldKey.GENRE, it) }","genre writer")
rep("Identifier.kt",'                .addFormDataPart("api_token", token)\n','                .addFormDataPart("api_token", token.trim())\n                .addFormDataPart("return", "apple_music,spotify,deezer,musicbrainz")\n',"AudD return")
p=src/"Identifier.kt"; s=p.read_text()
needle="    /**\n     * Completa os dados (álbum, ano, faixa, capa) no MusicBrainz + Cover Art Archive."
helpers=r'''    private fun norm(s:String)=s.lowercase(java.util.Locale.ROOT).replace(Regex("[^\\p{L}\\p{N}]")," ").replace(Regex("\\s+")," ").trim()
    private fun matchScore(a:String,t:String,ca:String,ct:String):Int {
        val x=norm(a); val y=norm(t); val u=norm(ca); val v=norm(ct)
        return (if(y==v) 60 else if(v.contains(y)||y.contains(v)) 35 else 0)+(if(x==u) 40 else if(u.contains(x)||x.contains(u)) 22 else 0)
    }
    private fun enrichCatalog(base:TrackInfo,artist:String,title:String):TrackInfo {
        var album=base.album; var year=base.year; var track=base.trackNo; var cover=base.cover; var genre=base.genre; var confidence=base.confidence
        if(cover==null||album.isNullOrBlank()||year.isNullOrBlank()) {
            val q=enc("artist:\"$artist\" track:\"$title\"")
            val dz=runCatching {
                val txt=Net.getString("https://api.deezer.com/search/track?q=$q&limit=10") ?: return@runCatching null
                val ar=JSONObject(txt).optJSONArray("data") ?: return@runCatching null
                (0 until ar.length()).map{ar.getJSONObject(it)}.maxByOrNull{matchScore(artist,title,it.optJSONObject("artist")?.optString("name")?:"",it.optString("title"))}
            }.getOrNull()
            if(dz!=null&&matchScore(artist,title,dz.optJSONObject("artist")?.optString("name")?:"",dz.optString("title"))>=80) {
                val a=dz.optJSONObject("album")
                if(cover==null) cover=Net.getBytes(a?.optString("cover_xl")?.ifBlank{null}?:a?.optString("cover_big").orEmpty())
                if(album.isNullOrBlank()) album=a?.optString("title")?.ifBlank{null}
                if(year.isNullOrBlank()) year=a?.optString("release_date")?.take(4)?.ifBlank{null}
                if(confidence<85) confidence=78
            }
        }
        if(cover==null||album.isNullOrBlank()||year.isNullOrBlank()||genre.isNullOrBlank()) {
            val itunes=runCatching {
                val txt=Net.getString("https://itunes.apple.com/search?term=\${enc("$artist $title")}&media=music&entity=song&country=br&limit=15") ?: return@runCatching null
                val ar=JSONObject(txt).optJSONArray("results") ?: return@runCatching null
                (0 until ar.length()).map{ar.getJSONObject(it)}.maxByOrNull{matchScore(artist,title,it.optString("artistName"),it.optString("trackName"))}
            }.getOrNull()
            if(itunes!=null&&matchScore(artist,title,itunes.optString("artistName"),itunes.optString("trackName"))>=80) {
                if(cover==null) { val image=itunes.optString("artworkUrl100").replace("100x100","600x600"); if(image.startsWith("https://")) cover=Net.getBytes(image) }
                if(album.isNullOrBlank()) album=itunes.optString("collectionName").ifBlank{null}
                if(year.isNullOrBlank()) year=itunes.optString("releaseDate").take(4).ifBlank{null}
                if(track.isNullOrBlank()) track=itunes.optInt("trackNumber").takeIf{it>0}?.toString()
                if(genre.isNullOrBlank()) genre=itunes.optString("primaryGenreName").ifBlank{null}
                if(confidence<85) confidence=78
            }
        }
        return TrackInfo(base.title,base.artist,album,year,track,cover,confidence,genre)
    }

'''
if needle not in s: raise SystemExit("lookup marker missing")
s=s.replace(needle,helpers+needle,1)
old="            }.getOrDefault(fallback)\n        }\n}"
if old not in s: raise SystemExit("lookup end missing")
s=s.replace(old,"            }.getOrDefault(fallback).let { enrichCatalog(it, artist, title) }\n        }\n}",1)
p.write_text(s)

p=src/"Online.kt"; s=p.read_text()
s=s.replace("        return jam + searchAudius(q) + searchArchive(q)",'''        return (jam + searchAudius(q) + searchArchive(q) + searchDeezer(q) + searchApple(q))
            .distinctBy { "\${it.title.lowercase().trim()}|\${it.artist.lowercase().trim()}" }
            .sortedByDescending { if(it.downloadUrl!=null) 1 else 0 }''',1)
s=s.replace("&fl%5B%5D=creator&rows=15&output=json","&fl%5B%5D=creator&fl%5B%5D=licenseurl&rows=20&output=json",1)
s=s.replace('''            OnlineTrack("Internet Archive", o.optString("identifier"), o.optString("title"), creator,
                null, "https://archive.org/services/img/\${o.optString("identifier")}", "", "pending")''','''            val license=o.optString("licenseurl").ifBlank{null}
            OnlineTrack("Internet Archive",o.optString("identifier"),o.optString("title"),creator,null,
                "https://archive.org/services/img/\${o.optString("identifier")}","",null,license?:"Licença não identificada")''',1)
s=s.replace('''            val files = JSONObject(txt).optJSONArray("files") ?: return null''','''            val root=JSONObject(txt)
            val license=root.optJSONObject("metadata")?.optString("licenseurl")?.ifBlank{null} ?: t.license
            val files=root.optJSONArray("files") ?: return null''',1)
s=s.replace("            t.copy(streamUrl = url, downloadUrl = url)","""            val openLicense=license?.lowercase()?.let{it.contains("creativecommons.org/licenses/")||it.contains("creativecommons.org/publicdomain/")}==true
            t.copy(streamUrl=url,downloadUrl=if(openLicense) url else null,license=license?:"Licença não identificada")""",1)
s=s.replace('''                o.optString("audio"), if (o.optBoolean("audiodownload_allowed", false)) o.optString("audiodownload").ifBlank { null } else null)''','''                o.optString("audio"),if(o.optBoolean("audiodownload_allowed",false)) o.optString("audiodownload").ifBlank{null} else null,
                "Creative Commons — confira as condições da faixa")''',1)
s=s.replace('''                "https://api.audius.co/v1/tracks/$id/stream?app_name=$APP", null)''','''                "https://api.audius.co/v1/tracks/$id/stream?app_name=$APP",
                if(o.optBoolean("downloadable",o.optBoolean("is_downloadable",false))) "https://api.audius.co/v1/tracks/$id/download?app_name=$APP" else null,
                if(o.optBoolean("downloadable",o.optBoolean("is_downloadable",false))) "Download liberado pelo artista" else "Download não autorizado pelo artista")''',1)
marker='    /** Salva em Music/MusicOrganizer e informa o progresso; lança erro legível em caso de falha. */'
extra=r'''    private fun searchDeezer(q:String):List<OnlineTrack> = runCatching {
        val txt=Net.getString("https://api.deezer.com/search/track?q=\${enc(q)}&limit=15") ?: return emptyList()
        val ar=JSONObject(txt).optJSONArray("data") ?: return emptyList()
        (0 until ar.length()).map{i->val o=ar.getJSONObject(i);val a=o.optJSONObject("album")
            OnlineTrack("Deezer",o.optString("id"),o.optString("title"),o.optJSONObject("artist")?.optString("name")?:"",
                a?.optString("title"),a?.optString("cover_xl")?.ifBlank{null}?:a?.optString("cover_big")?.ifBlank{null},
                o.optString("preview"),null,"Prévia oficial de 30 segundos; download indisponível")}
            .filter{it.streamUrl.startsWith("http")}
    }.getOrDefault(emptyList())
    private fun searchApple(q:String):List<OnlineTrack> = runCatching {
        val txt=Net.getString("https://itunes.apple.com/search?term=\${enc(q)}&media=music&entity=song&country=br&limit=15") ?: return emptyList()
        val ar=JSONObject(txt).optJSONArray("results") ?: return emptyList()
        (0 until ar.length()).map{i->val o=ar.getJSONObject(i)
            OnlineTrack("Apple Music",o.optString("trackId"),o.optString("trackName"),o.optString("artistName"),
                o.optString("collectionName").ifBlank{null},o.optString("artworkUrl100").replace("100x100","600x600"),
                o.optString("previewUrl"),null,"Prévia promocional; download indisponível")}
            .filter{it.streamUrl.startsWith("http")}
    }.getOrDefault(emptyList())

'''
if marker not in s: raise SystemExit("download marker missing")
s=s.replace(marker,extra+marker,1)
p.write_text(s)
p=src/"App.kt"; s=p.read_text()
s=s.replace('"Fontes: Jamendo e Internet Archive (ouvir e baixar quando permitido) e Audius (ouvir).",','"Fontes independentes: Jamendo, Audius e Internet Archive (download conforme licença/autorização); Deezer e Apple Music oferecem prévias.",',1)
s=s.replace('Text("\${t.artist} · \${t.source}", style = MaterialTheme.typography.bodySmall, maxLines = 1)','Text("\${t.artist} · \${t.source}", style = MaterialTheme.typography.bodySmall, maxLines = 1)\n                            t.license?.let { Text(it, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary, maxLines = 2, overflow = TextOverflow.Ellipsis) }',1)
p.write_text(s)
for filename in ("Identifier.kt", "Online.kt", "App.kt"):
    target=src/filename
    target.write_text(target.read_text().replace(chr(92)+"$"+"{", "$"+"{"))
p=project/"app/build.gradle.kts"; s=p.read_text().replace("versionCode = 6","versionCode = 7").replace('versionName = "1.3.0"','versionName = "1.4.0"'); p.write_text(s)
print("RG Music Organizer 1.4.0 enhancements applied")
