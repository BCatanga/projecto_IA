from quiz.elo import actualizar
from quiz.ronda import calcular_pontos, escolher_pergunta


def test_acerto_sobe_capacidade():
    capacidade, dificuldade = actualizar(0, 0, True)
    assert capacidade > 0 and dificuldade < 0


def test_erro_desce_capacidade():
    capacidade, dificuldade = actualizar(0, 0, False)
    assert capacidade < 0 and dificuldade > 0


def test_escolhe_pergunta_sem_repetir():
    perguntas = [
        {"id": 1, "dificuldade": -1.0},
        {"id": 2, "dificuldade": 1.0},
    ]
    primeira = escolher_pergunta(perguntas, 0)
    segunda = escolher_pergunta(perguntas, 0, [primeira["id"]])
    assert segunda is not None
    assert segunda["id"] != primeira["id"]


def test_combo_aumenta_pontuacao():
    normal = calcular_pontos(True, 0, 1)
    combo = calcular_pontos(True, 0, 3)
    assert combo > normal