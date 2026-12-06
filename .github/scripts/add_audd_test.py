from pathlib import Path
project = Path("source/MusicOrganizer") if Path("source/MusicOrganizer").exists() else Path(".")
root = project / "app/src/main/java/com/musicorganizer/app"

p = root / "Identifier.kt"
s = p.read_text()
if "suspend fun testAudd(token: String)" not in s:
    marker = "    /**\n     * Completa os dados (álbum, ano, faixa, capa)"
    method = """    /** Valida a chave com a faixa pública de demonstração do AudD. Esta ação consome uma requisição da cota. */
    suspend fun testAudd(token: String): String = withContext(Dispatchers.IO) {
        if (token.isBlank()) return@withContext "Informe sua chave API do AudD."
        runCatching {
            val body = MultipartBody.Builder().setType(MultipartBody.FORM)
                .addFormDataPart("api_token", token.trim())
                .addFormDataPart("url", "https://audd.tech/example.mp3")
                .build()
            val req = Request.Builder().url("https://api.audd.io/").post(body).build()
            Net.client.newCall(req).execute().use { response ->
                val raw = response.body?.string().orEmpty()
                val json = runCatching { JSONObject(raw) }.getOrNull()
                    ?: return@use "AudD respondeu de forma inesperada (HTTP ${response.code})."
                if (json.optString("status") == "success") {
                    "Conexão válida! AudD reconheceu a faixa de demonstração."
                } else {
                    val error = json.optJSONObject("error")
                    val code = error?.optInt("error_code", -1) ?: -1
                    val detail = error?.optString("error_message").orEmpty()
                    when (code) {
                        900, 903 -> "Chave AudD inválida ou desativada. Confira a chave."
                        902 -> "Chave válida, mas a cota do AudD foi atingida."
                        else -> "AudD não confirmou a conexão${if (detail.isNotBlank()) ": $detail" else " (HTTP ${response.code})"}."
                    }
                }
            }
        }.getOrElse { "Não foi possível conectar ao AudD: ${it.localizedMessage ?: "verifique sua internet"}." }
    }

"""
    if marker not in s: raise SystemExit("Identifier insertion point not found")
    p.write_text(s.replace(marker, method + marker))

p = root / "MusicViewModel.kt"
s = p.read_text()
if "fun testAudd(token: String)" not in s:
    marker = "    // ---------- Identificar / renomear ----------\n"
    method = """    fun testAudd(token: String) {
        viewModelScope.launch {
            busy = "Testando conexão com AudD..."
            try {
                message = Identifier.testAudd(token)
            } finally {
                busy = null
            }
        }
    }

"""
    if marker not in s: raise SystemExit("ViewModel insertion point not found")
    p.write_text(s.replace(marker, method + marker))

p = root / "App.kt"
s = p.read_text()
if "Testar conexão com AudD" not in s:
    marker = """                FilledTonalButton(
                    onClick = {
                        runCatching {
                            ctx.startActivity(Intent(Intent.ACTION_VIEW, AndroidUri.parse("https://audd.io/")))
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Icon(Icons.Default.OpenInNew, null); Spacer(Modifier.width(8.dp)); Text("Obter chave gratuita no AudD") }
"""
    addition = marker + """                OutlinedButton(
                    onClick = { vm.testAudd(audd) },
                    enabled = audd.isNotBlank(),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(Icons.Default.Verified, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Testar conexão com AudD")
                }
                Text("O teste usa uma faixa pública de demonstração e consome 1 requisição da sua cota AudD.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
"""
    if marker not in s: raise SystemExit("App insertion point not found")
    p.write_text(s.replace(marker, addition))
