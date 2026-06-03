"""ChatOpenAI クライアントのファクトリ。"""
from langchain_openai import ChatOpenAI

from .config import settings


def agent_llm() -> ChatOpenAI:
    """役割エージェント用（速度重視のモデル）。"""
    return ChatOpenAI(
        model=settings.agent_model,
        max_tokens=settings.agent_max_tokens,
        timeout=settings.request_timeout,
        api_key=settings.openai_api_key,
    )


def orchestrator_llm() -> ChatOpenAI:
    """オーケストレーター用（最小レイテンシのモデル）。"""
    return ChatOpenAI(
        model=settings.orchestrator_model,
        max_tokens=settings.orchestrator_max_tokens,
        timeout=settings.request_timeout,
        api_key=settings.openai_api_key,
    )
