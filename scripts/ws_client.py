"""WebSocket 経由でサンプル会話を流し込むテストクライアント。

バックエンド起動後に:
    python -m scripts.ws_client
フロントエンドからの送信（話者区切れごとに 1 ターン）を模擬する。
"""
import asyncio
import json
from pathlib import Path

import websockets

SAMPLE: Path = Path(__file__).resolve().parent.parent / "sample_data" / "conversation.json"
URL: str = "ws://localhost:8000/ws"


async def main() -> None:
    """サンプル会話を WebSocket でサーバへ送り、返ってくる提案・アドバイスを表示する。"""
    turns: list[dict] = json.loads(SAMPLE.read_text(encoding="utf-8"))

    async with websockets.connect(URL) as ws:
        for turn in turns:
            print(f"\n{turn['speaker']}: {turn['text']}")
            await ws.send(json.dumps(turn))

            # 顧客ターンの後はサーバが提案+アドバイスを push してくる。
            # advice を受け取るまで読み続ける（顧客ターンでないなら何も来ない）。
            if turn["speaker"] != "顧客":
                continue
            while True:
                resp: dict = json.loads(await ws.recv())
                if resp["type"] == "proposal":
                    print(f"    [{resp['role']}] relevance={resp['relevance']}  {resp['suggestion']}")
                elif resp["type"] == "advice":
                    print(f"  ★ 採用 [{resp['primary_role']}] {resp['advice']}")
                    break


if __name__ == "__main__":
    asyncio.run(main())
