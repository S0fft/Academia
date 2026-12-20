"""Етап 6. Вебінтерфейс RAG-системи."""

import streamlit as st

from step4_retrieve import Retriever
from step5_generate import answer


@st.cache_resource
def load_retriever():
    return Retriever()


def show_result(result):
    st.markdown(result["answer"])

    if result["sources"]:
        st.markdown("**Джерела:**")

        for source in result["sources"]:
            st.markdown(f"\\[{source['n']}\\] [{source['title']}]({source['url']})")

    for warning in result["warnings"]:
        st.warning(warning)

    with st.expander("Знайдені фрагменти"):
        for number, hit in enumerate(result["hits"], 1):
            st.markdown(f"**[{number}] Схожість: {hit['similarity']:.4f}**")
            st.text(hit["text"][:700])


st.set_page_config(page_title="RAG-асистент OWASP", layout="wide")

st.title("RAG-асистент OWASP Cheat Sheet Series")
st.caption("OWASP Foundation | Ліцензія CC BY-SA 4.0")

retriever = load_retriever()

doc = st.sidebar.selectbox(
    "Документ бази знань", ["Усі документи"] + sorted(retriever.docs)
)

history = st.session_state.setdefault("history", [])

for question, result in history:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        show_result(result)

if question := st.chat_input("Запитайте, як захистити застосунок"):
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Шукаю та генерую відповідь..."):
            hits = retriever.search(
                question, doc=None if doc == "Усі документи" else doc
            )
            result = answer(question, retriever, hits)

        show_result(result)

    history.append((question, result))
