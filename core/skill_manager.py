"""Gerenciador de Skills Dinâmicas do Kael."""
import json
from pathlib import Path
from typing import List, Dict

SKILLS_FILE = Path("data/skills.json")

class SkillManager:
    def __init__(self, skills_dir=None, state_path=None):
        # Compatibilidade com a chamada antiga do api_server.py
        self.file_path = Path(state_path) if state_path else SKILLS_FILE
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.skills = self._carregar()

    def _carregar(self) -> List[Dict]:
        if self.file_path.exists():
            try:
                return json.loads(self.file_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return []

    def _salvar(self):
        self.file_path.write_text(json.dumps(self.skills, indent=2, ensure_ascii=False), encoding="utf-8")

    def adicionar(self, nome: str, palavras_chave: str, instrucoes: str) -> dict:
        self.skills = [s for s in self.skills if s["nome"].lower() != nome.lower()]
        nova_skill = {
            "nome": nome.strip(),
            "palavras_chave": [kw.strip().lower() for kw in palavras_chave.split(",")],
            "instrucoes": instrucoes.strip(),
        }
        self.skills.append(nova_skill)
        self._salvar()
        return {"sucesso": True, "msg": f"Skill '{nome}' aprendida com sucesso!"}

    def remover(self, nome: str) -> dict:
        inicial = len(self.skills)
        self.skills = [s for s in self.skills if s["nome"].lower() != nome.lower()]
        if len(self.skills) < inicial:
            self._salvar()
            return {"sucesso": True, "msg": f"Skill '{nome}' removida."}
        return {"sucesso": False, "msg": f"Skill '{nome}' não encontrada."}

    def buscar_relevantes(self, query: str) -> List[Dict]:
        query_lower = query.lower()
        return [s for s in self.skills if any(kw in query_lower for kw in s["palavras_chave"])]

    def listar(self) -> List[Dict]:
        return [{"nome": s["nome"], "keywords": ", ".join(s["palavras_chave"])} for s in self.skills]

# Instância global para uso simplificado
_manager = None
def get_skill_manager() -> SkillManager:
    global _manager
    if _manager is None:
        _manager = SkillManager()
    return _manager
