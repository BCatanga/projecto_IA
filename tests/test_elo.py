from quiz.elo import actualizar

def test_acerto_sobe_capacidade():
    capacidade, dificuldade = actualizar(0, 0, True)
    assert capacidade > 0 and dificuldade < 0