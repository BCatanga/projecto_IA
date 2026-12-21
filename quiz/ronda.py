import random


def escolher_pergunta(perguntas, capacidade, usadas=None):
    """Escolhe uma pergunta próxima do nível do jogador, sem repetir."""
    usadas = set(usadas or [])
    disponiveis = [p for p in perguntas if p["id"] not in usadas]
    if not disponiveis:
        return None

    return min(disponiveis, key=lambda p: abs(p["dificuldade"] - capacidade))


def calcular_pontos(acertou, dificuldade, sequencia, segundos=None):
    if not acertou:
        return 0

    bonus_nivel = max(0, int((dificuldade + 3) * 25))
    bonus_sequencia = sequencia * 20
    bonus_tempo = max(0, int((15 - (segundos or 15)) * 5))
    return 100 + bonus_nivel + bonus_sequencia + bonus_tempo
