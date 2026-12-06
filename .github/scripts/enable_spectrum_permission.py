from pathlib import Path
p = Path("source/MusicOrganizer/app/src/main/java/com/musicorganizer/app/App.kt")
s = p.read_text()
needle = '''    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) {
        if (it.resultCode == Activity.RESULT_OK) vm.applyChanges()
    }
    val selected = vm.organize.count { it.selected && it.info != null }
'''
replacement = '''    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) {
        if (it.resultCode == Activity.RESULT_OK) vm.applyChanges()
    }
    var pendingPlay by remember { mutableStateOf<OrganizeItem?>(null) }
    val playPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        val item = pendingPlay
        pendingPlay = null
        if (item != null) {
            vm.playLocal(item)
            if (!granted) vm.message = "Permissão negada: a música tocará sem o analisador de espectro."
        }
    }
    fun playTrack(item: OrganizeItem) {
        if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            vm.playLocal(item)
        } else {
            pendingPlay = item
            playPermission.launch(Manifest.permission.RECORD_AUDIO)
        }
    }
    val selected = vm.organize.count { it.selected && it.info != null }
'''
if needle not in s:
    raise SystemExit("OrganizeScreen insertion point not found")
s = s.replace(needle, replacement, 1)
s = s.replace('IconButton(onClick = { vm.playLocal(item) }) { Icon(Icons.Default.PlayArrow, "Tocar") }',
              'IconButton(onClick = { playTrack(item) }) { Icon(Icons.Default.PlayArrow, "Tocar") }', 1)
p.write_text(s)
