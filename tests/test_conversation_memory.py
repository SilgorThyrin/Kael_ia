import unittest
from ai.conversation_memory import (
    eh_continuacao_natural,
    resolver_contexto_turno,
    registrar_turno_completo,
)
from core.memoria_longo_prazo import _sanitizar_query_fts


class ConversationMemoryTests(unittest.TestCase):
    def test_sanitizar_query_fts_remove_pontuacao_natural(self):
        q = _sanitizar_query_fts("Como funciona o teleporte no Ecos de Aethelgard?")
        self.assertIn('"teleporte"', q)
        self.assertIn('"aethelgard"', q)
        self.assertNotIn("?", q)

    def test_continuidade_natural_mantem_projeto_e_contexto(self):
        registrar_turno_completo(
            user_msg="Crie o sistema de teleporte do Ecos de Aethelgard",
            assistant_reply="```lua\nlocal MAX_DIST = 50\n```",
            projeto_efetivo="/tmp/Ecos_de_Aethelgard",
            eh_codigo=True,
            nivel="analitica",
        )
        self.assertTrue(eh_continuacao_natural("muda isso pra 5 segundos"))
        ctx = resolver_contexto_turno("muda isso pra 5 segundos", eh_codigo_atual=False)
        self.assertEqual(ctx["projeto_efetivo"], "/tmp/Ecos_de_Aethelgard")
        self.assertTrue(ctx["eh_codigo_efetivo"])
        self.assertEqual(ctx["nivel_herdado"], "analitica")
        self.assertIn("Última resposta do Kael", ctx["bloco_foco"])



    def test_sintese_automatica_fts5_ao_trocar_de_assunto(self):
        from ai.conversation_memory import registrar_turno_completo
        from core.memoria_longo_prazo import buscar_contexto_conversacional

        registrar_turno_completo(
            user_msg="Cria um sistema de montaria com stamina para Ecos de Aethelgard",
            assistant_reply="Criei o MountManager.server.lua com regeneração de stamina de 10 por segundo.",
            projeto_detectado="Ecos de Aethelgard",
            nivel="analitica",
        )
        # Troca completamente de assunto para disparar a síntese automática do tópico anterior
        registrar_turno_completo(
            user_msg="Agora vamos configurar o bot de grid trading USDC/USDT na MEXC",
            assistant_reply="Certo, vamos ajustar as ordens maker na MEXC.",
            projeto_detectado="Bot MEXC",
            nivel="analitica",
        )
        res = buscar_contexto_conversacional("MountManager stamina Ecos de Aethelgard", limite=3)
        self.assertTrue(any("MountManager" in str(r.get("conteudo", "")) or "stamina" in str(r.get("conteudo", "")) for r in res))


if __name__ == "__main__":
    unittest.main()
