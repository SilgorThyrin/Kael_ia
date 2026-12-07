package com.kael.assist

import android.Manifest
import android.app.Activity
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
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

class KaelAssistActivity : Activity() {
    private fun getApiStatusDireto(): String {
        return try {
            val url = java.net.URL("http://127.0.0.1:8000/health")
            val conn = url.openConnection() as java.net.HttpURLConnection
            conn.connectTimeout = 2000
            conn.readTimeout = 2000
            val status = if (conn.responseCode == 200) "ONLINE" else "OFFLINE"
            conn.disconnect()
            status
        } catch (e: Exception) {
            "OFFLINE"
        }
    }
            } catch (e: Exception) {
                apiRespondendo = false
                runOnUiThread {
                    motorBadgeView?.text = "API 8000: \${getApiStatusDireto()} | Motor 8080: \${getMotorStatusText()}"
                }
            }
        }.start()
    }
    private val mainHandler = Handler(Looper.getMainLooper())
    private var statusView: TextView? = null
    private var motorBadgeView: TextView? = null
    private var chatContainer: LinearLayout? = null
    private var chatScrollView: ScrollView? = null
    private var inputPrompt: EditText? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsPronto = false

    private fun criarFundoArredondado(
        corFundo: String,
        corBorda: String? = null,
        raioDp: Float = 24f,
        bordaPx: Int = 2
    ): GradientDrawable {
        val densidade = resources.displayMetrics.density
        return GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = raioDp * densidade
            setColor(Color.parseColor(corFundo))
            if (corBorda != null) {
                setStroke(bordaPx, Color.parseColor(corBorda))
            }
        }
    }

    private fun criarBotaoEstilizado(
        texto: String,
        corFundo: String,
        corTexto: String = "#F8FAFC",
        peso: Float = 0f
    ): Button {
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
                layoutParams = LinearLayout.LayoutParams(
                    0,
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    peso
                ).apply {
                    marginEnd = (6 * densidade).toInt()
                }
            } else {
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply {
                    marginEnd = (6 * densidade).toInt()
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val d = resources.displayMetrics.density
        val padTela = (16 * d).toInt()

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(padTela, (20 * d).toInt(), padTela, padTela)
            setBackgroundColor(Color.parseColor("#090D16"))
        }
        val headerCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = criarFundoArredondado("#111827", "#1E293B", 20f, 2)
            setPadding((16 * d).toInt(), (14 * d).toInt(), (16 * d).toInt(), (14 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { bottomMargin = (12 * d).toInt() }
        }

        val titulo = TextView(this).apply {
            text = "Kael Assist"
            setTextColor(Color.parseColor("#F8FAFC"))
            textSize = 21f
        }
        motorBadgeView = TextView(this).apply {
            text = "API 8000: ${getApiStatusDireto()} | Motor 8080: standby"
            setTextColor(Color.parseColor("#34D399"))
            textSize = 12f
            setPadding(0, (4 * d).toInt(), 0, (4 * d).toInt())
        }
        statusView = TextView(this).apply {
            text = "Preparando ambiente..."
            setTextColor(Color.parseColor("#93C5FD"))
            textSize = 13f
        }

        headerCard.addView(titulo)
        headerCard.addView(motorBadgeView)
        headerCard.addView(statusView)

        chatContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding((10 * d).toInt(), (10 * d).toInt(), (10 * d).toInt(), (10 * d).toInt())
        }
        chatScrollView = ScrollView(this).apply {
            background = criarFundoArredondado("#0F172A", "#1E293B", 20f, 2)
            addView(chatContainer)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                0,
                1f
            ).apply { bottomMargin = (10 * d).toInt() }
        }

        val inputRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { bottomMargin = (10 * d).toInt() }
        }
        inputPrompt = EditText(this).apply {
            hint = "Digite uma mensagem ou comando..."
            setHintTextColor(Color.parseColor("#64748B"))
            setTextColor(Color.parseColor("#F8FAFC"))
            textSize = 14f
            background = criarFundoArredondado("#111827", "#334155", 18f, 2)
            setPadding((14 * d).toInt(), (11 * d).toInt(), (14 * d).toInt(), (11 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(
                0,
                LinearLayout.LayoutParams.WRAP_CONTENT,
                1f
            ).apply {
                marginEnd = (8 * d).toInt()
            }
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
        inputRow.addView(btnEnviar)

        val btns1 = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { bottomMargin = (8 * d).toInt() }
        }
        val btnFalar = criarBotaoEstilizado("Falar", "#1E293B", "#E2E8F0", 1f).apply {
            setOnClickListener { verificarPermissaoEEscutar() }
        }
        val btnChat = criarBotaoEstilizado("Abrir Web", "#1E293B", "#E2E8F0", 1f).apply {
            setOnClickListener {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("http://127.0.0.1:8000")))
                finish()
            }
        }
        val btnFechar = criarBotaoEstilizado("Fechar", "#1E293B", "#FCA5A5", 1f).apply {
            layoutParams = (layoutParams as LinearLayout.LayoutParams).apply { marginEnd = 0 }
            setOnClickListener { encerrarTudoAoFechar(); finish() }
        }
        btns1.addView(btnFalar)
        val btnMidia = criarBotaoEstilizado("Mídia", "#1E3A8A", "#EFF6FF", 1f).apply {
            setOnClickListener { abrirMidiaNoVisualizador("http://127.0.0.1:8000/kael/media/listar") }
        }
        btns1.addView(btnMidia)
        btns1.addView(btnChat)
        btns1.addView(btnFechar)

        val btns2 = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        }
        val btnAcordarMotor = criarBotaoEstilizado("Acordar IA (8080)", "#065F46", "#ECFDF5", 1f).apply {
            setOnClickListener { controlarSono("acordar") }
        }
        val btnDormirMotor = criarBotaoEstilizado("Dormir (0 RAM)", "#1F2937", "#CBD5E1", 1f).apply {
            layoutParams = (layoutParams as LinearLayout.LayoutParams).apply { marginEnd = 0 }
            setOnClickListener { controlarSono("dormir") }
        }
        btns2.addView(btnAcordarMotor)
        btns2.addView(btnDormirMotor)

        root.addView(headerCard)
        root.addView(chatScrollView)
        root.addView(inputRow)
        root.addView(btns1)
        root.addView(btns2)
        setContentView(root)

        tts = TextToSpeech(this) { st ->
            if (st == TextToSpeech.SUCCESS) {
                tts?.language = Locale("pt", "BR")
                ttsPronto = true
            }
        }
        acordarEIniciar()
    }

    private fun anexarMensagemChat(autor: String, texto: String) {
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
                16f,
                1
            )
            setPadding((14 * d).toInt(), (10 * d).toInt(), (14 * d).toInt(), (10 * d).toInt())
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                bottomMargin = (8 * d).toInt()
            }
        }
        chatContainer?.addView(bolha)
        if (!ehUsuario) {
            extrairReferenciasMidia(texto).forEach { ref ->
                val nome = ref.substringAfterLast("/")
                val rotulo = if (nome.lowercase(Locale.ROOT).endsWith(".mp4")) "Abrir Vídeo: $nome" else "Abrir Imagem: $nome"
                val btnAbrir = criarBotaoEstilizado(rotulo, "#0F172A", "#93C5FD").apply {
                    layoutParams = LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                    ).apply { bottomMargin = (8 * d).toInt() }
                    setOnClickListener { abrirMidiaNoVisualizador(ref) }
                }
                chatContainer?.addView(btnAbrir)
            }
        }
        chatScrollView?.post { chatScrollView?.fullScroll(ScrollView.FOCUS_DOWN) }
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

    private fun acordarEIniciar() {
        statusView?.text = "Acordando Kael e motor 8080..."
        Thread {
            garantirTermuxEPorta8000()
            val estadoAtual = consultarEstadoMotor()
            val estadoMotor = if (estadoAtual.equals("ACORDADO", ignoreCase = true) || estadoAtual.equals("ONLINE", ignoreCase = true)) {
                estadoAtual
            } else {
                postarKaelSleep("acordar")
            }
            mainHandler.post {
                val apiStatus = if (apiRespondendo) "ONLINE" else "OFFLINE"

                motorBadgeView?.text = "API 8000: ${getApiStatusDireto()}  |  Motor 8080: $estadoMotor"
                statusView?.text = "Kael e motor prontos."
            }
        }.start()
    }

    private fun encerrarTudoAoFechar() {
        Thread {
            try {
                if (porta8000Ativa()) {
                    val c = (URL("http://127.0.0.1:8000/kael-sleep").openConnection() as HttpURLConnection).apply {
                        connectTimeout = 1500
                        readTimeout = 3000
                        requestMethod = "POST"
                        doOutput = true
                        setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    }
                    OutputStreamWriter(c.outputStream, "UTF-8").use {
                        it.write(JSONObject().put("acao", "dormir").toString())
                        it.flush()
                    }
                apiRespondendo = true
                    c.disconnect()
                }
            } catch (_: Exception) {}
            dispararKaelShNoTermux("fechar")
        }.start()
    }

    private fun controlarSono(acao: String) {
        statusView?.text = if (acao == "dormir") {
            "Colocando motor em repouso..."
        } else {
            "Acordando motor local (aguarde o carregamento)..."
        }
        Thread {
            garantirTermuxEPorta8000()
            val novoEstado = postarKaelSleep(acao)
            mainHandler.post {
                val apiStatus = if (apiRespondendo) "ONLINE" else "OFFLINE"

                motorBadgeView?.text = "API 8000: ${getApiStatusDireto()}  |  Motor 8080: $novoEstado"
                val falhou = novoEstado.equals("ERRO", ignoreCase = true) || novoEstado.isBlank()
                val msgVoz = when {
                    falhou -> "Não consegui confirmar o estado do motor 8080 ($novoEstado). Verifique o Termux."
                    acao == "dormir" -> "Motor em repouso. Memória RAM liberada."
                    else -> "Motor local acordado e pronto."
                }
                statusView?.text = msgVoz
                anexarMensagemChat("Kael", msgVoz)
                if (ttsPronto) tts?.speak(msgVoz, TextToSpeech.QUEUE_FLUSH, null, "kael_sleep")
            }
        }.start()
    }

    private fun consultarEstadoMotor(): String = try {
        val c = URL("http://127.0.0.1:8000/kael-sleep").openConnection() as HttpURLConnection
        c.connectTimeout = 1000
        c.readTimeout = 1500
        c.requestMethod = "GET"
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", "DORMINDO")
    } catch (_: Exception) {
        "DORMINDO"
    }

    private fun postarKaelSleep(acao: String): String = try {
        val c = (URL("http://127.0.0.1:8000/kael-sleep").openConnection() as HttpURLConnection).apply {
            connectTimeout = 4000
            readTimeout = 120000
            requestMethod = "POST"
            doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        OutputStreamWriter(c.outputStream, "UTF-8").use {
            it.write(JSONObject().put("acao", acao).toString())
            it.flush()
        }
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", if (acao == "dormir") "DORMINDO" else "ACORDADO")
    } catch (_: Exception) {
        "ERRO"
    }

    private fun verificarPermissaoEEscutar() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 101)
            return
        }
        iniciarEscuta()
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 101 && grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            iniciarEscuta()
        } else {
            statusView?.text = "Permissão de microfone negada."
        }
    }

    private fun porta8000Ativa(): Boolean = try {
        val c = URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection
        c.connectTimeout = 800
        c.readTimeout = 800
        c.requestMethod = "GET"
        val ok = c.responseCode in 200..299
        c.disconnect()
        ok
    } catch (_: Exception) {
        false
    }

    private fun dispararKaelShNoTermux(modo: String = "acordar") {
        val intentCmd = Intent("com.termux.RUN_COMMAND").apply {
            setClassName("com.termux", "com.termux.app.RunCommandService")
            putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/home/.shortcuts/Kael.sh")
            putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arrayOf(modo))
            putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(intentCmd)
            } else {
                startService(intentCmd)
            }
        } catch (_: Exception) {
            try {
                startService(intentCmd)
            } catch (_: Exception) {
            }
        }
    }

    private fun garantirTermuxEPorta8000(): Boolean {
        if (porta8000Ativa()) return true
        dispararKaelShNoTermux("acordar")
        for (i in 1..8) {
            Thread.sleep(350)
            if (porta8000Ativa()) return true
        }
        mainHandler.post {
            try {
                val launchTermux = packageManager.getLaunchIntentForPackage("com.termux")?.apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                }
                if (launchTermux != null) startActivity(launchTermux)
            } catch (_: Exception) {
            }
        }
        Thread.sleep(1400)
        dispararKaelShNoTermux("acordar")
        mainHandler.post {
            try {
                val voltarKael = Intent(this, KaelAssistActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                }
                startActivity(voltarKael)
            } catch (_: Exception) {
            }
        }
        for (i in 1..20) {
            Thread.sleep(400)
            if (porta8000Ativa()) return true
        }
        return false
    }

    private fun iniciarEscuta() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            statusView?.text = "Voz indisponível. Digite na caixa."
            return
        }
        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(p: Bundle?) { statusView?.text = "Ouvindo... fale agora" }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(v: Float) {}
                override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() { statusView?.text = "Processando..." }
                override fun onError(err: Int) { statusView?.text = "Não captei ($err). Toque em Falar ou digite." }
                override fun onResults(res: Bundle?) {
                    val txt = res?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim().orEmpty()
                    if (txt.isEmpty()) {
                        statusView?.text = "Sem fala. Toque em Falar."
                        return
                    }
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

    private fun enviarParaKael(msg: String) {
        statusView?.text = "Consultando Kael..."
        Thread {
            val pronta = garantirTermuxEPorta8000()
            if (!pronta) {
                mainHandler.post {
                    statusView?.text = "API 8000 offline."
                    anexarMensagemChat(
                        "Kael",
                        "A API na porta 8000 não respondeu em segundo plano. Abra o Termux ou rode 'python3 kael_app.py acordar' e tente novamente."
                    )
                }
                return@Thread
            }
            val resp = try {
                val c = (URL("http://127.0.0.1:8000/chat").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 5000
                    readTimeout = 60000
                    requestMethod = "POST"
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                }
                OutputStreamWriter(c.outputStream, "UTF-8").use {
                    it.write(JSONObject().put("message", msg).toString())
                    it.flush()
                }
                val raw = BufferedReader(
                    InputStreamReader(
                        if (c.responseCode in 200..299) c.inputStream else c.errorStream,
                        "UTF-8"
                    )
                ).use { it.readText() }
                c.disconnect()
                JSONObject(raw).optString("reply", raw).ifBlank { "Sem resposta do Kael." }
            } catch (e: Exception) {
                "Falha no Kael (127.0.0.1:8000): ${e.message}"
            }
            val est = consultarEstadoMotor()
            mainHandler.post {
                val apiStatus = if (apiRespondendo) "ONLINE" else "OFFLINE"

                motorBadgeView?.text = "API 8000: ${getApiStatusDireto()}  |  Motor 8080: $est"
                statusView?.text = "Kael respondeu."
                anexarMensagemChat("Kael", resp)
                if (ttsPronto) {
                    tts?.speak(
                        resp.replace(Regex("[*#`_]+"), "").replace(Regex("\\n+"), ". ").take(400),
                        TextToSpeech.QUEUE_FLUSH,
                        null,
                        "kael_reply"
                    )
                }
            }
        }.start()
    }

    override fun onDestroy() {
        if (isFinishing) {
            encerrarTudoAoFechar()
        }
        recognizer?.destroy()
        tts?.shutdown()
        super.onDestroy()
    }

    private fun extrairReferenciasMidia(texto: String): List<String> {
        val regex = Regex("""(/data/data/com\.termux/files/home/Kael_ia/data/media/(?:imagens|videos)/[^\s`'"]+|/sdcard/DCIM/KaelMidia/[^\s`'"]+|/kael/media/[^\s`'"]+)""", RegexOption.IGNORE_CASE)
        return regex.findAll(texto)
            .map { it.value.trim().trimEnd('.', ',', ';', ':', ')', ']') }
            .distinct()
            .toList()
    }

    private fun abrirMidiaNoVisualizador(ref: String) {
        val low = ref.lowercase(Locale.ROOT)
        val ehVideo = low.endsWith(".mp4") || low.endsWith(".webm") || low.endsWith(".mov")
        val mime = if (ehVideo) "video/*" else "image/*"
        try {
            val uri = when {
                ref.startsWith("http://") || ref.startsWith("https://") -> Uri.parse(ref)
                ref.startsWith("/kael/media/") -> Uri.parse("http://127.0.0.1:8000$ref")
                else -> Uri.fromFile(java.io.File(ref))
            }
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, mime)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            startActivity(intent)
        } catch (_: Exception) {
            try {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("http://127.0.0.1:8000")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            } catch (_: Exception) {}
        }
    }


    private fun executarEvolucaoTermux(topico: String) {
        Thread {
            try {
                val cmd = "python3 ~/Kael_ia/scripts/auto_evolucao.py \"\$topico\""
                val process = Runtime.getRuntime().exec(arrayOf("sh", "-c", cmd))
                val result = process.inputStream.bufferedReader().readText()
                mainHandler.post {
                    anexarMensagemChat("Kael", "Evolução registrada: \$result")
                    if (ttsPronto) tts?.speak("Pesquisa concluída e aprendizados salvos.", TextToSpeech.QUEUE_FLUSH, null, "kael_evolucao")
                }
            } catch (e: Exception) {
                mainHandler.post {
                    anexarMensagemChat("Kael", "Falha ao executar evolução: \${e.message}")
                }
            }
        }.start()
    }
}