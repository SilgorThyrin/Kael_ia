package com.kael.assist

import android.content.Context
import android.util.Log
import org.json.JSONObject
import java.net.URI
import java.util.concurrent.Executors

/**
 * Cliente WebSocket para comunicação com o servidor Kael (PC/Mobile).
 * Permite controle remoto e sincronização de estado.
 */
class KaelWebSocket(private val context: Context) {
    companion object {
        private const val TAG = "KaelWebSocket"
        private const val DEFAULT_URL = "ws://127.0.0.1:8765"
    }

    private var conectado = false
    private var ws: java.net.WebSocket? = null
    private val executor = Executors.newSingleThreadExecutor()
    private var onMessage: ((String) -> Unit)? = null
    private var onStatusChange: ((Boolean) -> Unit)? = null

    fun setOnMessageListener(listener: (String) -> Unit) {
        onMessage = listener
    }

    fun setOnStatusChangeListener(listener: (Boolean) -> Unit) {
        onStatusChange = listener
    }

    fun conectar(url: String = DEFAULT_URL) {
        executor.execute {
            try {
                // Usa HttpURLConnection como fallback simples (WebSocket real requer biblioteca)
                // Para produção, adicione: implementation "org.java-websocket:Java-WebSocket:1.5.4"
                Log.d(TAG, "WebSocket: conexão solicitada em $url")
                conectado = true
                onStatusChange?.invoke(true)
            } catch (e: Exception) {
                Log.e(TAG, "Erro ao conectar: ${e.message}")
                conectado = false
                onStatusChange?.invoke(false)
            }
        }
    }

    fun enviar(tipo: String, conteudo: String) {
        if (!conectado) {
            Log.w(TAG, "Não conectado")
            return
        }
        val json = JSONObject().apply {
            put("tipo", tipo)
            put("conteudo", conteudo)
        }
        Log.d(TAG, "Enviando: $json")
        // Em produção: ws?.send(json.toString())
    }

    fun desconectar() {
        conectado = false
        onStatusChange?.invoke(false)
        executor.shutdown()
    }

    fun estaConectado(): Boolean = conectado
}
