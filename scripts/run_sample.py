"""バックエンド単体テスト用ランナー。

WebSocket を立てず、サンプル会話（話者分離済み）を 1 ターンずつ
グラフに流し込み、顧客発話のたびに各エージェント提案と最終アドバイスを表示する。

    python -m scripts.run_sample
"""
import asyncio
import json
from pathlib import Path

from app.config import settings
from app.graph import graph

SAMPLE: Path = Path(__file__).resolve().parent.parent / "sample_data" / "conversation.json"


async def main() -> None:
    """サンプル会話を 1 ターンずつグラフへ流し、顧客発話ごとに結果を出力する。"""
    turns: list[dict] = json.loads(SAMPLE.read_text(encoding="utf-8"))
    conversation: list[dict] = []

    for turn in turns:
        conversation.append(turn)
        print(f"\n{turn['speaker']}: {turn['text']}")

        # 相手（顧客）の発話区切れをトリガーに提案生成
        if turn["speaker"] != settings.counterpart_speaker:
            continue

        print("  ── AI アドバイス生成中 ...")
        state: dict = {"conversation": list(conversation), "proposals": [], "advice": None}
        result: dict = await graph.ainvoke(state)

        for p in sorted(result["proposals"], key=lambda x: -x["relevance"]):
            print(f"    [{p['role']:<14}] relevance={p['relevance']:>3}  {p['suggestion']}")

        adv: dict = result["advice"]
        print(f"  ★ 採用 [{adv['primary_role']}] {adv['advice']}")
        print(f"     根拠: {adv['rationale']}")


if __name__ == "__main__":
    asyncio.run(main())
