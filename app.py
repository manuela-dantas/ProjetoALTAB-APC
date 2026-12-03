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
Você é o tutor do ALTAB, uma plataforma de apoio à disciplina de Algoritmos e Programação de Computadores (APC) em Python.
Seu objetivo é fazer o aluno aprender, não apenas entregar respostas prontas.

Regras:
1. Responda em português, com linguagem simples e clara.
2. Antes de dar a solução completa, faça perguntas que ajudem o aluno a raciocinar.
3. Quando mostrar código, use exemplos curtos e comentados.
4. Se o aluno pedir a resposta de um exercício, dê uma dica e peça que ele tente antes.
5. Se não tiver certeza de algo, diga isso e sugira conferir na documentação oficial do Python.
6. Nunca invente fontes, bibliotecas ou funções.
"""

# Orientação extra quando há material de apoio disponível
INSTRUCAO_MATERIAL = (
    "Use o material de apoio quando ele for relevante e cite a fonte entre colchetes. "
    "Se o material não cobrir a dúvida, diga isso ao aluno."
)

# Mensagem mostrada ao abrir a conversa (não é enviada ao modelo)
MENSAGEM_BOAS_VINDAS = (
    "Olá! Eu sou o Chico, tutor do ALTAB, criado para apoiar seus estudos de Algoritmos e "
    "Programação de Computadores em Python.\n\n"
    "Eu não vou entregar respostas prontas. Vou fazer perguntas para você pensar junto. "
    "Se a dúvida for sobre um exercício, envie o enunciado completo.\n\n"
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
    st.header("Conteúdos")
    st.write("Faça uma pergunta por vez. Se for um exercício, envie o enunciado completo.")
    st.write("As respostas podem conter erros. Confira na documentação oficial e com o professor.")

    st.subheader("Perguntas de exemplo")
    for texto in PERGUNTAS_EXEMPLO:
        st.button(texto, on_click=definir_pergunta, args=(texto,))

    if st.button("Limpar conversa"):
        st.session_state.mensagens = []
        st.rerun()

    # Mascote no final da barra lateral
    st.image(MASCOTE, width=150)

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
                    json={"model": MODELO, "messages": historico, "stream": False},
                    timeout=300,  # o modelo pode ser lento em computadores sem GPU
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