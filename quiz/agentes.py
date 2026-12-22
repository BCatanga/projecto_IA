import math
import random


def probabilidade_realista(capacidade, dificuldade):
    """Probabilidade inspirada no modelo 1PL/IRT."""
    x = max(-30, min(30, capacidade - dificuldade))
    return 1 / (1 + math.exp(-x))


class Bot:
    """Adversário que congela a sua força no início de cada ronda."""

    def __init__(self, nivel=0.0, tempo_base=7.0):
        self.nivel = nivel
        self.tempo_base = tempo_base

    def jogar_ronda(self, pergunta, pontos_bot=0):
        dificuldade = pergunta.get("dificuldade", 0.0)
        # Congela uma cópia da força: alterações posteriores não se acumulam na mesma ronda.
        nivel_na_ronda = float(self.nivel)
        probabilidade = probabilidade_realista(nivel_na_ronda, dificuldade)

        vantagem_pontuacao = max(-0.08, min(0.08, pontos_bot / 5000))
        probabilidade = max(0.05, min(0.95, probabilidade + vantagem_pontuacao))
        acertou = random.random() < probabilidade

        margem_tempo = max(-2.5, dificuldade - nivel_na_ronda)
        tempo = max(1.5, self.tempo_base + margem_tempo * 1.2)
        tempo += random.uniform(-1.0, 1.0)

        indice = pergunta["correcta"] if acertou else random.choice(
            [i for i in range(len(pergunta["opcoes"])) if i != pergunta["correcta"]]
        )
        return {"acertou": acertou, "indice": indice,
                "tempo": round(max(1.0, tempo), 2), "probabilidade": probabilidade,
                "nivel_na_ronda": nivel_na_ronda}


class Tutor:
    """Estado pedagógico do Tutor em estudo e revisão."""

    def __init__(self):
        self.acertos_seguidos = {}
        self.topicos_falhados = set()
        self.repeticoes_pendentes = []

    def registar_resposta(self, pergunta, acertou):
        topico = pergunta["topico"]
        if acertou:
            self.acertos_seguidos[topico] = self.acertos_seguidos.get(topico, 0) + 1
        else:
            self.acertos_seguidos[topico] = 0
            self.topicos_falhados.add(topico)
            self.repeticoes_pendentes.append(pergunta["id"])

    def dominado(self, topico):
        return self.acertos_seguidos.get(topico, 0) >= 3

    def explicacao(self, pergunta):
        explicacao = pergunta.get("explicacao")
        if explicacao:
            return explicacao
        correta = pergunta["correcta"]
        return f"A opção correta é «{pergunta['opcoes'][correta]}». Revê o conceito de {pergunta['topico']} e tenta relacioná-lo com o pré-requisito indicado."
