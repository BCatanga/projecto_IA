import random


MODO_CONFIG = {
    "diagnostico": {"rotulos": "DIAGNÓSTICO", "k": 0.6, "bot": False, "rondas": 10},
    "duelo": {"rotulos": "DUELO", "k": 0.3, "bot": True, "rondas": 10},
    "estudo": {"rotulos": "ESTUDO", "k": 0.3, "bot": False, "rondas": 12},
    "revisao": {"rotulos": "REVISÃO", "k": 0.25, "bot": False, "rondas": 10},
    "teste": {"rotulos": "TESTE - BOT CONTRA BOT", "k": 0.3, "bot": True, "rondas": 10},
}


def escolher_pergunta(perguntas, capacidade, usadas=None):
    """Escolhe uma pergunta próxima do nível do jogador, sem repetir."""
    usadas = set(usadas or [])
    disponiveis = [p for p in perguntas if p["id"] not in usadas]
    if not disponiveis:
        return None

    return min(disponiveis, key=lambda p: abs(p["dificuldade"] - capacidade))


def escolher_por_modo(perguntas, capacidade, modo, usadas=None, tutor=None, ronda=1):
    usadas = set(usadas or [])
    disponiveis = [p for p in perguntas if p["id"] not in usadas]
    if not disponiveis:
        return None

    if modo == "diagnostico":
        # Percorre vários tópicos e níveis iniciais variados.
        grupos = {}
        for pergunta in disponiveis:
            grupos.setdefault(pergunta["topico"], []).append(pergunta)
        topo = sorted(grupos, key=lambda t: abs(grupos[t][0]["dificuldade"] - capacidade))
        topico = topo[(ronda - 1) % len(topo)]
        candidatos = grupos[topico]
        return min(candidatos, key=lambda p: abs(p["dificuldade"] - capacidade))

    if modo == "revisao" and tutor is not None:
        pendentes = [p for p in disponiveis
                     if p["id"] in set(tutor.repeticoes_pendentes)
                     and ronda >= 3]
        if pendentes:
            return min(pendentes, key=lambda p: abs(p["dificuldade"] - capacidade))

        relacionados = set()
        for topico in tutor.topicos_falhados:
            relacionados.add(topico)
            for pergunta in perguntas:
                relacionados.update(pergunta.get("relacionados", []) if pergunta["topico"] == topico else [])
        candidatos = [p for p in disponiveis if p["topico"] in relacionados]
        if candidatos:
            return min(candidatos, key=lambda p: abs(p["dificuldade"] - capacidade))

    if modo == "estudo" and tutor is not None:
        nao_dominados = [p for p in disponiveis
                         if not tutor.dominado(p["topico"])]
        candidatos = nao_dominados or disponiveis
        def prioridade_estudo(pergunta):
            prerequisitos = pergunta.get("prerequisitos", [])
            if isinstance(prerequisitos, list):
                quantidade = len(prerequisitos)
            else:
                quantidade = int(prerequisitos)
            return quantidade, abs(pergunta["dificuldade"] - capacidade)

        return min(candidatos, key=prioridade_estudo)

    if modo == "teste":
        # O teste usa perguntas representativas dos vários níveis.
        faixa = (-1.5, -0.5, 0.0, 0.7, 1.5, 2.3)
        alvo = faixa[(ronda - 1) % len(faixa)]
        return min(disponiveis, key=lambda p: abs(p["dificuldade"] - alvo))

    return escolher_pergunta(disponiveis, capacidade)


def calcular_pontos(acertou, dificuldade, sequencia, segundos=None):
    if not acertou:
        return 0

    bonus_nivel = max(0, int((dificuldade + 3) * 25))
    bonus_sequencia = sequencia * 20
    bonus_tempo = max(0, int((15 - (segundos or 15)) * 5))
    return 100 + bonus_nivel + bonus_sequencia + bonus_tempo
