import math


def prob_acerto(capacidade, dificuldade):
    valor = dificuldade - capacidade
    valor = max(-30, min(30, valor))
    return 1 / (1 + math.exp(valor))


def actualizar(capacidade, dificuldade, acertou, k=0.3):
    erro = int(acertou) - prob_acerto(capacidade, dificuldade)
    nova_capacidade = max(-3.0, min(3.0, capacidade + k * erro))
    nova_dificuldade = max(-3.0, min(3.0, dificuldade - k * erro))
    return nova_capacidade, nova_dificuldade