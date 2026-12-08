import os
from dataclasses import dataclass, field
from pathlib import Path

# Load .env from the project root (two levels up from this file)
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    app_name: str = "AgriMarket Intelligence"
    api_v1_prefix: str = "/api/v1"
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/agrimarket",
    )
    data_gov_in_api_key: str = os.getenv("DATA_GOV_IN_API_KEY", "")
    data_gov_in_resource_id: str = os.getenv(
        "DATA_GOV_IN_RESOURCE_ID",
        "9ef84268-d588-465a-a308-a864a43d0070",
    )
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )
    backend_cors_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv(
                "BACKEND_CORS_ORIGINS",
                "http://localhost:5173,http://localhost:3000",
            ).split(",")
            if origin.strip()
        ]
    )


settings = Settings()
