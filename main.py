import sys


def jogar_cli():
    import json

    from quiz.elo import actualizar
    from quiz.ronda import calcular_pontos, escolher_pergunta

    with open("data/perguntas.json", encoding="utf-8") as ficheiro:
        perguntas = json.load(ficheiro)

    capacidade = 0.0
    pontos = 0
    sequencia = 0
    usadas = []

    print("QUIZ ARENA - MODO TERMINAL")

    for ronda in range(1, 11):
        pergunta = escolher_pergunta(perguntas, capacidade, usadas)
        if pergunta is None:
            break

        usadas.append(pergunta["id"])
        print(f"\nRONDA {ronda}/10 | PONTOS: {pontos} | COMBO: x{sequencia}")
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
            capacidade, pergunta["dificuldade"], acertou)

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
