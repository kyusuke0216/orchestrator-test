"""アプリ設定。環境変数（.env）から読み込む。"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """環境変数（.env）から読み込むアプリ全体の設定値。"""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 認証
    openai_api_key: str = ""

    # モデル選択（レイテンシ最優先のデフォルト。質を上げたい場合は env で変更）
    agent_model: str = "gpt-4.1"
    orchestrator_model: str = "gpt-4.1-mini"

    # 出力長（短く保つことで生成完了を速くする）
    agent_max_tokens: int = 512
    orchestrator_max_tokens: int = 700

    # API タイムアウト（秒）
    request_timeout: float = 60.0

    # 話者ロール定義
    #   advisee     … アドバイスを受ける側（営業担当者）
    #   counterpart … 相手（顧客）。この話者の発話区切れをトリガーに提案生成する
    advisee_speaker: str = "営業"
    counterpart_speaker: str = "顧客"


settings = Settings()
