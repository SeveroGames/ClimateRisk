import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    PROJECT_NAME: str = "ClimateRisk API – Sierra Centro Ecuador"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/climaterisk_dw",
    )
    ARTIFACTS_DIR: Path = ROOT_DIR / "models" / "artifacts"
    REGISTRY_PATH: Path = ROOT_DIR / "models" / "registry" / "model_registry.json"
    FEATURES_TEST_PATH: Path = ROOT_DIR / "data" / "processed" / "ml_features" / "test.parquet"


settings = Settings()