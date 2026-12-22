import hashlib
import html
import json
import random
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path


URL_PERGUNTAS = (
    "https://opentdb.com/api.php?amount=20&category=18&type=multiple&encode=url3986"
)


class ErroPesquisaPerguntas(Exception):
    """Falha ao obter ou interpretar perguntas online."""


def converter_resposta(pergunta):
    texto = html.unescape(urllib.parse.unquote(pergunta["question"])).strip()
    correta = html.unescape(urllib.parse.unquote(pergunta["correct_answer"])).strip()
    incorretas = [
        html.unescape(urllib.parse.unquote(opcao)).strip()
        for opcao in pergunta["incorrect_answers"]
    ]
    opcoes = incorretas + [correta]
    if not texto or len(opcoes) != 4 or any(not opcao for opcao in opcoes):
        raise ValueError("Pergunta incompleta.")
    random.SystemRandom().shuffle(opcoes)

    nivel = {"easy": -0.5, "medium": 0.5, "hard": 1.5}.get(
        pergunta.get("difficulty"), 0.0
    )
    identificador = hashlib.sha256(texto.casefold().encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"online-{identificador}",
        "topico": "computacao",
        "dificuldade": nivel,
        "texto": texto,
        "opcoes": opcoes,
        "correcta": opcoes.index(correta),
        "prerequisitos": [],
        "relacionados": ["programacao", "algoritmos"],
        "explicacao": f"A resposta correta é «{correta}».",
        "fonte": "Open Trivia Database — categoria Science: Computers",
    }


def interpretar_resposta(payload, ids_existentes=()):
    if not isinstance(payload, dict):
        raise ErroPesquisaPerguntas("A fonte devolveu uma resposta num formato inválido.")
    if payload.get("response_code") != 0:
        raise ErroPesquisaPerguntas(
            f"A fonte de perguntas respondeu com código {payload.get('response_code')}."
        )
    resultados = payload.get("results")
    if not isinstance(resultados, list):
        raise ErroPesquisaPerguntas("A fonte não devolveu uma lista de perguntas.")

    perguntas = []
    ids = set(ids_existentes)
    for entrada in resultados:
        try:
            pergunta = converter_resposta(entrada)
        except (KeyError, TypeError, ValueError) as erro:
            raise ErroPesquisaPerguntas(
                "A fonte devolveu uma pergunta num formato inválido."
            ) from erro
        if pergunta["id"] not in ids:
            ids.add(pergunta["id"])
            perguntas.append(pergunta)
    return perguntas


def buscar_perguntas(perguntas_existentes=(), timeout=12):
    ids_existentes = {p["id"] for p in perguntas_existentes}
    pedido = urllib.request.Request(
        URL_PERGUNTAS,
        headers={"User-Agent": "QuizArena/1.0 (educational quiz app)"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            payload = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.URLError as erro:
        raise ErroPesquisaPerguntas(
            "Não foi possível contactar a fonte online. As perguntas locais continuam disponíveis."
        ) from erro
    except (UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise ErroPesquisaPerguntas(
            "A fonte online devolveu dados que não puderam ser lidos."
        ) from erro

    return interpretar_resposta(payload, ids_existentes)


def carregar_cache(caminho):
    caminho = Path(caminho)
    if not caminho.exists():
        return []
    try:
        with caminho.open(encoding="utf-8") as ficheiro:
            perguntas = json.load(ficheiro)
    except (OSError, json.JSONDecodeError) as erro:
        raise ErroPesquisaPerguntas(
            f"Não foi possível ler o cache de perguntas: {erro}"
        ) from erro
    if not isinstance(perguntas, list):
        raise ErroPesquisaPerguntas("O cache de perguntas tem um formato inválido.")
    for pergunta in perguntas:
        if (
            not isinstance(pergunta, dict)
            or not isinstance(pergunta.get("id"), str)
            or not isinstance(pergunta.get("texto"), str)
            or not isinstance(pergunta.get("opcoes"), list)
            or len(pergunta["opcoes"]) != 4
            or not isinstance(pergunta.get("correcta"), int)
            or not 0 <= pergunta["correcta"] < len(pergunta["opcoes"])
        ):
            raise ErroPesquisaPerguntas(
                "O cache contém uma pergunta num formato inválido."
            )
    return perguntas


def guardar_cache(caminho, perguntas):
    caminho = Path(caminho)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with temporario.open("w", encoding="utf-8") as ficheiro:
            json.dump(perguntas, ficheiro, ensure_ascii=False, indent=2)
        temporario.replace(caminho)
    except OSError as erro:
        raise ErroPesquisaPerguntas(
            f"Não foi possível guardar o cache de perguntas: {erro}"
        ) from erro
