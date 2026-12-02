package com.kael.assist

import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.service.voice.VoiceInteractionSession
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.view.View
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

class KaelAssistSessionService : android.service.voice.VoiceInteractionSessionService() {
    override fun onNewSession(args: Bundle?): VoiceInteractionSession = KaelAssistSession(this)
}

class KaelAssistSession(context: Context) : VoiceInteractionSession(context) {
    private val mainHandler = Handler(Looper.getMainLooper())
    private var statusView: TextView? = null
    private var motorBadgeView: TextView? = null
    private var chatHistoryView: TextView? = null
    private var chatScrollView: ScrollView? = null
    private var inputPrompt: EditText? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsPronto = false

    override fun onCreateContentView(): View {
        val root = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(36, 36, 36, 36)
            setBackgroundColor(Color.parseColor("#111827"))
        }
        val titulo = TextView(context).apply { text = "Kael Assist"; setTextColor(Color.WHITE); textSize = 20f }
        motorBadgeView = TextView(context).apply { text = "Motor: verificando..."; setTextColor(Color.parseColor("#A7F3D0")); textSize = 12f; setPadding(0, 4, 0, 4) }
        statusView = TextView(context).apply { text = "Preparando..."; setTextColor(Color.parseColor("#93C5FD")); textSize = 13f; setPadding(0, 4, 0, 8) }

        chatHistoryView = TextView(context).apply {
            text = ""
            setTextColor(Color.parseColor("#E5E7EB"))
            textSize = 14f
            setPadding(12, 8, 12, 8)
        }
        chatScrollView = ScrollView(context).apply {
            setBackgroundColor(Color.parseColor("#1F2937"))
            addView(chatHistoryView)
        }
        val chatParams = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            340
        )

        val inputRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, 8, 0, 6)
        }
        inputPrompt = EditText(context).apply {
            hint = "Mensagem ou comando..."
            setHintTextColor(Color.parseColor("#9CA3AF"))
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#1F2937"))
            setPadding(16, 10, 16, 10)
            textSize = 13f
        }
        val inputParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        val btnEnviar = Button(context).apply {
            text = "Enviar"
            setOnClickListener {
                val texto = inputPrompt?.text?.toString()?.trim().orEmpty()
                if (texto.isNotEmpty()) {
                    inputPrompt?.setText("")
                    despacharTextoOuComando(texto)
                }
            }
        }
        inputRow.addView(inputPrompt, inputParams)
        inputRow.addView(btnEnviar)

        val btns1 = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
        val btnFalar = Button(context).apply { text = "Falar"; setOnClickListener { iniciarEscuta() } }
        val btnChat = Button(context).apply {
            text = "Abrir Chat"
            setOnClickListener {
                context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("http://127.0.0.1:8000")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                hide()
            }
        }
        val btnFechar = Button(context).apply { text = "Fechar"; setOnClickListener { hide() } }
        btns1.addView(btnFalar); btns1.addView(btnChat); btns1.addView(btnFechar)

        val btns2 = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 8, 0, 0) }
        val btnAcordar = Button(context).apply { text = "Acordar IA"; setOnClickListener { controlarSono("acordar") } }
        val btnDormir = Button(context).apply { text = "Dormir (0 RAM)"; setOnClickListener { controlarSono("dormir") } }
        btns2.addView(btnAcordar); btns2.addView(btnDormir)

        root.addView(titulo)
        root.addView(motorBadgeView)
        root.addView(statusView)
        root.addView(chatScrollView, chatParams)
        root.addView(inputRow)
        root.addView(btns1)
        root.addView(btns2)

        tts = TextToSpeech(context) { st ->
            if (st == TextToSpeech.SUCCESS) {
                tts?.language = Locale("pt", "PT")
                ttsPronto = true
            }
        }
        return root
    }

    private fun anexarMensagemChat(autor: String, texto: String) {
        val atual = chatHistoryView?.text?.toString().orEmpty()
        val limpo = texto.replace(Regex("[*`]+"), "").trim()
        val bloco = if (atual.isEmpty()) "$autor: $limpo" else "$atual\n\n$autor: $limpo"
        chatHistoryView?.text = bloco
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

    override fun onShow(args: Bundle?, showFlags: Int) {
        super.onShow(args, showFlags)
        statusView?.text = "A acordar Kael..."
        Thread {
            if (!porta8000Ativa()) {
                dispararKaelShNoTermux("acordar")
                for (i in 1..25) { Thread.sleep(350); if (porta8000Ativa()) break }
            }
            val est = consultarEstadoMotor()
            mainHandler.post {
                motorBadgeView?.text = "API 8000: ONLINE | Motor 8080: $est"
                statusView?.text = "Pronto."
            }
        }.start()
    }

    private fun controlarSono(acao: String) {
        statusView?.text = if (acao == "dormir") "A colocar motor a dormir..." else "A acordar motor local..."
        Thread {
            if (!porta8000Ativa()) {
                dispararKaelShNoTermux("acordar")
                for (i in 1..20) { Thread.sleep(350); if (porta8000Ativa()) break }
            }
            val novoEstado = postarKaelSleep(acao)
            mainHandler.post {
                motorBadgeView?.text = "API 8000: ONLINE | Motor 8080: $novoEstado"
                val msgVoz = if (acao == "dormir") "Motor a dormir. RAM libertada." else "Motor acordado."
                statusView?.text = msgVoz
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
            connectTimeout = 2000; readTimeout = 35000; requestMethod = "POST"; doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        OutputStreamWriter(c.outputStream, "UTF-8").use { it.write(JSONObject().put("acao", acao).toString()); it.flush() }
        val raw = BufferedReader(InputStreamReader(c.inputStream, "UTF-8")).use { it.readText() }
        c.disconnect()
        JSONObject(raw).optString("estado", if (acao == "dormir") "DORMINDO" else "ACORDADO")
    } catch (_: Exception) { "ERRO" }

    private fun porta8000Ativa(): Boolean = try {
        val c = URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection
        c.connectTimeout = 800; c.readTimeout = 800; c.requestMethod = "GET"
        val ok = c.responseCode in 200..299; c.disconnect(); ok
    } catch (_: Exception) { false }

    private fun dispararKaelShNoTermux(modo: String = "acordar") = try {
        context.startService(Intent("com.termux.RUN_COMMAND").apply {
            setClassName("com.termux", "com.termux.app.RunCommandService")
            putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/home/.shortcuts/Kael.sh")
            putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arrayOf(modo))
            putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
        })
    } catch (_: Exception) {}

    private fun iniciarEscuta() {
        if (!SpeechRecognizer.isRecognitionAvailable(context)) { statusView?.text = "Voz indisponível. Escreve na caixa."; return }
        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(context).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(p: Bundle?) { statusView?.text = "A ouvir... fala agora" }
                override fun onBeginningOfSpeech() {} ; override fun onRmsChanged(v: Float) {} ; override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() { statusView?.text = "A processar..." }
                override fun onError(err: Int) { statusView?.text = "Não captei ($err). Toca em Falar." }
                override fun onResults(res: Bundle?) {
                    val txt = res?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim().orEmpty()
                    if (txt.isEmpty()) { statusView?.text = "Sem fala. Toca em Falar."; return }
                    despacharTextoOuComando(txt)
                }
                override fun onPartialResults(p: Bundle?) {} ; override fun onEvent(t: Int, p: Bundle?) {}
            })
        }
        startListeningIntent()
    }

    private fun startListeningIntent() {
        recognizer?.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-PT")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
        })
    }

    private fun enviarParaKael(msg: String) {
        statusView?.text = "A consultar Kael..."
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
                statusView?.text = "Kael respondeu."
                anexarMensagemChat("Kael", resp)
                if (ttsPronto) tts?.speak(resp.replace(Regex("[*#`]+"), "").take(500), TextToSpeech.QUEUE_FLUSH, null, "kael_reply")
            }
        }.start()
    }

    override fun onDestroy() { recognizer?.destroy(); tts?.shutdown(); super.onDestroy() }
}
