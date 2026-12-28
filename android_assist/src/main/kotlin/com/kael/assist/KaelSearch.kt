package com.kael.assist

import android.content.Context
import org.json.JSONArray

class KaelSearch(private val context: Context) {
    private val db = KaelDatabase(context)
    
    fun buscarMensagens(query: String, conversaId: Long? = null): JSONArray {
        val resultados = JSONArray()
        val mensagens = if (conversaId != null) {
            db.carregarMensagens(conversaId)
        } else {
            // Busca em todas as conversas
            val conversas = db.listarConversas()
            val todas = JSONArray()
            for (i in 0 until conversas.length()) {
                val convId = conversas.getJSONObject(i).getLong("id")
                val msgs = db.carregarMensagens(convId)
                for (j in 0 until msgs.length()) {
                    todas.put(msgs.getJSONObject(j))
                }
            }
            todas
        }
        
        val queryLower = query.lowercase()
        for (i in 0 until mensagens.length()) {
            val msg = mensagens.getJSONObject(i)
            val texto = msg.optString("texto", "").lowercase()
            if (texto.contains(queryLower)) {
                resultados.put(msg)
            }
        }
        
        return resultados
    }
    
    fun estatisticasBusca(): Map<String, Int> {
        val conversas = db.listarConversas()
        var totalMensagens = 0
        for (i in 0 until conversas.length()) {
            val convId = conversas.getJSONObject(i).getLong("id")
            val msgs = db.carregarMensagens(convId)
            totalMensagens += msgs.length()
        }
        return mapOf(
            "conversas" to conversas.length(),
            "mensagens" to totalMensagens
        )
    }
}
