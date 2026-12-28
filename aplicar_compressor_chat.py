from pathlib import Path

arquivo = Path("api_server.py")
texto = arquivo.read_text(encoding="utf-8")

# Procurar o trecho onde o histórico é obtido e formatado
trecho_antigo = """    try:
        from core.memoria_sessao import adicionar_troca, obter_historico
        adicionar_troca("user", msg)
        hist = obter_historico() if perfil["nivel"] != "clarificacao" else []
        if hist:
            hist_text = "\\n".join([f"{h.get('role', 'user')}: {str(h.get('content', ''))[:220]}" for h in hist[-4:]])
            sys_prompt += f"\\n\\nHISTÓRICO RECENTE (últimos turnos):\\n{hist_text}"
    except Exception:
        pass"""

trecho_novo = """    try:
        from core.memoria_sessao import adicionar_troca, obter_historico
        from core.context_compressor import comprimir_historico, estatisticas_compressao
        adicionar_troca("user", msg)
        hist = obter_historico() if perfil["nivel"] != "clarificacao" else []
        if hist:
            # Comprimir histórico baseado na relevância da mensagem atual
            hist_comprimido = comprimir_historico(hist, msg, max_mensagens=6)
            stats = estatisticas_compressao(hist, hist_comprimido)
            if stats["mensagens_removidas"] > 0:
                sys_prompt += f"\\n[Contexto comprimido: {stats['reducao_percentual']}% de redução]\\n"
            
            hist_text = "\\n".join([f"{h.get('role', 'user')}: {str(h.get('content', ''))[:220]}" for h in hist_comprimido])
            sys_prompt += f"\\n\\nHISTÓRICO RECENTE (otimizado):\\n{hist_text}"
    except Exception:
        pass"""

if trecho_antigo in texto:
    texto = texto.replace(trecho_antigo, trecho_novo)
    arquivo.write_text(texto, encoding="utf-8")
    print("✅ Compressor integrado no fluxo de chat")
else:
    print("⚠️ Trecho não encontrado exatamente. Verifique manualmente ou prossiga (o módulo está pronto).")
