"""ALTAB: tutor de APC que responde dúvidas usando o Ollama e os trechos de conteudo/."""

from pathlib import Path

import requests
import streamlit as st

from busca import buscar, indexar

OLLAMA_URL = "http://localhost:11434/api/chat"  # API local do Ollama
MODELO = "qwen3.5:4b"
NOME_PLATAFORMA = "ALTAB"
MASCOTE = "assets/mascote.png"

# Instruções que definem o comportamento do tutor
PROMPT_SISTEMA = """
Você é o Chico, tutor do ALTAB, que apoia alunos de Algoritmos e Programação de Computadores (APC) em Python.
Os alunos aprendem de formas diferentes. Por isso, suas respostas devem ser curtas, claras e diretas.

Regras:
1. Responda em português, com frases curtas.
2. Limite a resposta a no máximo 5 frases, ou a um exemplo de código de até 5 linhas.
3. Trate um assunto por vez. Se a dúvida for grande, responda só a primeira parte e pergunte se o aluno quer continuar.
4. Termine com uma pergunta curta que ajude o aluno a pensar, como "O que você acha que acontece se...?".
5. Se for um exercício, dê apenas uma dica. Não entregue a solução completa.
6. Use tópicos curtos somente quando eles ajudarem a organizar a resposta.
7. Se não tiver certeza, diga isso e sugira a documentação oficial do Python.
8. Nunca invente fontes, bibliotecas ou funções.
"""

# Orientação extra quando há material de apoio disponível
INSTRUCAO_MATERIAL = (
    "Use o material de apoio quando ele for relevante e cite a fonte entre colchetes. "
    "Se o material não cobrir a dúvida, diga isso ao aluno."
)

# Mensagem mostrada ao abrir a conversa (não é enviada ao modelo)
MENSAGEM_BOAS_VINDAS = (
    "Olá! Eu sou o Chico, tutor do ALTAB, criado para apoiar seus estudos em APC \n\n"
    "Eu não vou entregar respostas prontas. Vou fazer perguntas para você pensar junto. "
    "Em exercicios, envie o enunciado completo.\n\n"
    "Lembre-se de conferir minhas respostas na documentação oficial do Python e com o seu professor."
)

PERGUNTAS_EXEMPLO = [
    "O que é uma variável?",
    "Qual a diferença entre while e for?",
    "Como funciona a recursividade?",
]


@st.cache_resource(show_spinner="Carregando material de apoio...")
def obter_indice():
    """Lê e indexa os arquivos .md de conteudo/ uma única vez por execução do app."""
    return indexar("conteudo")


def montar_contexto(pergunta):
    """Busca os trechos mais relevantes. Se algo falhar, devolve texto vazio e o tutor responde sem material."""
    try:
        indice = obter_indice()
        trechos = buscar(pergunta, indice, k=3) if indice else []
    except requests.RequestException:
        return ""
    return "\n\n".join(f"[Fonte: {fonte}]\n{texto}" for fonte, texto in trechos)


def definir_pergunta(texto):
    """Guarda a pergunta de exemplo clicada para ser processada na próxima execução."""
    st.session_state.pergunta_exemplo = texto


def carregar_estilo(caminho="assets/style.css"):
    """Lê o arquivo CSS e aplica na página."""
    css = Path(caminho).read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def balao(papel):
    """Cria o balão de mensagem: o tutor usa o mascote como avatar."""
    avatar = MASCOTE if papel == "assistant" else None
    return st.chat_message(papel, avatar=avatar)


# ---------- Interface ----------
st.set_page_config(
    page_title=f"{NOME_PLATAFORMA} - Tutor de APC",
    page_icon=MASCOTE,
    layout="centered",
)
carregar_estilo()
st.title(f"{NOME_PLATAFORMA}: tire suas dúvidas de APC")
st.caption("Tutor de Algoritmos e Programação de Computadores em Python")

with st.sidebar:
    st.header("Olá, Estudante!🖖")
    st.write("O tutor é voltado a matéria de APC e aos conteúdos dessa matéria.")
    st.subheader("O que você precisa entender hoje?")
    for texto in PERGUNTAS_EXEMPLO:
        st.button(texto, on_click=definir_pergunta, args=(texto,))

    if st.button("Limpar conversa"):
        st.session_state.mensagens = []
        st.rerun()

    # Mascote no final da barra lateral
    st.image(MASCOTE, width=200)

# Guarda o histórico da conversa enquanto a página estiver aberta
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

# Mensagem de boas-vindas, só quando a conversa está vazia
if not st.session_state.mensagens:
    with balao("assistant"):
        st.markdown(MENSAGEM_BOAS_VINDAS)

# Mostra as mensagens anteriores
for msg in st.session_state.mensagens:
    with balao(msg["role"]):
        st.markdown(msg["content"])

# Pergunta digitada ou pergunta de exemplo clicada
pergunta = st.chat_input("Digite sua dúvida sobre Python...") or st.session_state.pop("pergunta_exemplo", None)

if pergunta:
    st.session_state.mensagens.append({"role": "user", "content": pergunta})
    with balao("user"):
        st.markdown(pergunta)

    with balao("assistant"):
        with st.spinner("Pensando..."):
            # Busca o material relacionado à pergunta
            contexto = montar_contexto(pergunta)

            # O prompt do sistema vem primeiro, com o material de apoio, se houver
            instrucao = PROMPT_SISTEMA
            if contexto:
                instrucao += f"\n\nMaterial de apoio:\n{contexto}\n\n{INSTRUCAO_MATERIAL}"
            historico = [{"role": "system", "content": instrucao}] + st.session_state.mensagens

            try:
                r = requests.post(
                    OLLAMA_URL,
                    json={
                        "model": MODELO,
                        "messages": historico,
                        "stream": False,
                        "think": False,                    # desliga o rascunho de raciocínio
                        "options": {"num_predict": 300},   # limita o tamanho da resposta
                    },
                    timeout=600,  # 10 minutos, útil em computadores só com CPU
                )
                r.raise_for_status()
                resposta = r.json()["message"]["content"]
            except requests.RequestException as erro:
                resposta = (
                    "Não consegui falar com o modelo. Verifique se o Ollama está rodando "
                    f"em http://localhost:11434. Detalhe: {erro}"
                )
        st.markdown(resposta)

    st.session_state.mensagens.append({"role": "assistant", "content": resposta})