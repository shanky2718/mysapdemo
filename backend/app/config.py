"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AquaOpt"
    app_env: str = "demo"
    simulation_mode: bool = True

    # MySQL 8.4 connection settings
    database_url: str = "mysql+pymysql://aquaopt:aquaopt_demo_2026@127.0.0.1:3306/aquaopt"
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "aquaopt"
    mysql_password: str = "aquaopt_demo_2026"
    mysql_database: str = "aquaopt"

    # Security / Auth
    jwt_secret_key: str = "aquaopt-dev-secret-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # SAP BTP Planned / Demo Mode
    sap_btp_mode: str = "demo"
    sap_btp_endpoint: str = "https://planned-sap-btp.example.invalid/odata/v4/aquaopt"

    # ESP32 Ingestion
    esp32_ingest_key: str = "demo-esp32-device-key-change-in-prod"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
