"""役割分担エージェント。各エージェントは 1 つの専門観点から提案を返す。"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable

from .llm import agent_llm
from .prompts import COMMON_FRAMING, ROLES, render_conversation
from .schemas import Proposal

# LLM とスキーマ束縛は使い回す（ステートレスなので並列呼び出し安全）。
_structured: Runnable = agent_llm().with_structured_output(Proposal)


async def run_role_agent(role_key: str, conversation: list[dict]) -> dict:
    """指定した役割の観点で会話を読み、提案を 1 つ生成して返す。

    Args:
        role_key: ``ROLES`` のキー（例: ``"budget"``）。担当する専門観点を決める。
        conversation: ``[{'speaker':.., 'text':..}, ...]`` 形式の会話履歴。

    Returns:
        ``Proposal`` の各フィールドに ``role`` / ``role_key`` を加えた dict。
    """
    role: dict[str, str] = ROLES[role_key]
    conv_text: str = render_conversation(conversation)

    # system は「共通フレーミング+会話履歴」のみ。全エージェントで完全に同一になるため、
    # OpenAI の自動プロンプトキャッシュ（共通プレフィックスを自動キャッシュ）が効く。
    # 役割ごとに異なる指示は user 側へ置き、共通プレフィックスを壊さない。
    system: str = f"{COMMON_FRAMING}\n\n# これまでの会話\n{conv_text}"
    messages: list = [
        SystemMessage(content=system),
        HumanMessage(
            content=f"{role['instruction']}\n\n"
            "上記の会話を踏まえ、あなたの専門観点から、"
            "営業担当者が次に取るべき一手を提案してください。"
        ),
    ]

    proposal: Proposal = await _structured.ainvoke(messages)
    return {"role": role["label"], "role_key": role_key, **proposal.model_dump()}
