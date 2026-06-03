"""FastAPI バックエンド。

フロントからは話者の区切れごとに 1 ターンずつ JSON を送る想定:
    {"speaker": "顧客", "text": "..."}

counterpart（顧客）の発話が届いたタイミングで提案生成をトリガーし、
各エージェントの提案 -> 最終アドバイスの順に WebSocket でストリーミング返却する。
"""
import asyncio
import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .config import settings
from .graph import graph

app: FastAPI = FastAPI(title="Realtime Sales Adviser")


@app.get("/health")
async def health() -> dict:
    """死活監視用。稼働状態と現在のモデル設定を返す。"""
    return {"status": "ok", "agent_model": settings.agent_model,
            "orchestrator_model": settings.orchestrator_model}


async def _generate(websocket: WebSocket, snapshot: list[dict]) -> None:
    """会話スナップショットから提案 -> アドバイスを逐次ストリーム送信する。

    新しいターンに追い越されると外側から cancel され、CancelledError で
    中断する（途中まで送った提案より新しい生成が優先される）。
    """
    state: dict = {"conversation": snapshot, "proposals": [], "advice": None}
    async for update in graph.astream(state, stream_mode="updates"):
        for _node, payload in update.items():
            for p in payload.get("proposals") or []:
                await websocket.send_json({"type": "proposal", **p})
            if payload.get("advice"):
                await websocket.send_json({"type": "advice", **payload["advice"]})


@app.websocket("/ws")
async def ws(websocket: WebSocket) -> None:
    """会話ターンを 1 つずつ受信し、顧客発話を合図に提案生成をトリガーするエンドポイント。

    会話状態は接続ごとにメモリ上で保持する。新しい顧客ターンが届くと進行中の
    生成を破棄し、最新の会話で生成し直す（古いアドバイスが遅れて届くのを防ぐ）。
    """
    await websocket.accept()
    conversation: list[dict] = []  # 接続ごとの会話状態
    current: asyncio.Task | None = None  # 進行中の生成タスク

    async def cancel_current() -> None:
        """進行中の生成タスクがあれば停止し、完全に終わるまで待つ。"""
        if current and not current.done():
            current.cancel()
            # 旧タスクが実際に停止するまで待ってから次を始める（送信の交錯を防ぐ）。
            try:
                await current
            except (asyncio.CancelledError, Exception):
                pass

    try:
        while True:
            msg: dict = json.loads(await websocket.receive_text())
            conversation.append({"speaker": msg["speaker"], "text": msg["text"]})

            # 相手（顧客）が話し終えたターンだけ提案を生成する
            if msg["speaker"] != settings.counterpart_speaker:
                continue

            # 進行中の生成は最新の会話で作り直すため破棄する（先頭ブロッキング回避）。
            await cancel_current()
            current = asyncio.create_task(_generate(websocket, list(conversation)))
    except WebSocketDisconnect:
        await cancel_current()
