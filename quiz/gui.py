import json
import queue
import tkinter as tk
import time
from pathlib import Path
from threading import Thread
from tkinter import ttk

from quiz.elo import actualizar
from quiz.ronda import MODO_CONFIG, calcular_pontos, escolher_por_modo
from quiz.agentes import Bot, Tutor
from quiz.pesquisa import (
    ErroPesquisaPerguntas,
    buscar_perguntas,
    carregar_cache,
    guardar_cache,
)


class QuizArena(tk.Tk):
    CORES = {
        "fundo": "#0B1220",
        "painel": "#111C2E",
        "painel_alto": "#1D2D44",
        "destaque": "#17A99A",
        "destaque_claro": "#61E6D0",
        "texto": "#F3F7FA",
        "cinzento": "#A8B6C7",
        "verde": "#5BE0A2",
        "vermelho": "#FF6B7A",
        "ouro": "#FFC857",
    }

    def __init__(self):
        super().__init__()
        self.title("Quiz Arena")
        self.geometry("1040x760")
        self.minsize(720, 480)
        self.configure(bg=self.CORES["fundo"])

        self.perguntas = self.carregar_perguntas()
        self.raiz_projeto = Path(__file__).resolve().parent.parent
        self.cache_online = self.raiz_projeto / "data" / "perguntas_online.json"
        self.erro_cache = ""
        try:
            self.perguntas_online = carregar_cache(self.cache_online)
        except ErroPesquisaPerguntas as erro:
            self.perguntas_online = []
            self.erro_cache = str(erro)
        self.perguntas.extend(self.perguntas_online)
        self.fila_pesquisa = queue.Queue()
        self.pesquisa_em_curso = False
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
        self.timer_handle = None
        self.next_question_handle = None

        self.criar_estilo()
        self.criar_interface()
        self.bind("<Configure>", self.ajustar_layout)
        self.mostrar_inicio()
        if self.erro_cache:
            self.estado_online.configure(
                text=f"Cache inválido • perguntas locais disponíveis • {self.erro_cache}",
                fg=self.CORES["ouro"],
            )
        else:
            self.estado_online.configure(
                text=f"Local/cache • {len(self.perguntas)} perguntas disponíveis",
                fg=self.CORES["cinzento"],
            )
        self.after(350, self.iniciar_busca_online)
        self.after(100, self.verificar_resultados_pesquisa)

    def criar_estilo(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("Arena.Horizontal.TProgressbar",
                         troughcolor=self.CORES["painel_alto"],
                         background=self.CORES["destaque_claro"],
                         thickness=10,
                         borderwidth=0)
        estilo.configure("Arena.Timer.Horizontal.TProgressbar",
                         troughcolor=self.CORES["painel_alto"],
                         background=self.CORES["verde"],
                         thickness=8,
                         borderwidth=0)

    def criar_interface(self):
        area = tk.Frame(self, bg=self.CORES["fundo"])
        area.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            area, bg=self.CORES["fundo"], highlightthickness=0, borderwidth=0,
        )
        self.scroll_vertical = ttk.Scrollbar(
            area, orient="vertical", command=self.canvas.yview,
        )
        self.canvas.configure(yscrollcommand=self.scroll_vertical.set)
        self.scroll_vertical.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.conteudo = tk.Frame(self.canvas, bg=self.CORES["fundo"])
        self.item_conteudo = self.canvas.create_window(
            (0, 0), window=self.conteudo, anchor="nw",
        )
        self.conteudo.bind("<Configure>", self.atualizar_regiao_rolagem)
        self.canvas.bind("<Configure>", self.ajustar_largura_conteudo)
        self.canvas.bind("<Enter>", self.ativar_roda_rato)
        self.canvas.bind("<Leave>", self.desativar_roda_rato)

        topo = tk.Frame(self.conteudo, bg=self.CORES["fundo"], height=74)
        topo.pack(fill="x", padx=34, pady=(20, 8))
        topo.pack_propagate(False)

        tk.Label(topo, text="QUIZ", bg=self.CORES["fundo"],
                 fg=self.CORES["texto"], font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(topo, text="ARENA", bg=self.CORES["fundo"],
                 fg=self.CORES["destaque_claro"], font=("Segoe UI", 22, "bold")).pack(side="left")

        self.botao_menu = tk.Button(
            topo, text="←  MENU",
            command=self.voltar_menu,
            bg=self.CORES["painel_alto"], fg=self.CORES["texto"],
            activebackground=self.CORES["destaque"],
            activeforeground=self.CORES["texto"], bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"), padx=12, pady=6,
        )
        self.botao_menu.pack(side="left", padx=(22, 0), pady=(10, 0))

        self.progresso_texto = tk.Label(topo, text="RONDA 0/10", bg=self.CORES["fundo"],
                                        fg=self.CORES["cinzento"], font=("Segoe UI", 10, "bold"))
        self.progresso_texto.pack(side="right", pady=(8, 0))

        self.progresso = ttk.Progressbar(topo, style="Arena.Horizontal.TProgressbar",
                                         length=170, maximum=10, value=0)
        self.progresso.pack(side="right", padx=(0, 18), pady=(20, 0))

        linha = tk.Frame(topo, bg=self.CORES["destaque"], height=3)
        linha.pack(side="bottom", fill="x")

        barra_online = tk.Frame(self.conteudo, bg=self.CORES["painel_alto"], height=42)
        barra_online.pack(fill="x", padx=34, pady=(0, 10))
        barra_online.pack_propagate(False)
        self.estado_online = tk.Label(
            barra_online, text="", bg=self.CORES["painel_alto"],
            fg=self.CORES["cinzento"], font=("Segoe UI", 9, "bold"),
        )
        self.estado_online.pack(side="left", padx=14)
        self.botao_online = tk.Button(
            barra_online, text="＋  BUSCAR PERGUNTAS",
            command=self.iniciar_busca_online, bg=self.CORES["destaque"],
            fg=self.CORES["texto"], activebackground=self.CORES["destaque_claro"],
            activeforeground=self.CORES["texto"], bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"), padx=12,
        )
        self.botao_online.pack(side="right", padx=8, pady=5)

        painel = tk.Frame(self.conteudo, bg=self.CORES["painel"])
        painel.pack(fill="both", expand=True, padx=34, pady=(0, 24))

        hud_cabecalho = tk.Frame(painel, bg=self.CORES["painel"])
        hud_cabecalho.pack(fill="x", padx=28, pady=(14, 0))
        tk.Label(
            hud_cabecalho, text="ESTATÍSTICAS DA PARTIDA",
            bg=self.CORES["painel"], fg=self.CORES["cinzento"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        self.botao_hud = tk.Button(
            hud_cabecalho, text="− Recolher",
            command=self.alternar_hud, bg=self.CORES["painel"],
            fg=self.CORES["destaque_claro"], activebackground=self.CORES["painel"],
            activeforeground=self.CORES["texto"], bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )
        self.botao_hud.pack(side="right")

        self.metricas = tk.Frame(painel, bg=self.CORES["painel"])
        self.metricas.pack(fill="x", padx=28, pady=(10, 10))

        self.pontos_label = self.criar_metrica(self.metricas, "PONTOS", "0", self.CORES["ouro"])
        self.combo_label = self.criar_metrica(self.metricas, "COMBO", "x0", self.CORES["destaque_claro"])
        self.nivel_label = self.criar_metrica(self.metricas, "NÍVEL", "0.00", self.CORES["verde"])

        self.categoria = tk.Label(painel, text="", bg=self.CORES["painel"],
                                  fg=self.CORES["destaque_claro"], font=("Segoe UI", 10, "bold"))
        self.categoria.pack(pady=(18, 8))

        self.tempo_label = tk.Label(
            painel, text="", bg=self.CORES["painel"],
            fg=self.CORES["verde"], font=("Segoe UI", 10, "bold"),
        )
        self.tempo_label.pack()
        self.tempo_barra = ttk.Progressbar(
            painel, style="Arena.Timer.Horizontal.TProgressbar",
            length=320, maximum=20, value=20,
        )
        self.tempo_barra.pack(pady=(4, 8))

        self.pergunta_label = tk.Label(painel, text="", bg=self.CORES["painel"],
                                       fg=self.CORES["texto"], font=("Segoe UI", 20, "bold"),
                                       wraplength=850, justify="center", height=4)
        self.pergunta_label.pack(fill="x", padx=45, pady=(4, 18))

        self.opcoes_frame = tk.Frame(painel, bg=self.CORES["painel"])
        self.opcoes_frame.pack(fill="both", expand=True, padx=50, pady=(0, 14))

        self.feedback = tk.Label(painel, text="", bg=self.CORES["painel"],
                                 fg=self.CORES["cinzento"], font=("Segoe UI", 12, "bold"), height=2)
        self.feedback.pack(fill="x", pady=(0, 12))

    def atualizar_regiao_rolagem(self, _evento=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def ajustar_largura_conteudo(self, evento):
        self.canvas.itemconfigure(self.item_conteudo, width=evento.width)

    def ativar_roda_rato(self, _evento=None):
        self.bind_all("<MouseWheel>", self.rolar_roda_rato, add="+")
        self.bind_all("<Button-4>", self.rolar_roda_linux, add="+")
        self.bind_all("<Button-5>", self.rolar_roda_linux, add="+")

    def desativar_roda_rato(self, _evento=None):
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def rolar_roda_rato(self, evento):
        if evento.delta:
            unidades = -1 if evento.delta > 0 else 1
            self.canvas.yview_scroll(unidades, "units")

    def rolar_roda_linux(self, evento):
        self.canvas.yview_scroll(-1 if evento.num == 4 else 1, "units")

    def alternar_hud(self):
        if self.metricas.winfo_manager():
            self.metricas.pack_forget()
            self.botao_hud.configure(text="+ Expandir")
        else:
            self.metricas.pack(fill="x", padx=28, pady=(10, 10), before=self.categoria)
            self.botao_hud.configure(text="− Recolher")

    def ajustar_layout(self, evento):
        if evento.widget is self:
            self.pergunta_label.configure(
                wraplength=max(420, self.winfo_width() - 190))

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

    def iniciar_busca_online(self):
        if self.pesquisa_em_curso:
            return
        self.pesquisa_em_curso = True
        self.botao_online.configure(state="disabled", text="A BUSCAR...")
        self.estado_online.configure(text="A ligar à base de perguntas de informática...")

        def procurar():
            try:
                novas = buscar_perguntas(self.perguntas)
                cache_ids = {pergunta["id"] for pergunta in self.perguntas_online}
                cache_atualizado = self.perguntas_online + [
                    pergunta for pergunta in novas if pergunta["id"] not in cache_ids
                ]
                guardar_cache(self.cache_online, cache_atualizado)
                self.fila_pesquisa.put((novas, None))
            except ErroPesquisaPerguntas as erro:
                self.fila_pesquisa.put(([], str(erro)))

        Thread(target=procurar, name="quiz-question-fetch", daemon=True).start()

    def verificar_resultados_pesquisa(self):
        try:
            novas, erro = self.fila_pesquisa.get_nowait()
        except queue.Empty:
            self.after(150, self.verificar_resultados_pesquisa)
            return

        self.pesquisa_em_curso = False
        self.botao_online.configure(state="normal", text="＋  BUSCAR PERGUNTAS")
        if erro:
            self.estado_online.configure(
                text=f"Offline • a usar {len(self.perguntas)} perguntas locais/cache • {erro}",
                fg=self.CORES["ouro"],
            )
        else:
            self.perguntas.extend(novas)
            self.perguntas_online.extend(novas)
            self.estado_online.configure(
                text=f"Online • {len(self.perguntas)} perguntas disponíveis • "
                     f"{len(novas)} novas obtidas",
                fg=self.CORES["verde"],
            )
        self.after(150, self.verificar_resultados_pesquisa)

    def mostrar_inicio(self):
        self.cancelar_callbacks_partida()
        self.ronda = 0
        self.progresso_texto.configure(text="RONDA 0/10")
        self.progresso.configure(value=0)
        self.tempo_label.configure(text="")
        self.tempo_barra.configure(value=20)
        self.pergunta_label.configure(fg=self.CORES["texto"])
        self.atualizar_metricas()
        self.categoria.configure(text="ESCOLHE UM MODO")
        self.pergunta_label.configure(text="Como queres usar a Quiz Arena?")
        self.feedback.configure(text="Cada modo altera o Tutor, o Bot e a adaptação das perguntas.")
        self.canvas.yview_moveto(0)

        for widget in self.opcoes_frame.winfo_children():
            widget.destroy()

        modos = [
            ("diagnostico", "01  DIAGNÓSTICO", "Descobre o teu nível inicial com perguntas variadas."),
            ("duelo", "02  DUELO", "Enfrenta o Bot e acompanha pontos e combo."),
            ("estudo", "03  ESTUDO", "Aprende por pré-requisitos com explicações do Tutor."),
            ("revisao", "04  REVISÃO", "Volta aos teus erros e reforça tópicos relacionados."),
            ("teste", "05  TESTE", "Compara níveis reais e estimados numa simulação."),
        ]

        for indice, (chave, nome, descricao) in enumerate(modos):
            botao = tk.Button(
                self.opcoes_frame,
                text=f"{nome}\n{descricao}",
                command=lambda m=chave: self.escolher_modo(m),
                bg=self.CORES["painel_alto"], fg=self.CORES["texto"],
                activebackground=self.CORES["destaque"], activeforeground=self.CORES["texto"],
                bd=0, cursor="hand2", font=("Segoe UI", 11, "bold"),
                height=4, wraplength=380, justify="left", anchor="w", padx=18,
            )
            botao.grid(row=indice // 2, column=indice % 2, sticky="nsew",
                       padx=7, pady=7)
            botao.bind("<Enter>", lambda evento, widget=botao:
                       widget.configure(bg=self.CORES["destaque"]))
            botao.bind("<Leave>", lambda evento, widget=botao:
                       widget.configure(bg=self.CORES["painel_alto"]))
        self.opcoes_frame.grid_columnconfigure(0, weight=1)
        self.opcoes_frame.grid_columnconfigure(1, weight=1)

    def cancelar_callbacks_partida(self):
        for nome in ("timer_handle", "next_question_handle"):
            callback = getattr(self, nome)
            if callback is not None:
                try:
                    self.after_cancel(callback)
                except tk.TclError:
                    pass
                setattr(self, nome, None)

    def voltar_menu(self):
        self.resposta_submetida = True
        self.mostrar_inicio()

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
        self.next_question_handle = None
        self.ronda += 1
        total_rondas = MODO_CONFIG[self.modo]["rondas"]
        if self.ronda > total_rondas:
            self.mostrar_resultado()
            return

        self.pergunta = escolher_por_modo(
            self.perguntas, self.capacidade, self.modo,
            usadas=self.usadas, tutor=self.tutor, ronda=self.ronda)
        if self.pergunta is None:
            self.mostrar_resultado()
            return

        self.usadas.append(self.pergunta["id"])
        self.progresso_texto.configure(text=f"RONDA {self.ronda}/{total_rondas}")
        self.progresso.configure(maximum=total_rondas)
        self.progresso.configure(value=self.ronda - 1)
        fonte = " • ONLINE" if self.pergunta.get("fonte") else ""
        self.categoria.configure(text=f"{self.pergunta['topico'].upper()}{fonte}")
        self.pergunta_label.configure(text=self.pergunta["texto"])
        self.feedback.configure(text="Escolhe uma opção", fg=self.CORES["cinzento"])
        self.resposta_submetida = False
        self.inicio_resposta = time.monotonic()
        self.atualizar_temporizador()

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
            botao.bind("<Enter>", lambda evento, widget=botao:
                       widget.configure(bg=self.CORES["destaque"]))
            botao.bind("<Leave>", lambda evento, widget=botao:
                       widget.configure(bg=self.CORES["painel_alto"])
                       if str(widget["state"]) == "normal" else None)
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

    def atualizar_temporizador(self):
        self.timer_handle = None
        if self.resposta_submetida:
            return
        restante = max(0.0, 20.0 - (time.monotonic() - self.inicio_resposta))
        self.tempo_barra.configure(value=restante)
        self.tempo_label.configure(
            text=f"⏱  {restante:04.1f}s",
            fg=self.CORES["vermelho"] if restante <= 5 else self.CORES["verde"],
        )
        if restante <= 0:
            self.responder(None)
            return
        self.timer_handle = self.after(100, self.atualizar_temporizador)

    def responder(self, indice):
        if self.resposta_submetida:
            return
        self.resposta_submetida = True
        if self.timer_handle is not None:
            self.after_cancel(self.timer_handle)
            self.timer_handle = None
        segundos = time.monotonic() - self.inicio_resposta
        for botao in self.botoes:
            botao.configure(state="disabled")

        acertou = indice is not None and indice == self.pergunta["correcta"]
        if acertou:
            self.sequencia += 1
            ganho = calcular_pontos(
                True, self.pergunta["dificuldade"], self.sequencia, segundos)
            self.pontos += ganho
            self.feedback.configure(text=f"ACERTASTE!  +{ganho} pontos", fg=self.CORES["verde"])
            self.botoes[indice].configure(bg=self.CORES["verde"])
        else:
            self.sequencia = 0
            correta = self.pergunta["correcta"]
            resposta_certa = chr(65 + correta)
            prefixo = "TEMPO ESGOTADO!" if indice is None else "ERRASTE!"
            self.feedback.configure(
                text=f"{prefixo}  Resposta certa: {resposta_certa}",
                fg=self.CORES["vermelho"])
            if indice is not None:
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
        self.next_question_handle = self.after(900, self.proxima_pergunta)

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
        total_rondas = MODO_CONFIG[self.modo]["rondas"]
        self.progresso.configure(maximum=total_rondas, value=total_rondas)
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
