from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/asset_ingestion"
    openai_api_key: str = ""
    ai_confidence_auto: float = 0.85
    ai_confidence_prompt: float = 0.50
    header_scan_rows: int = 10
    sheet_relevance_high: float = 0.50   # fraction of headers matching schema
    sheet_relevance_uncertain: float = 0.20
    max_upload_mb: int = 50

    class Config:
        env_file = ".env"


settings = Settings()
