import math

def prob_acerto(capacidade, dificuldade):
    return 1 / (1 + math.exp(dificuldade - capacidade))

def actualizar(capacidade, dificuldade, acertou, k=0.3):
    erro = int(acertou) - prob_acerto(capacidade, dificuldade)
    return capacidade + k * erro, dificuldade - k * erro