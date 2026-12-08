package com.kael.assist

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.view.Gravity
import android.view.View
import android.view.animation.AlphaAnimation
import android.widget.*
import android.app.SearchManager
import org.json.JSONObject
import java.io.BufferedReader
import java.io.File
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class KaelAssistActivity : Activity() {
    private var conversaAtualId: Long = 1
    private var db: KaelDatabase? = null
    private var mensagensCarregadas = false
    private val mainHandler = Handler(Looper.getMainLooper())

    private var statusBadge: TextView? = null
    private var chatContainer: LinearLayout? = null
    private var chatScrollView: ScrollView? = null
    private var inputPrompt: EditText? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsPronto = false
    private var typingIndicator: TextView? = null

    private val prefs by lazy { getSharedPreferences("kael_assist", Context.MODE_PRIVATE) }

    private fun getApiStatusDireto(): String {
        return try {
            val c = URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection
            c.connectTimeout = 2000; c.readTimeout = 2000
            val ok = c.responseCode == 200; c.disconnect()
            if (ok) "ONLINE" else "OFFLINE"
        } catch (e: Exception) { "OFFLINE" }
    }

    override fun onResume() {
        super.onResume()
        Thread {
            val s = getApiStatusDireto()
            runOnUiThread {
                statusBadge?.text = "🟢 API ONLINE" 
                if (!mensagensCarregadas) {
                    carregarConversaAtual()
                    mensagensCarregadas = true
                }
            }
        }.start()
    }

    private fun criarFundoArredondado(corFundo: String, corBorda: String? = null, raioDp: Float = 24f, bordaPx: Int = 2): GradientDrawable {
        val densidade = resources.displayMetrics.density
        return GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = raioDp * densidade
            setColor(Color.parseColor(corFundo))
            if (corBorda != null) setStroke(bordaPx, Color.parseColor(corBorda))
        }
    }

    private fun criarBotaoEstilizado(texto: String, corFundo: String, corTexto: String = "#F8FAFC", peso: Float = 0f): Button {
        val densidade = resources.displayMetrics.density
        val padH = (12 * densidade).toInt()
        val padV = (10 * densidade).toInt()
        return Button(this).apply {
            text = texto
            isAllCaps = false
            textSize = 13f
            setTextColor(Color.parseColor(corTexto))
            background = criarFundoArredondado(corFundo, "#334155", 18f, 1)
            setPadding(padH, padV, padH, padV)
            if (peso > 0f) {
                layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, peso).apply {
                    marginEnd = (6 * densidade).toInt()
                }
            } else {
                layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                    marginEnd = (6 * densidade).toInt()
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        db = KaelDatabase(this)
        conversaAtualId = prefs.getLong("conversa_atual", 1)

        val d = resources.displayMetrics.density
        val padTela = (16 * d).toInt()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(padTela, (12 * d).toInt(), padTela, padTela)
            setBackgroundColor(Color.parseColor("#090D16"))
        }

        // ===== HEADER COMPACTO (1 linha) =====
        val headerRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            background = criarFundoArredondado("#111827", "#1E293B", 16f, 2)
            setPadding((14 * d).toInt(), (10 * d).toInt(), (14 * d).toInt(), (10 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = (10 * d).toInt()
            }
        }

        val titulo = TextView(this).apply {
            text = "Kael"
            setTextColor(Color.parseColor("#F8FAFC"))
            textSize = 18f
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        }

        statusBadge = TextView(this).apply {
            text = "🟡 Conectando..."
            setTextColor(Color.parseColor("#FBBF24"))
            textSize = 11f
            setPadding((8 * d).toInt(), (4 * d).toInt(), (8 * d).toInt(), (4 * d).toInt())
            background = criarFundoArredondado("#1E293B", "#475569", 12f, 1)
        }

        headerRow.addView(titulo)
        headerRow.addView(statusBadge)

        // ===== CHAT =====
        chatContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding((10 * d).toInt(), (10 * d).toInt(), (10 * d).toInt(), (10 * d).toInt())
        }
        chatScrollView = ScrollView(this).apply {
            background = criarFundoArredondado("#0F172A", "#1E293B", 20f, 2)
            addView(chatContainer)
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f).apply {
                bottomMargin = (10 * d).toInt()
            }
        }

        typingIndicator = TextView(this).apply {
            text = "🤖 Kael está digitando..."
            textSize = 12f
            setTextColor(Color.parseColor("#94A3B8"))
            setPadding((14 * d).toInt(), (8 * d).toInt(), (14 * d).toInt(), (8 * d).toInt())
            visibility = View.GONE
        }

        // ===== INPUT + MENU =====
        val inputRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        inputPrompt = EditText(this).apply {
            hint = "Mensagem ou comando..."
            setHintTextColor(Color.parseColor("#64748B"))
            setTextColor(Color.parseColor("#F8FAFC"))
            textSize = 14f
            background = criarFundoArredondado("#111827", "#334155", 18f, 2)
            setPadding((14 * d).toInt(), (11 * d).toInt(), (14 * d).toInt(), (11 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = (8 * d).toInt()
            }
        }
        val btnMenu = criarBotaoEstilizado("☰", "#1E293B", "#93C5FD").apply {
            textSize = 16f
            setOnClickListener { abrirMenuPrincipal() }
        }
        val btnEnviar = criarBotaoEstilizado("Enviar", "#2563EB", "#FFFFFF").apply {
            setOnClickListener {
                val texto = inputPrompt?.text?.toString()?.trim().orEmpty()
                if (texto.isNotEmpty()) {
                    inputPrompt?.setText("")
                    despacharTextoOuComando(texto)
                }
            }
        }
        inputRow.addView(inputPrompt)
        inputRow.addView(btnMenu)
        inputRow.addView(btnEnviar)

        root.addView(headerRow)
        root.addView(chatScrollView)
        root.addView(typingIndicator)
        root.addView(inputRow)
        setContentView(root)

        tts = TextToSpeech(this) { st ->
            if (st == TextToSpeech.SUCCESS) {
                tts?.language = Locale("pt", "BR")
                ttsPronto = true
            }
        }
        acordarEIniciar()
    }

    // ============ MENU PRINCIPAL ============
    private fun abrirMenuPrincipal() {
        val estadoMotor = consultarEstadoMotor()
        val itens = arrayOf(
            "➕ Nova conversa",
            "📜 Conversas antigas",
            "💾 Exportar conversa atual",
            "🗑 Apagar conversa atual",
            "🔍 Buscar no histórico",
            "──────── Comandos ────────",
            "📊 Status do sistema",
            "❓ Ajuda",
            "🤖 Modo Autônomo",
            "──────── Motor IA ────────",
            "🟢 Acordar IA (8080) [$estadoMotor]",
            "💤 Dormir (0 RAM)",
            "──────── Utilidades ────────",
            "🎤 Falar (voz)",
            "🌐 Abrir Web",
            "🖼 Mídia",
            "──────── Sistema ────────",
            "❌ Fechar app"
        )
        AlertDialog.Builder(this)
            .setTitle("☰ Menu Kael")
            .setItems(itens) { dialog, idx ->
                dialog.dismiss()
                aoClicarMenu(idx)
            }
            .setNegativeButton("Cancelar", null)
            .show()
    }

    private fun aoClicarMenu(idx: Int) {
        when (idx) {
            0 -> novaConversa()
            1 -> listarConversasAntigas()
            2 -> exportarConversaAtual()
            3 -> apagarConversaAtual()
            5 -> buscarNoHistorico()
            6 -> despacharTextoOuComando("/status")
            6 -> despacharTextoOuComando("/ajuda")
            7 -> { inputPrompt?.setText("/autonomo "); inputPrompt?.requestFocus() }
            9 -> controlarSono("acordar")
            10 -> controlarSono("dormir")
            12 -> verificarPermissaoEEscutar()
            13 -> { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("http://127.0.0.1:8000"))); finish() }
            14 -> abrirMidiaNoVisualizador("http://127.0.0.1:8000/kael/media/listar")
            16 -> { finishAffinity() }
        }
    }

    // ============ CONVERSAS ============
    private fun novaConversa() {
        val input = EditText(this).apply {
            hint = "Nome da conversa"
            setText("Conversa ${SimpleDateFormat("dd/MM HH:mm", Locale.getDefault()).format(Date())}")
        }
        AlertDialog.Builder(this)
            .setTitle("➕ Nova conversa")
            .setView(input)
            .setPositiveButton("Criar") { _, _ ->
                val titulo = input.text.toString().trim().ifBlank { "Conversa sem nome" }
                val id = db?.criarConversa(titulo) ?: 1L
                conversaAtualId = id
                prefs.edit().putLong("conversa_atual", id).apply()
                chatContainer?.removeAllViews()
                Toast.makeText(this, "✅ Nova conversa: $titulo", Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("Cancelar", null)
            .show()
    }

    private fun listarConversasAntigas() {
        val conversas = db?.listarConversas() ?: return
        if (conversas.length() == 0) {
            Toast.makeText(this, "Nenhuma conversa salva", Toast.LENGTH_SHORT).show()
            return
        }
        val fmt = SimpleDateFormat("dd/MM HH:mm", Locale.getDefault())
        val itens = Array(conversas.length()) { i ->
            val c = conversas.getJSONObject(i)
            val ts = c.optString("atualizada_em", "0").toLongOrNull() ?: System.currentTimeMillis()
            val atual = if (c.getLong("id") == conversaAtualId) " ▶" else ""
            "💬 ${c.getString("titulo")} (${"${fmt.format(Date(ts))}"})$atual"
        }
        AlertDialog.Builder(this)
            .setTitle("📜 Conversas antigas")
            .setItems(itens) { dialog, idx ->
                dialog.dismiss()
                val c = conversas.getJSONObject(idx)
                conversaAtualId = c.getLong("id")
                prefs.edit().putLong("conversa_atual", conversaAtualId).apply()
                carregarConversaAtual()
                Toast.makeText(this, "📂 Aberta: ${c.getString("titulo")}", Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("Cancelar", null)
            .show()
    }

    private fun exportarConversaAtual() {
        val json = db?.exportarConversa(conversaAtualId) ?: return
        try {
            val dir = getExternalFilesDir(null)
            val arquivo = File(dir, "conversa_${conversaAtualId}.json")
            arquivo.writeText(json, Charsets.UTF_8)
            Toast.makeText(this, "💾 Salvo em: ${arquivo.absolutePath}", Toast.LENGTH_LONG).show()
        } catch (e: Exception) {
            Toast.makeText(this, "❌ Falha ao exportar: ${e.message}", Toast.LENGTH_SHORT).show()
        }
    }

    private fun apagarConversaAtual() {
        AlertDialog.Builder(this)
            .setTitle("🗑 Apagar conversa?")
            .setMessage("Esta conversa e todas as mensagens serão removidas.")
            .setPositiveButton("Apagar") { _, _ ->
                db?.deletarConversa(conversaAtualId)
                val restantes = db?.listarConversas()
                if (restantes != null && restantes.length() > 0) {
                    conversaAtualId = restantes.getJSONObject(0).getLong("id")
                } else {
                    conversaAtualId = db?.criarConversa("Conversa Principal") ?: 1L
                }
                prefs.edit().putLong("conversa_atual", conversaAtualId).apply()
                carregarConversaAtual()
                Toast.makeText(this, "✅ Conversa apagada", Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("Cancelar", null)
            .show()
    }

    // ============ CHAT ============
    private fun carregarConversaAtual() {
        db?.let { database ->
            val mensagens = database.carregarMensagens(conversaAtualId)
            chatContainer?.removeAllViews()
            for (i in 0 until mensagens.length()) {
                val msg = mensagens.getJSONObject(i)
                anexarMensagemChat(msg.getString("autor"), msg.getString("texto"), salvar = false)
            }
        }
    }

    private fun copiarParaClipboard(texto: String) {
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        val clip = ClipData.newPlainText("Kael", texto)
        clipboard.setPrimaryClip(clip)
        Toast.makeText(this, "📋 Copiado!", Toast.LENGTH_SHORT).show()
    }

    private fun anexarMensagemChat(autor: String, texto: String, salvar: Boolean = true) {
        val d = resources.displayMetrics.density
        val ehUsuario = autor == "Tu"
        val limpo = texto.replace(Regex("[*`]+"), "").trim()
        val bolha = TextView(this).apply {
            text = if (ehUsuario) "Você\n$limpo" else "Kael\n$limpo"
            textSize = 14f
            setTextColor(Color.parseColor(if (ehUsuario) "#EFF6FF" else "#E2E8F0"))
            background = criarFundoArredondado(
                if (ehUsuario) "#1D4ED8" else "#1E293B",
                if (ehUsuario) "#3B82F6" else "#334155",
                16f, 1
            )
            setPadding((14 * d).toInt(), (10 * d).toInt(), (14 * d).toInt(), (10 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = (8 * d).toInt()
            }
            setTextIsSelectable(true)
            setOnLongClickListener {
                copiarParaClipboard(texto)
                true
            }
        }
        val anim = AlphaAnimation(0f, 1f).apply { duration = 300 }
        bolha.startAnimation(anim)
        chatContainer?.addView(bolha)
        if (salvar) db?.salvarMensagem(conversaAtualId, autor, texto)
        if (!ehUsuario) {
            extrairReferenciasMidia(texto).forEach { ref ->
                val nome = ref.substringAfterLast("/")
                val rotulo = if (nome.lowercase(Locale.ROOT).endsWith(".mp4")) "▶ Vídeo: $nome" else "🖼 Imagem: $nome"
                val btnAbrir = criarBotaoEstilizado(rotulo, "#0F172A", "#93C5FD").apply {
                    layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                        bottomMargin = (8 * d).toInt()
                    }
                    setOnClickListener { abrirMidiaNoVisualizador(ref) }
                }
                chatContainer?.addView(btnAbrir)
            }
        }
        chatScrollView?.post { chatScrollView?.fullScroll(ScrollView.FOCUS_DOWN) }
    }

    private fun mostrarTypingIndicator(mostrar: Boolean) {
        typingIndicator?.visibility = if (mostrar) View.VISIBLE else View.GONE
        if (mostrar) chatScrollView?.post { chatScrollView?.fullScroll(ScrollView.FOCUS_DOWN) }
    }

    private fun despacharTextoOuComando(txt: String) {
        anexarMensagemChat("Tu", txt)
        val low = txt.lowercase(Locale.getDefault())
        if (low.contains("pode dormir") || low == "dormir" || low.contains("vai dormir") || low.contains("boa noite")) {
            controlarSono("dormir")
        } else if (low.contains("acordar motor") || low.contains("acorda motor")) {
            controlarSono("acordar")
        } else {
            enviarParaKael(txt)
        }
    }

    // ============ MOTOR / BACKEND ============
    private fun acordarEIniciar() {
        Thread {
            garantirTermuxEPorta8000()
            val estadoAtual = consultarEstadoMotor()
            val estadoMotor = if (estadoAtual.equals("ACORDADO", ignoreCase = true) || estadoAtual.equals("ONLINE", ignoreCase = true)) {
                estadoAtual
            } else {
                postarKaelSleep("acordar")
            }
            mainHandler.post {
                statusBadge?.text = if (estadoMotor.equals("ACORDADO", ignoreCase = true)) "🟢 API ONLINE" else "🟡 API OFFLINE"
            }
        }.start()
    }

    private fun controlarSono(acao: String) {
        Thread {
            garantirTermuxEPorta8000()
            val novoEstado = postarKaelSleep(acao)
            mainHandler.post {
                statusBadge?.text = if (novoEstado.equals("ACORDADO", ignoreCase = true)) "🟢 API ONLINE" else "🟡 API OFFLINE"
                val msgVoz = when {
                    acao == "dormir" -> "Motor em repouso."
                    else -> "Motor acordado."
                }
                anexarMensagemChat("Kael", msgVoz)
                if (ttsPronto) tts?.speak(msgVoz, TextToSpeech.QUEUE_FLUSH, null, "kael_sleep")
            }
        }.start()
    }

    private fun consultarEstadoMotor(): String = try {
        val c = URL("http://127.0.0.1:8000/kael-sleep").openConnection() as HttpURLConnection
        c.connectTimeout = 1000; c.readTimeout = 1500; c.requestMethod = "GET"
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", "DORMINDO")
    } catch (_: Exception) { "DORMINDO" }

    private fun postarKaelSleep(acao: String): String = try {
        val c = (URL("http://127.0.0.1:8000/kael-sleep").openConnection() as HttpURLConnection).apply {
            connectTimeout = 4000; readTimeout = 120000; requestMethod = "POST"; doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        OutputStreamWriter(c.outputStream, "UTF-8").use {
            it.write(JSONObject().put("acao", acao).toString()); it.flush()
        }
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", if (acao == "dormir") "DORMINDO" else "ACORDADO")
    } catch (_: Exception) { "ERRO" }

    private fun porta8000Ativa(): Boolean = try {
        val c = URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection
        c.connectTimeout = 800; c.readTimeout = 800; c.requestMethod = "GET"
        val ok = c.responseCode in 200..299; c.disconnect(); ok
    } catch (_: Exception) { false }

    private fun dispararKaelShNoTermux(modo: String = "acordar") {
        val intentCmd = Intent("com.termux.RUN_COMMAND").apply {
            setClassName("com.termux", "com.termux.app.RunCommandService")
            putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/home/.shortcuts/Kael.sh")
            putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arrayOf(modo))
            putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intentCmd) else startService(intentCmd)
        } catch (_: Exception) {
            try { startService(intentCmd) } catch (_: Exception) {}
        }
    }

    private fun garantirTermuxEPorta8000(): Boolean {
        if (porta8000Ativa()) return true
        dispararKaelShNoTermux("acordar")
        for (i in 1..8) { Thread.sleep(350); if (porta8000Ativa()) return true }
        mainHandler.post {
            try {
                val launchTermux = packageManager.getLaunchIntentForPackage("com.termux")?.apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                }
                if (launchTermux != null) startActivity(launchTermux)
            } catch (_: Exception) {}
        }
        Thread.sleep(1400)
        dispararKaelShNoTermux("acordar")
        mainHandler.post {
            try {
                val voltarKael = Intent(this, KaelAssistActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                }
                startActivity(voltarKael)
            } catch (_: Exception) {}
        }
        for (i in 1..20) { Thread.sleep(400); if (porta8000Ativa()) return true }
        return false
    }

    // ============ VOZ ============
    private fun verificarPermissaoEEscutar() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 101)
            return
        }
        iniciarEscuta()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 101 && grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            iniciarEscuta()
        } else {
            Toast.makeText(this, "Permissão de microfone negada.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun iniciarEscuta() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(this, "Voz indisponível.", Toast.LENGTH_SHORT).show()
            return
        }
        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(p: Bundle?) { Toast.makeText(this@KaelAssistActivity, "Ouvindo...", Toast.LENGTH_SHORT).show() }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(v: Float) {}
                override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onError(err: Int) { Toast.makeText(this@KaelAssistActivity, "Não captei ($err).", Toast.LENGTH_SHORT).show() }
                override fun onResults(res: Bundle?) {
                    val txt = res?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim().orEmpty()
                    if (txt.isEmpty()) { Toast.makeText(this@KaelAssistActivity, "Sem fala.", Toast.LENGTH_SHORT).show(); return }
                    despacharTextoOuComando(txt)
                }
                override fun onPartialResults(p: Bundle?) {}
                override fun onEvent(t: Int, p: Bundle?) {}
            })
        }
        recognizer?.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
        })
    }

    // ============ ENVIO ============
    private fun enviarParaKael(msg: String) {
        mostrarTypingIndicator(true)
        Thread {
            val pronta = garantirTermuxEPorta8000()
            if (!pronta) {
                mainHandler.post {
                    mostrarTypingIndicator(false)
                    anexarMensagemChat("Kael", "API 8000 offline. Abra o Termux e rode 'python3 kael_app.py start'.")
                }
                return@Thread
            }
            val resp = try {
                val c = (URL("http://127.0.0.1:8000/chat").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 5000; readTimeout = 60000; requestMethod = "POST"; doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                }
                OutputStreamWriter(c.outputStream, "UTF-8").use {
                    it.write(JSONObject().put("message", msg).toString()); it.flush()
                }
                val raw = BufferedReader(InputStreamReader(if (c.responseCode in 200..299) c.inputStream else c.errorStream, "UTF-8")).use { it.readText() }
                c.disconnect()
                JSONObject(raw).optString("reply", raw).ifBlank { "Sem resposta do Kael." }
            } catch (e: Exception) {
                "Falha no Kael: ${e.message}"
            }
            mainHandler.post {
                mostrarTypingIndicator(false)
                anexarMensagemChat("Kael", resp)
                if (ttsPronto) tts?.speak(resp.replace(Regex("[*#`]+"), "").take(500), TextToSpeech.QUEUE_FLUSH, null, "kael_reply")
            }
        }.start()
    }

    override fun onDestroy() {
        recognizer?.destroy()
        tts?.shutdown()
        db?.close()
        super.onDestroy()
    }


    private fun buscarNoHistorico() {
        val input = EditText(this).apply {
            hint = "Palavra-chave para buscar"
        }
        AlertDialog.Builder(this)
            .setTitle("🔍 Buscar no histórico")
            .setView(input)
            .setPositiveButton("Buscar") { _, _ ->
                val query = input.text.toString().trim()
                if (query.isNotEmpty()) {
                    val search = KaelSearch(this)
                    val resultados = search.buscarMensagens(query)
                    if (resultados.length() == 0) {
                        Toast.makeText(this, "Nenhum resultado encontrado", Toast.LENGTH_SHORT).show()
                    } else {
                        val msgs = StringBuilder("🔍 Resultados para '$query':\n\n")
                        for (i in 0 until resultados.length()) {
                            val msg = resultados.getJSONObject(i)
                            val autor = msg.getString("autor")
                            val texto = msg.getString("texto").take(100)
                            msgs.append("$autor: $texto\n\n")
                        }
                        despacharTextoOuComando(msgs.toString())
                    }
                }
            }
            .setNegativeButton("Cancelar", null)
            .show()
    }

    private fun extrairReferenciasMidia(texto: String): List<String> {
        val regex = Regex("""(/data/data/com\.termux/files/home/Kael_ia/data/media/(?:imagens|videos)/[^\s`'"]+|/sdcard/DCIM/KaelMidia/[^\s`'"]+|/kael/media/[^\s`'"]+)""", RegexOption.IGNORE_CASE)
        return regex.findAll(texto).map { it.value.trim().trimEnd('.', ',', ';', ':', ')', ']') }.distinct().toList()
    }

    private fun abrirMidiaNoVisualizador(ref: String) {
        val low = ref.lowercase(Locale.ROOT)
        val ehVideo = low.endsWith(".mp4") || low.endsWith(".webm") || low.endsWith(".mov")
        val mime = if (ehVideo) "video/*" else "image/*"
        try {
            val uri = when {
                ref.startsWith("http://") || ref.startsWith("https://") -> Uri.parse(ref)
                ref.startsWith("/kael/media/") -> Uri.parse("http://127.0.0.1:8000$ref")
                else -> Uri.fromFile(File(ref))
            }
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, mime)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            startActivity(intent)
        } catch (_: Exception) {}
    }
}
