"""Configuration management using environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"

    # AWS Configuration
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_region: str = "us-east-1"
    s3_bucket_name: str | None = None

    # Kafka Configuration (Optional)
    kafka_bootstrap_servers: str | None = None
    kafka_topic: str | None = None
    use_kafka: bool = False

    # Application Configuration
    log_level: str = "INFO"
    streaming_rate: int = 10  # Events per second
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Data Directories
    data_raw_dir: str = "data/raw"
    data_enriched_dir: str = "data/enriched"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def data_raw_path(self) -> Path:
        """Get Path object for raw data directory."""
        return Path(self.data_raw_dir)

    @property
    def data_enriched_path(self) -> Path:
        """Get Path object for enriched data directory."""
        return Path(self.data_enriched_dir)

    def __init__(self, **kwargs):
        """Initialize settings and create data directories."""
        super().__init__(**kwargs)
        # Create data directories if they don't exist
        self.data_raw_path.mkdir(parents=True, exist_ok=True)
        self.data_enriched_path.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
