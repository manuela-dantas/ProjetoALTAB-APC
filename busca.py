"""Busca trechos relevantes em conteudo/ usando embeddings do Ollama."""

import math
from pathlib import Path

import requests

OLLAMA = "http://localhost:11434"
MODELO_EMBED = "nomic-embed-text"


def dividir(texto, tamanho=800):
    """Divide o texto em blocos de até ~800 caracteres, respeitando parágrafos."""
    blocos, atual = [], ""
    for paragrafo in texto.split("\n\n"):
        if atual and len(atual) + len(paragrafo) > tamanho:
            blocos.append(atual.strip())
            atual = ""
        atual += paragrafo + "\n\n"
    if atual.strip():
        blocos.append(atual.strip())
    return blocos


def embutir(textos):
    """Converte uma lista de textos em vetores numéricos."""
    r = requests.post(
        f"{OLLAMA}/api/embed",
        json={"model": MODELO_EMBED, "input": textos},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["embeddings"]


def similaridade(a, b):
    """Mede o quanto dois vetores apontam para o mesmo sentido (de -1 a 1)."""
    produto = sum(x * y for x, y in zip(a, b))
    norma = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return produto / norma if norma else 0.0


def indexar(pasta="conteudo"):
    """Lê todos os .md da pasta e gera um índice de (fonte, texto, vetor)."""
    trechos = []
    for arquivo in Path(pasta).glob("*.md"):
        for bloco in dividir(arquivo.read_text(encoding="utf-8")):
            trechos.append((arquivo.name, bloco))
    vetores = embutir([texto for _, texto in trechos])
    return [(fonte, texto, vetor) for (fonte, texto), vetor in zip(trechos, vetores)]


def buscar(pergunta, indice, k=3):
    """Retorna os k trechos mais parecidos com a pergunta."""
    vetor_pergunta = embutir([pergunta])[0]
    ranking = sorted(
        indice,
        key=lambda item: similaridade(vetor_pergunta, item[2]),
        reverse=True,
    )
    return [(fonte, texto) for fonte, texto, _ in ranking[:k]]