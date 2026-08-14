from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    db_driver: str = "ODBC+Driver+18+for+SQL+Server"
    db_server: str = "localhost"
    db_name: str = "meeting_notes"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    secret_key: str = "changeme"

    # Whisper
    whisper_model: str = "base"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # Audio device overrides (None = auto-detect on first use)
    audio_mic_device_index: int | None = None
    audio_loopback_device_index: int | None = None
    # Software gain applied to mic input (1.0 = no change, 5.0 = 5x louder)
    audio_mic_gain: float = 3.0

    @property
    def database_url(self) -> str:
        driver = self.db_driver.replace("+", " ")
        return (
            f"mssql+pyodbc://@{self.db_server}/{self.db_name}"
            f"?driver={driver}&trusted_connection=yes&TrustServerCertificate=yes"
        )


settings = Settings()
