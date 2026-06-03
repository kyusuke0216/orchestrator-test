# リアルタイム営業アドバイザー（バックエンド・プロトタイプ）

1対1の会話（話者分離済みの文字起こし）をもとに、営業担当者へ「今出すべき一手」を
リアルタイムにアドバイスする AI エージェントのバックエンド試作。

## アーキテクチャ

```
フロント（話者区切れでテキスト送信）
        │  {"speaker":"顧客","text":"..."}
        ▼
   WebSocket (/ws)
        │  顧客の発話ターンをトリガーに生成
        ▼
   LangGraph
        START ──┬─> 深堀エージェント        ──┐
                ├─> 予算・コスト懸念        ──┤
                ├─> 競合・比較検討          ──┼─> オーケストレーター ─> END
                └─> クロージング・次アクション ┘     (今出すべき一手を選別/統合)
        │
        ▼  proposal × N → advice の順にストリーミング返却
   フロント
```

- **役割エージェント**（並列・`gpt-4.1`）: 観点ごとに専門化。構造化出力で `relevance / suggestion / reason` を返す。
- **オーケストレーター**（`gpt-4.1-mini`）: 全提案から「今この瞬間に出すべき一手」を選別・統合。最小レイテンシ重視。
- **プロンプトキャッシュ**: OpenAI の自動キャッシュを活用。共通フレーミング＋会話履歴を全エージェントで同一の system に置き、役割固有の指示は user 側へ。同一ターン内の 2 番目以降の呼び出し・ターンまたぎでヒット。
- モデルは `.env` で差し替え可能（質を上げたいなら `gpt-5` などに変更）。

## セットアップ

```bash
cp .env.example .env
# .env を編集して OPENAI_API_KEY を設定
docker compose build
```

## バックエンド単体テスト（サンプル会話を流す）

サーバを立てずに、サンプル会話を 1 ターンずつグラフへ流し込み、
顧客発話のたびに各エージェント提案＋最終アドバイスを表示する:

```bash
docker compose run --rm backend python -m scripts.run_sample
```

## サーバ起動 + WebSocket でテスト

```bash
docker compose up            # /ws と /health を起動
# 別ターミナルで（ローカルに websockets が入っていれば）
python -m scripts.ws_client  # サンプル会話を WebSocket で送信
```

`GET /health` でモデル設定を確認できます。

## WebSocket プロトコル

- 送信（フロント → サーバ、話者区切れごと）: `{"speaker": "顧客", "text": "..."}`
- 受信（サーバ → フロント）:
  - `{"type": "proposal", "role": "深堀", "relevance": 80, "suggestion": "...", "reason": "..."}`（エージェント完了ごと）
  - `{"type": "advice", "primary_role": "...", "advice": "...", "rationale": "..."}`（最終）

## ファイル構成

| パス | 役割 |
|------|------|
| `app/config.py` | 設定（モデル・話者ロール） |
| `app/schemas.py` | 構造化出力スキーマ |
| `app/prompts.py` | プロンプト・役割定義・キャッシュ戦略 |
| `app/agents.py` | 役割エージェント |
| `app/orchestrator.py` | オーケストレーター |
| `app/graph.py` | LangGraph 組み立て |
| `app/main.py` | FastAPI + WebSocket |
| `scripts/run_sample.py` | バックエンド単体テスト |
| `scripts/ws_client.py` | WebSocket テストクライアント |
| `sample_data/conversation.json` | サンプル会話（話者分離済み） |

## 今後の拡張（先読み生成）

現状は「区切れで送信 → そこから生成」。レイテンシをさらに詰めるには、フロントから
Azure AI Speech の `Recognizing`（途中結果）も送り、相手の発話中からエージェントを
先読み再生成 → `Recognized`（区切れ＝確定）で最新版をオーケストレーションする。
WebSocket プロトコルに interim メッセージ種別を足すだけで移行できる構成。
