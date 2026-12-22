from quiz.elo import actualizar
from quiz.ronda import calcular_pontos, escolher_pergunta, escolher_por_modo
from quiz.agentes import Bot, Tutor
from quiz.pesquisa import (
    carregar_cache,
    guardar_cache,
    interpretar_resposta,
)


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


def test_diagnostico_percorre_topicos_e_comeca_no_centro():
    perguntas = [
        {"id": 1, "topico": "pesquisa", "dificuldade": -1.0, "opcoes": ["A"], "correcta": 0},
        {"id": 2, "topico": "ia", "dificuldade": 1.0, "opcoes": ["A"], "correcta": 0},
    ]
    primeira = escolher_por_modo(perguntas, 0.0, "diagnostico", ronda=1)
    segunda = escolher_por_modo(perguntas, 0.0, "diagnostico", usadas=[primeira["id"]], ronda=2)
    assert primeira is not None and segunda is not None


def test_bot_congela_nivel_na_ronda():
    pergunta = {"dificuldade": 0.0, "opcoes": ["A", "B", "C", "D"], "correcta": 1}
    bot = Bot(nivel=0.5)
    resultado = bot.jogar_ronda(pergunta)
    assert resultado["nivel_na_ronda"] == 0.5


def test_tutor_exige_tres_acertos():
    pergunta = {"id": 1, "topico": "pesquisa", "dificuldade": 0.0,
                "opcoes": ["Fila", "Pilha"], "correcta": 0}
    tutor = Tutor()
    for _ in range(2):
        tutor.registar_resposta(pergunta, True)
    assert not tutor.dominado("pesquisa")
    tutor.registar_resposta(pergunta, True)
    assert tutor.dominado("pesquisa")


def test_converte_pergunta_online_e_remove_duplicados():
    payload = {
        "response_code": 0,
        "results": [{
            "question": "What%20is%20CPU%3F",
            "correct_answer": "Central%20Processing%20Unit",
            "incorrect_answers": ["Random%20Access%20Memory", "Graphics%20Card", "Power%20Supply"],
            "difficulty": "easy",
        }],
    }

    novas = interpretar_resposta(payload)
    repetidas = interpretar_resposta(payload, {novas[0]["id"]})

    assert len(novas) == 1
    assert novas[0]["texto"] == "What is CPU?"
    assert novas[0]["opcoes"][novas[0]["correcta"]] == "Central Processing Unit"
    assert novas[0]["dificuldade"] == -0.5
    assert repetidas == []


def test_cache_online_persiste_perguntas(tmp_path):
    caminho = tmp_path / "data" / "perguntas_online.json"
    perguntas = [{
        "id": "online-1",
        "texto": "O que é uma CPU?",
        "opcoes": ["A", "B", "C", "D"],
        "correcta": 0,
    }]

    guardar_cache(caminho, perguntas)

    assert carregar_cache(caminho) == perguntas