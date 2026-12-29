"""LangGraph workflow routing security queries across CVEs, MITRE ATT&CK, and logs."""

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from services.api.llm_client import OllamaClient
from services.api.prompting import build_rag_messages
from services.ingestor.rag_store import RagStore
from services.ingestor.schemas import RetrievalResult, RetrievedChunk, SourceType

RouteName = Literal["logs", "vuln", "all"]

_LOG_KEYWORDS = (
    "ssh",
    "login",
    "logins",
    "log",
    "logs",
    "failed password",
    "brute force",
    "404",
    "403",
    "400",
    "ip",
    "traffic",
    "access",
    "suspicious",
    "passwd",
)

_VULN_KEYWORDS = (
    "cve",
    "vulnerable",
    "vulnerability",
    "cvss",
    "patch",
    "upgrade",
    "remediation",
    "mitre",
    "att&ck",
    "version",
)


class AgentState(TypedDict, total=False):
    """State passed between LangGraph nodes."""

    question: str
    top_k: int | None
    route: RouteName
    source_types: list[SourceType]
    retrieval: RetrievalResult
    answer: str
    grounded: bool
    citations: list[str]
    sources: list[RetrievedChunk]
    model: str | None
    refusal_reason: str | None


def classify_question(question: str) -> tuple[RouteName, list[SourceType]]:
    """Deterministically route a security question to the relevant knowledge sources."""
    lower = question.lower()
    is_log = any(kw in lower for kw in _LOG_KEYWORDS)
    is_vuln = any(kw in lower for kw in _VULN_KEYWORDS)

    if is_log and not is_vuln:
        return "logs", ["log", "mitre"]
    if is_vuln and not is_log:
        return "vuln", ["cve", "mitre"]
    return "all", ["cve", "mitre", "log"]


def build_agent_graph(rag_store: RagStore, ollama_client: OllamaClient) -> Any:
    """Compile the LangGraph security analyst workflow."""

    def classify_intent(state: AgentState) -> AgentState:
        route, source_types = classify_question(state["question"])
        return {"route": route, "source_types": source_types}

    def retrieve_context(state: AgentState) -> AgentState:
        result = rag_store.retrieve(
            state["question"],
            top_k=state.get("top_k"),
            source_types=state.get("source_types"),
        )
        return {"retrieval": result}

    def route_after_retrieval(state: AgentState) -> Literal["generate", "refuse"]:
        retrieval = state["retrieval"]
        return "generate" if retrieval.grounded else "refuse"

    def refuse_node(state: AgentState) -> AgentState:
        retrieval = state["retrieval"]
        reason = retrieval.refusal_reason or "Insufficient grounded evidence to answer."
        return {
            "grounded": False,
            "answer": reason,
            "citations": [],
            "sources": [],
            "model": None,
            "refusal_reason": reason,
        }

    async def generate_answer(state: AgentState) -> AgentState:
        retrieval = state["retrieval"]
        messages = build_rag_messages(state["question"], retrieval.chunks)
        answer = await ollama_client.chat(messages)
        return {
            "grounded": True,
            "answer": answer,
            "citations": retrieval.citations,
            "sources": retrieval.chunks,
            "model": ollama_client.settings.ollama_model,
            "refusal_reason": None,
        }

    graph = StateGraph(AgentState)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("refuse_node", refuse_node)

    graph.add_edge(START, "classify_intent")
    graph.add_edge("classify_intent", "retrieve_context")
    graph.add_conditional_edges(
        "retrieve_context",
        route_after_retrieval,
        {"generate": "generate_answer", "refuse": "refuse_node"},
    )
    graph.add_edge("generate_answer", END)
    graph.add_edge("refuse_node", END)

    return graph.compile()
