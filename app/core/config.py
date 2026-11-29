from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    NAME: str

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    OPEN_METEO_ARCHIVE_URL: str = "https://archive-api.open-meteo.com/v1/archive"
    OPEN_METEO_FLOOD_URL: str = "https://flood-api.open-meteo.com/v1/flood"
    RAIN_WATCH_MM: float = 50
    RAIN_WARNING_MM: float = 100

    # Drought: share of 1991-2020 years that were as dry or drier (in %).
    DROUGHT_WATCH_PERCENTILE: float = 20
    DROUGHT_WARNING_PERCENTILE: float = 10
    # A normal 30-day window below this is the dry season: no drought flagged.
    DROUGHT_DRY_SEASON_MM: float = 20

    OPEN_METEO_DAILY_LIMIT: int = 10_000
    OPEN_METEO_MONTHLY_LIMIT: int = 300_000
    OPEN_METEO_DAILY_BUDGET: float = 8_000

    # Signs JWT access tokens. HS256 needs at least 32 random bytes.
    SECRET_KEY: SecretStr = Field(min_length=32)
    ACCESS_TOKEN_TTL_MINUTES: int = 15
    REFRESH_TOKEN_TTL_DAYS: int = 7

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()  # type: ignore[call-arg]
