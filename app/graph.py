"""LangGraph 組み立て。

  START ──┬─> agent_deep_dive   ──┐
          ├─> agent_budget      ──┤
          ├─> agent_competitor  ──┼─> orchestrator ─> END
          └─> agent_closing     ──┘
   (役割エージェントを並列実行 -> 全部揃ったらオーケストレーターが選別)
"""
import operator
from typing import Annotated, Optional

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from .agents import run_role_agent
from .orchestrator import run_orchestrator
from .prompts import ROLES


class GraphState(TypedDict):
    """グラフ全体で共有する状態。

    Attributes:
        conversation: ``[{'speaker':.., 'text':..}, ...]`` 形式の会話履歴。
        proposals: 各役割エージェントの提案。``operator.add`` で並列出力を結合する。
        advice: オーケストレーターが選別した最終アドバイス（生成前は ``None``）。
    """

    conversation: list  # [{'speaker':.., 'text':..}, ...]
    proposals: Annotated[list, operator.add]  # 並列ノードの出力を結合
    advice: Optional[dict]


def _make_agent_node(role_key: str):
    """指定した役割を実行する非同期ノード関数を生成して返す（クロージャ）。"""

    async def node(state: GraphState) -> dict:
        """役割エージェントを 1 回実行し、提案を state へ追記する。"""
        proposal: dict = await run_role_agent(role_key, state["conversation"])
        return {"proposals": [proposal]}

    return node


async def _orchestrator_node(state: GraphState) -> dict:
    """全エージェントの提案を受け取り、最終アドバイスを state へ書き込むノード。"""
    advice: dict = await run_orchestrator(state["conversation"], state["proposals"])
    return {"advice": advice}


def build_graph():
    """役割エージェントを並列ファンアウトし、オーケストレーターでファンインするグラフを構築・コンパイルする。"""
    g: StateGraph = StateGraph(GraphState)
    g.add_node("orchestrator", _orchestrator_node)

    for role_key in ROLES:
        name: str = f"agent_{role_key}"
        g.add_node(name, _make_agent_node(role_key))
        g.add_edge(START, name)          # 並列にファンアウト
        g.add_edge(name, "orchestrator")  # 全エージェント完了後にファンイン

    g.add_edge("orchestrator", END)
    return g.compile()


graph = build_graph()
