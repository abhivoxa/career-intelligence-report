from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SUPABASE_URL:str
    SUPABASE_SERVICE_ROLE_KEY:str
    SUPABASE_DB_PASSWORD:str
    DATABASE_URL:str # SQLAlchemy connection string for Supabase Postgres

    # LLM-related
    LLM_PROVIDER_PRIORITY: str = "gemini,openai,anthropic"

    # LLM-related settings (optional)
    LLM_PROVIDER: str = "openai"  # "mock" or "openai"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4.1-mini"

    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-3-5-haiku-latest"

    # NEW: debug flag
    DEBUG_LLM_PROMPTS: bool = False

    
    class Config:
        env_file=".env"
        extra="ignore"

settings=Settings()
