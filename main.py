import sys


def jogar_cli():
    import json

    from quiz.elo import actualizar
    from quiz.ronda import MODO_CONFIG, calcular_pontos, escolher_por_modo
    from quiz.agentes import Bot, Tutor

    with open("data/perguntas.json", encoding="utf-8") as ficheiro:
        perguntas = json.load(ficheiro)

    capacidade = 0.0
    pontos = 0
    sequencia = 0
    usadas = []

    modo = "duelo"
    for argumento in sys.argv:
        if argumento.startswith("--modo="):
            modo = argumento.split("=", 1)[1]
    if modo not in MODO_CONFIG:
        modo = "duelo"

    tutor = Tutor()
    bot_cli = Bot(nivel=capacidade)
    rondas = MODO_CONFIG[modo]["rondas"]
    print(f"QUIZ ARENA - {MODO_CONFIG[modo]['rotulos']} - MODO TERMINAL")

    for ronda in range(1, rondas + 1):
        pergunta = escolher_por_modo(
            perguntas, capacidade, modo, usadas=usadas,
            tutor=tutor, ronda=ronda)
        if pergunta is None:
            break

        usadas.append(pergunta["id"])
        print(f"\nRONDA {ronda}/{rondas} | PONTOS: {pontos} | COMBO: x{sequencia}")
        if modo == "duelo":
            bot_cli.nivel = capacidade
            decisao_bot = bot_cli.jogar_ronda(pergunta)
            print(f"Bot: força {decisao_bot['nivel_na_ronda']:+.2f} • responde em {decisao_bot['tempo']:.1f}s")
        print(pergunta["texto"])

        letras = "ABCD"
        for indice, opcao in enumerate(pergunta["opcoes"]):
            print(f"  {letras[indice]}. {opcao}")

        while True:
            resposta = input("Resposta (A-D, 0 para sair): ").strip().upper()
            if resposta == "0":
                print("Saíste da arena.")
                return
            if resposta in letras[:len(pergunta["opcoes"])]:
                indice = letras.index(resposta)
                break
            print("Resposta inválida.")

        acertou = indice == pergunta["correcta"]
        if acertou:
            sequencia += 1
            ganho = calcular_pontos(True, pergunta["dificuldade"], sequencia)
            pontos += ganho
            print(f"ACERTASTE! +{ganho} pontos")
        else:
            sequencia = 0
            print(f"ERRASTE! Resposta certa: {letras[pergunta['correcta']]}")

        capacidade, pergunta["dificuldade"] = actualizar(
            capacidade, pergunta["dificuldade"], acertou,
            k=MODO_CONFIG[modo]["k"])

        if modo in ("estudo", "revisao"):
            tutor.registar_resposta(pergunta, acertou)
            if not acertou:
                print("Tutor: " + tutor.explicacao(pergunta))
            else:
                acertos = tutor.acertos_seguidos.get(pergunta["topico"], 0)
                print(f"Tutor: domínio do tópico {acertos}/3")

    print(f"\nResultado: {pontos} pontos | capacidade {capacidade:+.2f}")


def iniciar_interface():
    from quiz.gui import QuizArena

    aplicacao = QuizArena()
    aplicacao.mainloop()


if __name__ == "__main__":
    if "--cli" in sys.argv:
        jogar_cli()
    else:
        iniciar_interface()
