"""Dashboard Desktop do Kael - CustomTkinter + Métricas em tempo real."""
import customtkinter as ctk
import requests
import json
import threading
import time

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class KaelDashboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Kael Dashboard - Métricas")
        self.geometry("800x600")
        self.api_url = "http://127.0.0.1:8000"
        self.running = True
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self._criar_widgets()
        self._atualizar_loop()

    def _criar_widgets(self):
        # Frame principal
        self.frame = ctk.CTkFrame(self)
        self.frame.grid(row=0, column=0, columnspan=2, padx=20, pady=20, sticky="nsew")
        
        # Título
        self.lbl_titulo = ctk.CTkLabel(self.frame, text="📊 Kael Dashboard", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_titulo.grid(row=0, column=0, columnspan=2, pady=(10, 20))
        
        # Métricas de Sistema
        self.lbl_sistema = ctk.CTkLabel(self.frame, text="Sistema: Carregando...", font=ctk.CTkFont(size=16))
        self.lbl_sistema.grid(row=1, column=0, columnspan=2, pady=10)
        
        # Métricas de API
        self.lbl_api = ctk.CTkLabel(self.frame, text="API: Carregando...", font=ctk.CTkFont(size=16))
        self.lbl_api.grid(row=2, column=0, columnspan=2, pady=10)
        
        # Histórico recente
        self.txt_historico = ctk.CTkTextbox(self.frame, height=200, font=ctk.CTkFont(size=12))
        self.txt_historico.grid(row=3, column=0, columnspan=2, pady=20, padx=20, sticky="nsew")
        
        # Botão limpar
        self.btn_limpar = ctk.CTkButton(self.frame, text="Limpar Métricas", command=self._limpar_metricas, fg_color="red")
        self.btn_limpar.grid(row=4, column=0, columnspan=2, pady=10)

    def _buscar_dados(self):
        try:
            r = requests.get(f"{self.api_url}/api/dashboard/data", timeout=3)
            if r.status_code == 200:
                return r.json().get("dados", {})
        except Exception:
            return None
        return None

    def _atualizar_ui(self, dados):
        if not dados:
            self.lbl_sistema.configure(text="⚠️ API Offline ou Erro")
            return
            
        sis = dados.get("sistema", {})
        cpu = sis.get("cpu", 0)
        ram = sis.get("ram_percent", 0)
        ram_free = sis.get("ram_free_mb", 0)
        motor = "🟢 ONLINE" if sis.get("motor_8080") else "🔴 OFFLINE"
        
        self.lbl_sistema.configure(text=f"💻 CPU: {cpu}% | RAM: {ram}% (Livre: {ram_free}MB) | Motor 8080: {motor}")
        
        total = dados.get("total_requisicoes", 0)
        erros = dados.get("total_erros", 0)
        sucesso = dados.get("taxa_sucesso_geral", 0)
        self.lbl_api.configure(text=f"☁️ Total: {total} req | Erros: {erros} | Sucesso: {sucesso}%")
        
        # Atualizar histórico
        hist = dados.get("historico_recente", [])
        linhas = [f"[{h['timestamp']}] {h['provedor']}: {'✅' if h['sucesso'] else '❌'} ({h['latencia']}s)" for h in hist[-10:]]
        self.txt_historico.delete("1.0", "end")
        self.txt_historico.insert("end", "\n".join(linhas))

    def _atualizar_loop(self):
        if not self.running:
            return
        dados = self._buscar_dados()
        self._atualizar_ui(dados)
        self.after(2000, self._atualizar_loop)

    def _limpar_metricas(self):
        try:
            requests.post(f"{self.api_url}/api/dashboard/limpar", timeout=3)
            self.txt_historico.delete("1.0", "end")
            self.txt_historico.insert("end", "Métricas limpas!")
        except Exception:
            pass

    def on_closing(self):
        self.running = False
        self.destroy()

if __name__ == "__main__":
    app = KaelDashboard()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
