"""Streamlit chat UI for SentinelRAG."""

import httpx
import streamlit as st

from services.ui.client import get_api_base_url, query_api

st.set_page_config(page_title="SentinelRAG", page_icon="🛡️", layout="wide")
st.title("SentinelRAG — AI Security Analyst")
st.caption("Grounded answers over CVEs, MITRE ATT&CK, and SSH/nginx logs.")

with st.sidebar:
    st.subheader("Connection")
    api_url = st.text_input("API Base URL", value=get_api_base_url())
    st.subheader("Sample Questions")
    examples = [
        "Is nginx 1.18 vulnerable?",
        "Any suspicious SSH logins?",
        "Any 404 or path traversal in nginx logs?",
        "What is the weather in Tokyo?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state["pending_question"] = ex

if "messages" not in st.session_state:
    st.session_state["messages"] = []

for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("citations"):
            st.caption("Citations: " + ", ".join(msg["citations"]))
        if msg.get("sources"):
            with st.expander("Retrieved Evidence"):
                for src in msg["sources"]:
                    st.markdown(
                        f"- **{src['citation']}** (score=`{src['score']}`): {src['content']}"
                    )

prompt = st.chat_input("Ask a security question...") or st.session_state.pop("pending_question", None)

if prompt:
    st.session_state["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"), st.spinner("Analyzing security knowledge base..."):
        try:
            data = query_api(prompt, api_base_url=api_url)
            grounded = data.get("grounded", False)
            route = data.get("route", "unknown")
            answer = data.get("answer", "")
            citations = data.get("citations", [])
            sources = data.get("sources", [])

            if grounded:
                st.markdown(f"**Route:** `{route}`\n\n{answer}")
                if citations:
                    st.caption("Citations: " + ", ".join(citations))
                if sources:
                    with st.expander("Retrieved Evidence"):
                        for src in sources:
                            st.markdown(
                                f"- **{src['citation']}** (score=`{src['score']}`): "
                                f"{src['content']}"
                            )
            else:
                st.warning(f"Refused (low confidence): {answer}")

            st.session_state["messages"].append(
                {
                    "role": "assistant",
                    "content": answer,
                    "citations": citations,
                    "sources": sources,
                }
            )
        except httpx.HTTPError as exc:
            err_msg = f"API request failed: {exc}"
            st.error(err_msg)
            st.session_state["messages"].append({"role": "assistant", "content": err_msg})
