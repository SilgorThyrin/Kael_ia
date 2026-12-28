package com.kael.assist

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import org.json.JSONArray
import org.json.JSONObject

class KaelDatabase(context: Context) : SQLiteOpenHelper(context, DATABASE_NAME, null, DATABASE_VERSION) {

    companion object {
        private const val DATABASE_NAME = "kael_assist.db"
        private const val DATABASE_VERSION = 1
        
        // Tabela de conversas
        private const val TABLE_CONVERSAS = "conversas"
        private const val COL_ID = "id"
        private const val COL_TITULO = "titulo"
        private const val COL_CRIADA_EM = "criada_em"
        private const val COL_ATUALIZADA_EM = "atualizada_em"
        
        // Tabela de mensagens
        private const val TABLE_MENSAGENS = "mensagens"
        private const val COL_MSG_ID = "id"
        private const val COL_CONVERSA_ID = "conversa_id"
        private const val COL_AUTOR = "autor"
        private const val COL_TEXTO = "texto"
        private const val COL_TIMESTAMP = "timestamp"
    }

    override fun onCreate(db: SQLiteDatabase) {
        val criarConversas = """
            CREATE TABLE $TABLE_CONVERSAS (
                $COL_ID INTEGER PRIMARY KEY AUTOINCREMENT,
                $COL_TITULO TEXT NOT NULL,
                $COL_CRIADA_EM TEXT NOT NULL,
                $COL_ATUALIZADA_EM TEXT NOT NULL
            )
        """
        
        val criarMensagens = """
            CREATE TABLE $TABLE_MENSAGENS (
                $COL_MSG_ID INTEGER PRIMARY KEY AUTOINCREMENT,
                $COL_CONVERSA_ID INTEGER NOT NULL,
                $COL_AUTOR TEXT NOT NULL,
                $COL_TEXTO TEXT NOT NULL,
                $COL_TIMESTAMP TEXT NOT NULL,
                FOREIGN KEY ($COL_CONVERSA_ID) REFERENCES $TABLE_CONVERSAS($COL_ID) ON DELETE CASCADE
            )
        """
        
        db.execSQL(criarConversas)
        db.execSQL(criarMensagens)
        
        // Criar conversa padrão
        val valores = ContentValues().apply {
            put(COL_TITULO, "Conversa Principal")
            put(COL_CRIADA_EM, System.currentTimeMillis().toString())
            put(COL_ATUALIZADA_EM, System.currentTimeMillis().toString())
        }
        db.insert(TABLE_CONVERSAS, null, valores)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        db.execSQL("DROP TABLE IF EXISTS $TABLE_MENSAGENS")
        db.execSQL("DROP TABLE IF EXISTS $TABLE_CONVERSAS")
        onCreate(db)
    }

    // ============ CONVERSAS ============
    
    fun criarConversa(titulo: String): Long {
        val db = writableDatabase
        val valores = ContentValues().apply {
            put(COL_TITULO, titulo)
            put(COL_CRIADA_EM, System.currentTimeMillis().toString())
            put(COL_ATUALIZADA_EM, System.currentTimeMillis().toString())
        }
        return db.insert(TABLE_CONVERSAS, null, valores)
    }

    fun listarConversas(): JSONArray {
        val db = readableDatabase
        val array = JSONArray()
        val cursor = db.query(
            TABLE_CONVERSAS, null, null, null, null, null,
            "$COL_ATUALIZADA_EM DESC"
        )
        while (cursor.moveToNext()) {
            val obj = JSONObject().apply {
                put("id", cursor.getLong(cursor.getColumnIndexOrThrow(COL_ID)))
                put("titulo", cursor.getString(cursor.getColumnIndexOrThrow(COL_TITULO)))
                put("criada_em", cursor.getString(cursor.getColumnIndexOrThrow(COL_CRIADA_EM)))
                put("atualizada_em", cursor.getString(cursor.getColumnIndexOrThrow(COL_ATUALIZADA_EM)))
            }
            array.put(obj)
        }
        cursor.close()
        return array
    }

    fun deletarConversa(id: Long) {
        val db = writableDatabase
        db.delete(TABLE_MENSAGENS, "$COL_CONVERSA_ID = ?", arrayOf(id.toString()))
        db.delete(TABLE_CONVERSAS, "$COL_ID = ?", arrayOf(id.toString()))
    }

    // ============ MENSAGENS ============
    
    fun salvarMensagem(conversaId: Long, autor: String, texto: String) {
        val db = writableDatabase
        val valores = ContentValues().apply {
            put(COL_CONVERSA_ID, conversaId)
            put(COL_AUTOR, autor)
            put(COL_TEXTO, texto)
            put(COL_TIMESTAMP, System.currentTimeMillis().toString())
        }
        db.insert(TABLE_MENSAGENS, null, valores)
        
        // Atualizar timestamp da conversa
        val update = ContentValues().apply {
            put(COL_ATUALIZADA_EM, System.currentTimeMillis().toString())
        }
        db.update(TABLE_CONVERSAS, update, "$COL_ID = ?", arrayOf(conversaId.toString()))
    }

    fun carregarMensagens(conversaId: Long): JSONArray {
        val db = readableDatabase
        val array = JSONArray()
        val cursor = db.query(
            TABLE_MENSAGENS, null,
            "$COL_CONVERSA_ID = ?", arrayOf(conversaId.toString()),
            null, null, "$COL_TIMESTAMP ASC"
        )
        while (cursor.moveToNext()) {
            val obj = JSONObject().apply {
                put("autor", cursor.getString(cursor.getColumnIndexOrThrow(COL_AUTOR)))
                put("texto", cursor.getString(cursor.getColumnIndexOrThrow(COL_TEXTO)))
                put("timestamp", cursor.getString(cursor.getColumnIndexOrThrow(COL_TIMESTAMP)))
            }
            array.put(obj)
        }
        cursor.close()
        return array
    }

    fun exportarConversa(conversaId: Long): String {
        val conversas = listarConversas()
        var titulo = "Conversa"
        for (i in 0 until conversas.length()) {
            val c = conversas.getJSONObject(i)
            if (c.getLong("id") == conversaId) {
                titulo = c.getString("titulo")
                break
            }
        }
        
        val mensagens = carregarMensagens(conversaId)
        val export = JSONObject().apply {
            put("titulo", titulo)
            put("exportado_em", System.currentTimeMillis().toString())
            put("mensagens", mensagens)
        }
        return export.toString(2)
    }

    fun importarConversa(jsonStr: String): Long {
        val json = JSONObject(jsonStr)
        val titulo = json.optString("titulo", "Conversa Importada")
        val conversaId = criarConversa(titulo)
        
        val mensagens = json.getJSONArray("mensagens")
        for (i in 0 until mensagens.length()) {
            val msg = mensagens.getJSONObject(i)
            salvarMensagem(
                conversaId,
                msg.getString("autor"),
                msg.getString("texto")
            )
        }
        return conversaId
    }
}
