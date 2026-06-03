"""エージェント／オーケストレーターの構造化出力スキーマ。"""
from pydantic import BaseModel, Field


class Proposal(BaseModel):
    """1 つの役割エージェントが出す提案。"""

    relevance: int = Field(
        ge=0,
        le=100,
        description="今この瞬間に、この観点の提案を営業担当者へ出すべき度合い（0〜100）。"
        "会話の流れと無関係なら低く、まさに今刺さるなら高く。",
    )
    suggestion: str = Field(
        description="営業担当者がそのまま使える、具体的な一言・問いかけ・次の一手（1〜2文）。",
    )
    reason: str = Field(
        description="なぜ今これが有効かの根拠を簡潔に（1 文）。",
    )


class FinalAdvice(BaseModel):
    """オーケストレーターが選別・統合した最終アドバイス。"""

    primary_role: str = Field(
        description="採用した主たる観点（エージェントの役割ラベル）。",
    )
    advice: str = Field(
        description="営業担当者へ即時提示する、今出すべき最適な一手（1〜2文・簡潔に）。",
    )
    rationale: str = Field(
        description="その一手を今選んだ理由を簡潔に（1 文）。",
    )
