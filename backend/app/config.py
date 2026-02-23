from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    data_dir: str = "/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/data"

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }

settings = Settings()
