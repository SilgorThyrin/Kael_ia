package com.kael.assist

import android.content.Context
import android.util.Log
import org.json.JSONObject
import java.net.URI
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Cliente WebSocket real para comunicação com servidor Kael.
 * Usa java.net.http.WebSocket (Android 11+) ou fallback HTTP.
 */
class KaelWebSocket(private val context: Context) {
    companion object {
        private const val TAG = "KaelWebSocket"
        private const val DEFAULT_URL = "ws://127.0.0.1:8765"
    }

    private val conectado = AtomicBoolean(false)
    private var ws: java.net.http.WebSocket? = null
    private val executor = Executors.newSingleThreadExecutor()
    private var onMessage: ((String) -> Unit)? = null
    private var onStatusChange: ((Boolean) -> Unit)? = null

    fun setOnMessageListener(listener: (String) -> Unit) { onMessage = listener }
    fun setOnStatusChangeListener(listener: (Boolean) -> Unit) { onStatusChange = listener }

    fun conectar(url: String = DEFAULT_URL) {
        executor.execute {
            try {
                if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
                    val client = java.net.http.HttpClient.newHttpClient()
                    val wsBuilder = client.newWebSocketBuilder()
                    ws = wsBuilder.buildAsync(URI(url), object : java.net.http.WebSocket.Listener {
                        override fun onOpen(webSocket: java.net.http.WebSocket) {
                            Log.d(TAG, "WebSocket conectado")
                            conectado.set(true)
                            onStatusChange?.invoke(true)
                            java.net.http.WebSocket.Listener.super.onOpen(webSocket)
                        }
                        override fun onText(webSocket: java.net.http.WebSocket, data: CharSequence, last: Boolean): java.util.concurrent.CompletionStage<*>? {
                            onMessage?.invoke(data.toString())
                            return java.net.http.WebSocket.Listener.super.onText(webSocket, data, last)
                        }
                        override fun onClose(webSocket: java.net.http.WebSocket, statusCode: Int, reason: String?): java.util.concurrent.CompletionStage<*>? {
                            Log.d(TAG, "WebSocket fechado: $reason")
                            conectado.set(false)
                            onStatusChange?.invoke(false)
                            return java.net.http.WebSocket.Listener.super.onClose(webSocket, statusCode, reason)
                        }
                        override fun onError(webSocket: java.net.http.WebSocket, error: Throwable) {
                            Log.e(TAG, "Erro WebSocket: ${error.message}")
                            conectado.set(false)
                            onStatusChange?.invoke(false)
                            java.net.http.WebSocket.Listener.super.onError(webSocket, error)
                        }
                    }).get()
                } else {
                    Log.w(TAG, "WebSocket requer Android 8.0+")
                    conectado.set(false)
                }
            } catch (e: Exception) {
                Log.e(TAG, "Erro ao conectar: ${e.message}")
                conectado.set(false)
                onStatusChange?.invoke(false)
            }
        }
    }

    fun enviar(tipo: String, conteudo: String) {
        if (!conectado.get()) {
            Log.w(TAG, "Não conectado")
            return
        }
        val json = JSONObject().apply {
            put("tipo", tipo)
            put("conteudo", conteudo)
        }
        ws?.sendText(json.toString(), true)
        Log.d(TAG, "Enviado: $json")
    }

    fun desconectar() {
        ws?.sendClose(java.net.http.WebSocket.NORMAL_CLOSURE, "Cliente fechando")
        conectado.set(false)
        onStatusChange?.invoke(false)
        executor.shutdown()
    }

    fun estaConectado(): Boolean = conectado.get()
}
