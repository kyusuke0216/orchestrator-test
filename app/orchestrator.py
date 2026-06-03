"""オーケストレーター。各エージェントの提案から『今出すべき一手』を選別・統合する。"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable

from .llm import orchestrator_llm
from .prompts import ORCHESTRATOR_FRAMING, render_conversation, render_proposals
from .schemas import FinalAdvice

_structured: Runnable = orchestrator_llm().with_structured_output(FinalAdvice)


async def run_orchestrator(conversation: list[dict], proposals: list[dict]) -> dict:
    """各エージェントの提案から『今出すべき一手』を 1 つ選別・統合して返す。

    Args:
        conversation: ``[{'speaker':.., 'text':..}, ...]`` 形式の会話履歴。
        proposals: 役割エージェントが返した提案 dict のリスト。

    Returns:
        ``FinalAdvice`` を dict 化した最終アドバイス。
    """
    conv_text: str = render_conversation(conversation)
    prop_text: str = render_proposals(proposals)

    messages: list = [
        SystemMessage(content=ORCHESTRATOR_FRAMING),
        HumanMessage(
            content=(
                f"# 会話\n{conv_text}\n\n"
                f"# 各エージェントの提案\n{prop_text}\n\n"
                "上記から、今この瞬間に営業担当者へ提示すべき最適な一手を選び、"
                "簡潔なアドバイスにしてください。"
            )
        ),
    ]

    result: FinalAdvice = await _structured.ainvoke(messages)
    return result.model_dump()
