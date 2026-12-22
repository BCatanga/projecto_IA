import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from quiz.elo import actualizar
from quiz.ronda import MODO_CONFIG, calcular_pontos, escolher_por_modo
from quiz.agentes import Bot, Tutor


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
        self.modo = "duelo"
        self.tutor = Tutor()
        self.bot = Bot(nivel=0.2)
        self.pontos_bot = 0
        self.combate_fechado = False
        self.testes = []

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
        self.categoria.configure(text="ESCOLHE UM MODO")
        self.pergunta_label.configure(text="Como queres usar a Quiz Arena?")
        self.feedback.configure(text="Cada modo altera o Tutor, o Bot e a adaptação das perguntas.")

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()

        modos = [
            ("diagnostico", "DIAGNÓSTICO", "Jogador novo • θ = 0 • adaptação rápida"),
            ("duelo", "DUELO", "Jogador contra Bot • tempo e pontuação"),
            ("estudo", "ESTUDO", "Pré-requisitos • explicações • 3 acertos seguidos"),
            ("revisao", "REVISÃO", "Repetição de erros e tópicos relacionados"),
            ("teste", "TESTE", "Bot contra Bot em vários níveis simulados"),
        ]

        for chave, nome, descricao in modos:
            botao = tk.Button(
                self.opcoes_frame,
                text=f"{nome}\n{descricao}",
                command=lambda m=chave: self.escolher_modo(m),
                bg=self.CORES["painel_alto"], fg=self.CORES["texto"],
                activebackground=self.CORES["destaque"], activeforeground=self.CORES["texto"],
                bd=0, cursor="hand2", font=("Segoe UI", 11, "bold"), height=2,
            )
            botao.pack(fill="x", pady=4)

    def escolher_modo(self, modo):
        self.modo = modo
        self.reiniciar()

    def reiniciar(self):
        configuracao = MODO_CONFIG[self.modo]
        self.capacidade = 0.0
        self.pontos = 0
        self.sequencia = 0
        self.ronda = 0
        self.usadas = []
        self.pontos_bot = 0
        self.combate_fechado = False
        self.tutor = Tutor()
        self.bot = Bot(nivel=0.2)
        self.testes = []
        self.atualizar_metricas()

        if self.modo == "teste":
            self.executar_teste_bot_contra_bot()
        else:
            self.categoria.configure(text=configuracao["rotulos"])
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

        self.pergunta = escolher_por_modo(
            self.perguntas, self.capacidade, self.modo,
            usadas=self.usadas, tutor=self.tutor, ronda=self.ronda)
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

        if self.modo == "duelo":
            self.bot.nivel = max(-2.5, min(2.5, self.capacidade + 0.15))
            self.acao_bot = self.bot.jogar_ronda(self.pergunta, self.pontos_bot)
            self.pontos_bot += calcular_pontos(
                self.acao_bot["acertou"], self.pergunta["dificuldade"], 1,
                self.acao_bot["tempo"])
            self.feedback.configure(
                text=f"BOT: força fixa {self.acao_bot['nivel_na_ronda']:+.2f} • responde em {self.acao_bot['tempo']:.1f}s • {self.pontos_bot} pontos",
                fg=self.CORES["cinzento"])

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

        configuracao = MODO_CONFIG[self.modo]
        self.capacidade, self.pergunta["dificuldade"] = actualizar(
            self.capacidade, self.pergunta["dificuldade"], acertou,
            k=configuracao["k"])

        if self.modo in ("estudo", "revisao"):
            self.tutor.registar_resposta(self.pergunta, acertou)
            if acertou:
                acertos = self.tutor.acertos_seguidos.get(self.pergunta["topico"], 0)
                estado = f" • domínio: {acertos}/3"
                if self.tutor.dominado(self.pergunta["topico"]):
                    estado = " • tópico dominado!"
            else:
                estado = " • " + self.tutor.explicacao(self.pergunta)
            self.feedback.configure(text=self.feedback.cget("text") + estado)
        self.atualizar_metricas()
        self.progresso.configure(value=self.ronda)
        self.after(900, self.proxima_pergunta)

    def executar_teste_bot_contra_bot(self):
        niveis = [-1.5, -0.5, 0.0, 0.5, 1.2, 2.0]
        for numero, nivel in enumerate(niveis, 1):
            capacidade = nivel
            pontos = 0
            bot = Bot(nivel=nivel, tempo_base=7.0)
            for ronda in range(1, 11):
                pergunta = escolher_por_modo(
                    self.perguntas, capacidade, "teste", ronda=ronda,
                    usadas=[])
                resultado = bot.jogar_ronda(pergunta, pontos)
                if resultado["acertou"]:
                    pontos += calcular_pontos(True, pergunta["dificuldade"], 1,
                                               resultado["tempo"])
                capacidade, pergunta["dificuldade"] = actualizar(
                    capacidade, pergunta["dificuldade"], resultado["acertou"])
            erro = abs(capacidade - nivel)
            self.testes.append({"nivel": nivel, "estimado": capacidade,
                                "pontos": pontos, "erro": erro})

        linhas = "\n".join(
            f"θ real {item['nivel']:+.2f} → estimado {item['estimado']:+.2f} | erro {item['erro']:.2f}"
            for item in self.testes
        )
        self.categoria.configure(text="TESTE BOT CONTRA BOT")
        self.pergunta_label.configure(text="Simulação concluída", fg=self.CORES["ouro"])
        self.feedback.configure(text=linhas, fg=self.CORES["texto"])

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()

        repetir = tk.Button(self.opcoes_frame, text="EXECUTAR NOVAMENTE",
                            command=self.reiniciar, bg=self.CORES["destaque"],
                            fg=self.CORES["texto"], activebackground=self.CORES["destaque_claro"],
                            bd=0, cursor="hand2", font=("Segoe UI", 12, "bold"), height=2)
        repetir.pack(fill="x", expand=True, padx=150, pady=20)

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
