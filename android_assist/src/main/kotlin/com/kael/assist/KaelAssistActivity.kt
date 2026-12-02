package com.kael.assist

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

class KaelAssistActivity : Activity() {
    private val mainHandler = Handler(Looper.getMainLooper())
    private var statusView: TextView? = null
    private var motorBadgeView: TextView? = null
    private var replyView: TextView? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsPronto = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 64, 48, 48)
            setBackgroundColor(Color.parseColor("#111827"))
        }
        val titulo = TextView(this).apply { text = "Kael Assist"; setTextColor(Color.WHITE); textSize = 22f }
        motorBadgeView = TextView(this).apply { text = "Motor: verificando..."; setTextColor(Color.parseColor("#A7F3D0")); textSize = 13f; setPadding(0, 6, 0, 6) }
        statusView = TextView(this).apply { text = "Preparando..."; setTextColor(Color.parseColor("#93C5FD")); textSize = 15f; setPadding(0, 10, 0, 14) }
        replyView = TextView(this).apply { text = ""; setTextColor(Color.parseColor("#E5E7EB")); textSize = 16f; setPadding(0, 8, 0, 24) }

        val btns1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val btnFalar = Button(this).apply { text = "Falar"; setOnClickListener { verificarPermissaoEEscutar() } }
        val btnChat = Button(this).apply { text = "Abrir Chat"; setOnClickListener { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("http://127.0.0.1:8000"))); finish() } }
        val btnFechar = Button(this).apply { text = "Fechar"; setOnClickListener { finish() } }
        btns1.addView(btnFalar); btns1.addView(btnChat); btns1.addView(btnFechar)

        val btns2 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 12, 0, 0) }
        val btnAcordarMotor = Button(this).apply { text = "Acordar IA (8080)"; setOnClickListener { controlarSono("acordar") } }
        val btnDormirMotor = Button(this).apply { text = "Dormir (0 RAM)"; setOnClickListener { controlarSono("dormir") } }
        btns2.addView(btnAcordarMotor); btns2.addView(btnDormirMotor)

        root.addView(titulo); root.addView(motorBadgeView); root.addView(statusView); root.addView(replyView); root.addView(btns1); root.addView(btns2)
        setContentView(root)

        tts = TextToSpeech(this) { st -> if (st == TextToSpeech.SUCCESS) { tts?.language = Locale("pt", "BR"); ttsPronto = true } }
        acordarEIniciar()
    }

    private fun acordarEIniciar() {
        statusView?.text = "Acordando Kael..."
        Thread {
            if (!porta8000Ativa()) {
                dispararKaelShNoTermux("acordar")
                for (i in 1..25) { Thread.sleep(350); if (porta8000Ativa()) break }
            }
            val estadoMotor = consultarEstadoMotor()
            mainHandler.post {
                motorBadgeView?.text = "API 8000: ONLINE | Motor 8080: $estadoMotor"
                verificarPermissaoEEscutar()
            }
        }.start()
    }

    private fun controlarSono(acao: String) {
        statusView?.text = if (acao == "dormir") "Colocando motor para dormir..." else "Acordando motor local..."
        Thread {
            if (!porta8000Ativa()) {
                dispararKaelShNoTermux("acordar")
                for (i in 1..20) { Thread.sleep(350); if (porta8000Ativa()) break }
            }
            val novoEstado = postarKaelSleep(acao)
            mainHandler.post {
                motorBadgeView?.text = "API 8000: ONLINE | Motor 8080: $novoEstado"
                val msgVoz = if (acao == "dormir") "Motor em repouso. Memória RAM liberada." else "Motor local acordado e pronto."
                statusView?.text = msgVoz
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
            connectTimeout = 2000; readTimeout = 35000; requestMethod = "POST"; doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        OutputStreamWriter(c.outputStream, "UTF-8").use { it.write(JSONObject().put("acao", acao).toString()); it.flush() }
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", if (acao == "dormir") "DORMINDO" else "ACORDADO")
    } catch (_: Exception) { "ERRO" }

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
            statusView?.text = "Permissão de microfone negada."
        }
    }

    private fun porta8000Ativa(): Boolean = try {
        val c = URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection
        c.connectTimeout = 800; c.readTimeout = 800; c.requestMethod = "GET"
        val ok = c.responseCode in 200..299; c.disconnect(); ok
    } catch (_: Exception) { false }

    private fun dispararKaelShNoTermux(modo: String = "acordar") = try {
        startService(Intent("com.termux.RUN_COMMAND").apply {
            setClassName("com.termux", "com.termux.app.RunCommandService")
            putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/home/.shortcuts/Kael.sh")
            putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arrayOf(modo))
            putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
        })
    } catch (_: Exception) {}

    private fun iniciarEscuta() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) { statusView?.text = "Voz indisponível. Use Abrir Chat."; return }
        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(p: Bundle?) { statusView?.text = "Ouvindo... fale agora" }
                override fun onBeginningOfSpeech() {} ; override fun onRmsChanged(v: Float) {} ; override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() { statusView?.text = "Processando..." }
                override fun onError(err: Int) { statusView?.text = "Não captei ($err). Toque em Falar." }
                override fun onResults(res: Bundle?) {
                    val txt = res?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim().orEmpty()
                    if (txt.isEmpty()) { statusView?.text = "Sem fala. Toque em Falar."; return }
                    statusView?.text = "Você: \"$txt\""
                    val low = txt.lowercase(Locale("pt", "BR"))
                    if (low.contains("pode dormir") || low == "dormir" || low.contains("vai dormir") || low.contains("boa noite")) {
                        controlarSono("dormir")
                    } else if (low.contains("acordar motor") || low.contains("acorda motor")) {
                        controlarSono("acordar")
                    } else {
                        enviarParaKael(txt)
                    }
                }
                override fun onPartialResults(p: Bundle?) {} ; override fun onEvent(t: Int, p: Bundle?) {}
            })
        }
        recognizer?.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
        })
    }

    private fun enviarParaKael(msg: String) {
        Thread {
            val resp = try {
                val c = (URL("http://127.0.0.1:8000/chat").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 5000; readTimeout = 60000; requestMethod = "POST"; doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                }
                OutputStreamWriter(c.outputStream, "UTF-8").use { it.write(JSONObject().put("message", msg).toString()); it.flush() }
                val raw = BufferedReader(InputStreamReader(if (c.responseCode in 200..299) c.inputStream else c.errorStream, "UTF-8")).use { it.readText() }
                c.disconnect(); JSONObject(raw).optString("reply", raw).ifBlank { "Sem resposta do Kael." }
            } catch (e: Exception) { "Falha no Kael (127.0.0.1:8000): ${e.message}" }
            val est = consultarEstadoMotor()
            mainHandler.post {
                motorBadgeView?.text = "API 8000: ONLINE | Motor 8080: $est"
                statusView?.text = "Kael respondeu:"; replyView?.text = resp
                if (ttsPronto) tts?.speak(resp.replace(Regex("[*#`]+"), "").take(500), TextToSpeech.QUEUE_FLUSH, null, "kael_reply")
            }
        }.start()
    }

    override fun onDestroy() { recognizer?.destroy(); tts?.shutdown(); super.onDestroy() }
}
