from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL: str = "deepseek-v4-pro"

    WIKI_BASE_PATH: str = ""
    WECHAT_BOT_ID: str = ""
    WECHAT_BOT_SECRET: str = ""

    LUMINA_VAULT_PATH: str = str(Path(__file__).resolve().parent.parent / "vault")
    LUMINA_DATA_PATH: str = str(Path(__file__).resolve().parent.parent / "data")

    @property
    def vault(self) -> Path:
        return Path(self.LUMINA_VAULT_PATH)

    @property
    def inbox(self) -> Path:
        return self.vault / "_inbox"

    @property
    def fragments_dir(self) -> Path:
        return self.vault / "fragments"

    @property
    def ideas_dir(self) -> Path:
        return self.vault / "ideas"

    @property
    def db_path(self) -> Path:
        return Path(self.LUMINA_DATA_PATH) / "fragments.db"


settings = Settings()
