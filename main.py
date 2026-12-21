import json
import sys

from quiz.elo import actualizar

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from quiz.ronda import calcular_pontos, escolher_pergunta


def barra(nivel, largura=20):
    preenchido = round(max(0, min(1, (nivel + 3) / 6)) * largura)
    return "#" * preenchido + "-" * (largura - preenchido)


def pedir_resposta(total_opcoes):
    while True:
        resposta = input("\nEscolha 1-{} (0 para sair): ".format(total_opcoes)).strip()
        if resposta == "0":
            return None
        if resposta.isdigit() and 1 <= int(resposta) <= total_opcoes:
            return int(resposta) - 1
        print("Resposta inválida. Tenta novamente!")


def carregar_perguntas():
    with open("data/perguntas.json", encoding="utf-8") as ficheiro:
        return json.load(ficheiro)


def jogar():
    perguntas = carregar_perguntas()
    capacidade = 0.0
    pontos = 0
    sequencia = 0
    usadas = []

    print("=" * 44)
    print("          QUIZ ARENA  [1;33mBATALHA[0m")
    print("=" * 44)
    print("Demonstra conhecimento. A arena adapta-se a ti!")
    print("Tu contra o teu nível. São 10 rondas.")

    for ronda in range(1, 11):
        pergunta = escolher_pergunta(perguntas, capacidade, usadas)
        if pergunta is None:
            break

        usadas.append(pergunta["id"])
        print("\n" + "—" * 44)
        print("RONDA {}/10  |  PONTOS: {}  |  COMBO: x{}".format(ronda, pontos, sequencia))
        print("Nível: {}".format(barra(capacidade)))
        print("\n" + pergunta["texto"])

        letras = "ABCD"
        for indice, opcao in enumerate(pergunta["opcoes"]):
            print("  {}. {}".format(letras[indice], opcao))

        resposta = pedir_resposta(len(pergunta["opcoes"]))
        if resposta is None:
            print("\nSaíste da arena.")
            break

        acertou = resposta == pergunta["correcta"]
        if acertou:
            sequencia += 1
            ganho = calcular_pontos(True, pergunta["dificuldade"], sequencia)
            pontos += ganho
            print("\n[1;32m◆ ACERTASTE! +{} pontos[0m".format(ganho))
        else:
            sequencia = 0
            print("\n[1;31m◆ ERRASTE![0m A resposta certa era {}.".format(
                letras[pergunta["correcta"]]))

        capacidade, pergunta["dificuldade"] = actualizar(
            capacidade, pergunta["dificuldade"], acertou)

    print("\n" + "=" * 44)
    print("          RESULTADO DA ARENA")
    print("=" * 44)
    print("Pontos: {}".format(pontos))
    print("Capacidade final: {:.2f}".format(capacidade))

    if pontos >= 1800:
        titulo = "MESTRE DA ARENA"
    elif pontos >= 1000:
        titulo = "DESAFIANTE"
    else:
        titulo = "RECRUTA"
    print("Título: " + titulo)


if __name__ == "__main__":
    jogar()
