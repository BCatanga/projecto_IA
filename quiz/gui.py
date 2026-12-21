import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from quiz.elo import actualizar
from quiz.ronda import calcular_pontos, escolher_pergunta


class QuizArena(tk.Tk):
    CORES = {
        "fundo": "#090D1F",
        "painel": "#151A34",
        "painel_alto": "#1D2445",
        "destaque": "#7C4DFF",
        "destaque_claro": "#A98AFF",
        "texto": "#F7F8FF",
        "cinzento": "#A9AED0",
        "verde": "#43D9A3",
        "vermelho": "#FF647C",
        "ouro": "#FFC857",
    }

    def __init__(self):
        super().__init__()
        self.title("Quiz Arena")
        self.geometry("900x650")
        self.minsize(760, 580)
        self.configure(bg=self.CORES["fundo"])

        self.perguntas = self.carregar_perguntas()
        self.capacidade = 0.0
        self.pontos = 0
        self.sequencia = 0
        self.ronda = 0
        self.usadas = []
        self.pergunta = None
        self.botoes = []

        self.criar_estilo()
        self.criar_interface()
        self.mostrar_inicio()

    def criar_estilo(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("Arena.Horizontal.TProgressbar",
                         troughcolor=self.CORES["painel_alto"],
                         background=self.CORES["destaque_claro"],
                         thickness=10,
                         borderwidth=0)

    def criar_interface(self):
        topo = tk.Frame(self, bg=self.CORES["fundo"], height=74)
        topo.pack(fill="x", padx=34, pady=(20, 8))
        topo.pack_propagate(False)

        tk.Label(topo, text="QUIZ", bg=self.CORES["fundo"],
                 fg=self.CORES["texto"], font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(topo, text="ARENA", bg=self.CORES["fundo"],
                 fg=self.CORES["destaque_claro"], font=("Segoe UI", 22, "bold")).pack(side="left")

        self.progresso_texto = tk.Label(topo, text="RONDA 0/10", bg=self.CORES["fundo"],
                                        fg=self.CORES["cinzento"], font=("Segoe UI", 10, "bold"))
        self.progresso_texto.pack(side="right", pady=(8, 0))

        self.progresso = ttk.Progressbar(topo, style="Arena.Horizontal.TProgressbar",
                                         length=170, maximum=10, value=0)
        self.progresso.pack(side="right", padx=(0, 18), pady=(20, 0))

        linha = tk.Frame(topo, bg=self.CORES["destaque"], height=3)
        linha.pack(side="bottom", fill="x")

        painel = tk.Frame(self, bg=self.CORES["painel"])
        painel.pack(fill="both", expand=True, padx=34, pady=(12, 34))

        metricas = tk.Frame(painel, bg=self.CORES["painel"])
        metricas.pack(fill="x", padx=28, pady=(20, 10))

        self.pontos_label = self.criar_metrica(metricas, "PONTOS", "0", self.CORES["ouro"])
        self.combo_label = self.criar_metrica(metricas, "COMBO", "x0", self.CORES["destaque_claro"])
        self.nivel_label = self.criar_metrica(metricas, "NÍVEL", "0.00", self.CORES["verde"])

        self.categoria = tk.Label(painel, text="", bg=self.CORES["painel"],
                                  fg=self.CORES["destaque_claro"], font=("Segoe UI", 10, "bold"))
        self.categoria.pack(pady=(18, 8))

        self.pergunta_label = tk.Label(painel, text="", bg=self.CORES["painel"],
                                       fg=self.CORES["texto"], font=("Segoe UI", 20, "bold"),
                                       wraplength=760, justify="center", height=3)
        self.pergunta_label.pack(fill="x", padx=45, pady=(4, 18))

        self.opcoes_frame = tk.Frame(painel, bg=self.CORES["painel"])
        self.opcoes_frame.pack(fill="both", expand=True, padx=50, pady=(0, 14))

        self.feedback = tk.Label(painel, text="", bg=self.CORES["painel"],
                                 fg=self.CORES["cinzento"], font=("Segoe UI", 12, "bold"), height=2)
        self.feedback.pack(fill="x", pady=(0, 12))

    def criar_metrica(self, pai, titulo, valor, cor):
        caixa = tk.Frame(pai, bg=self.CORES["painel_alto"])
        caixa.pack(side="left", expand=True, fill="x", padx=8, ipady=8)
        tk.Label(caixa, text=titulo, bg=self.CORES["painel_alto"],
                 fg=self.CORES["cinzento"], font=("Segoe UI", 9, "bold")).pack()
        etiqueta = tk.Label(caixa, text=valor, bg=self.CORES["painel_alto"],
                            fg=cor, font=("Segoe UI", 17, "bold"))
        etiqueta.pack()
        return etiqueta

    def carregar_perguntas(self):
        raiz = Path(__file__).resolve().parent.parent
        caminho = raiz / "data" / "perguntas.json"
        with open(caminho, encoding="utf-8") as ficheiro:
            return json.load(ficheiro)

    def mostrar_inicio(self):
        self.ronda = 0
        self.progresso_texto.configure(text="RONDA 0/10")
        self.progresso.configure(value=0)
        self.categoria.configure(text="MODA: ARENA ADAPTATIVA")
        self.pergunta_label.configure(text="Pronto para entrar na arena?")
        self.feedback.configure(text="Responde a 10 perguntas. A dificuldade adapta-se ao teu desempenho.")

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()

        iniciar = tk.Button(self.opcoes_frame, text="COMEÇAR BATALHA",
                            command=self.reiniciar, bg=self.CORES["destaque"],
                            fg=self.CORES["texto"], activebackground=self.CORES["destaque_claro"],
                            activeforeground=self.CORES["texto"], bd=0, cursor="hand2",
                            font=("Segoe UI", 13, "bold"), height=2)
        iniciar.pack(fill="x", expand=True, padx=150, pady=35)

    def reiniciar(self):
        self.capacidade = 0.0
        self.pontos = 0
        self.sequencia = 0
        self.ronda = 0
        self.usadas = []
        self.atualizar_metricas()
        self.proxima_pergunta()

    def atualizar_metricas(self):
        self.pontos_label.configure(text=str(self.pontos))
        self.combo_label.configure(text=f"x{self.sequencia}")
        self.nivel_label.configure(text=f"{self.capacidade:+.2f}")

    def proxima_pergunta(self):
        self.ronda += 1
        if self.ronda > 10:
            self.mostrar_resultado()
            return

        self.pergunta = escolher_pergunta(self.perguntas, self.capacidade, self.usadas)
        if self.pergunta is None:
            self.mostrar_resultado()
            return

        self.usadas.append(self.pergunta["id"])
        self.progresso_texto.configure(text=f"RONDA {self.ronda}/10")
        self.progresso.configure(value=self.ronda - 1)
        self.categoria.configure(text=self.pergunta["topico"].upper())
        self.pergunta_label.configure(text=self.pergunta["texto"])
        self.feedback.configure(text="Escolhe uma opção", fg=self.CORES["cinzento"])

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()
        self.botoes = []

        for indice, opcao in enumerate(self.pergunta["opcoes"]):
            letra = chr(65 + indice)
            botao = tk.Button(
                self.opcoes_frame,
                text=f"{letra}   {opcao}",
                command=lambda i=indice: self.responder(i),
                bg=self.CORES["painel_alto"], fg=self.CORES["texto"],
                activebackground=self.CORES["destaque"], activeforeground=self.CORES["texto"],
                bd=0, cursor="hand2", anchor="w", padx=20,
                font=("Segoe UI", 12, "bold"), height=2,
            )
            botao.pack(fill="x", pady=6, ipady=4)
            self.botoes.append(botao)

    def responder(self, indice):
        for botao in self.botoes:
            botao.configure(state="disabled")

        acertou = indice == self.pergunta["correcta"]
        if acertou:
            self.sequencia += 1
            ganho = calcular_pontos(True, self.pergunta["dificuldade"], self.sequencia)
            self.pontos += ganho
            self.feedback.configure(text=f"ACERTASTE!  +{ganho} pontos", fg=self.CORES["verde"])
            self.botoes[indice].configure(bg=self.CORES["verde"])
        else:
            self.sequencia = 0
            correta = self.pergunta["correcta"]
            resposta_certa = chr(65 + correta)
            self.feedback.configure(text=f"ERRASTE!  Resposta certa: {resposta_certa}", fg=self.CORES["vermelho"])
            self.botoes[indice].configure(bg=self.CORES["vermelho"])
            self.botoes[correta].configure(bg=self.CORES["verde"])

        self.capacidade, self.pergunta["dificuldade"] = actualizar(
            self.capacidade, self.pergunta["dificuldade"], acertou)
        self.atualizar_metricas()
        self.progresso.configure(value=self.ronda)
        self.after(900, self.proxima_pergunta)

    def mostrar_resultado(self):
        self.progresso.configure(value=10)
        self.progresso_texto.configure(text="ARENA CONCLUÍDA")

        if self.pontos >= 1800:
            titulo = "MESTRE DA ARENA"
            cor = self.CORES["ouro"]
        elif self.pontos >= 1000:
            titulo = "DESAFIANTE"
            cor = self.CORES["destaque_claro"]
        else:
            titulo = "RECRUTA"
            cor = self.CORES["cinzento"]

        self.categoria.configure(text="RESULTADO FINAL")
        self.pergunta_label.configure(text=titulo)
        self.pergunta_label.configure(fg=cor)
        self.feedback.configure(
            text=f"{self.pontos} pontos  •  Capacidade final: {self.capacidade:+.2f}",
            fg=self.CORES["texto"])

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()

        jogar_novamente = tk.Button(self.opcoes_frame, text="JOGAR NOVAMENTE",
                                    command=self.reiniciar, bg=self.CORES["destaque"],
                                    fg=self.CORES["texto"], activebackground=self.CORES["destaque_claro"],
                                    activeforeground=self.CORES["texto"], bd=0, cursor="hand2",
                                    font=("Segoe UI", 13, "bold"), height=2)
        jogar_novamente.pack(fill="x", expand=True, padx=150, pady=35)
