from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = Field(
        min_length=1,
        description="SQLAlchemy URL for the application database.",
    )
    APP_ENV: str = "development"
    MQTT_BROKER: str = "broker.hivemq.com"
    MQTT_PORT: int = Field(default=1883, ge=1, le=65535)
    MQTT_TOPIC: str = "strata-twin/bridge/sensors/telemetry"
    MQTT_QOS: int = Field(default=1, ge=0, le=2)
    MQTT_USERNAME: str | None = None
    MQTT_PASSWORD: str | None = None
    MQTT_CLIENT_ID: str = "stratatwin-backend"
    SIMULATION_DEVICE_IDS: list[str] = ["ESP32_VIRTUAL_01"]
    SENSOR_ONLINE_WINDOW_SECONDS: int = Field(default=30, ge=1)
    MAX_BATCH_SAMPLES: int = Field(default=4096, ge=1, le=4096)
    API_DEFAULT_LIMIT: int = Field(default=100, ge=1, le=1000)
    API_MAX_LIMIT: int = Field(default=1000, ge=1, le=10000)

    @field_validator("DATABASE_URL", "MQTT_BROKER", "MQTT_TOPIC", "MQTT_CLIENT_ID")
    @classmethod
    def non_blank_setting(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("setting must not be blank")
        return normalized

    @model_validator(mode="after")
    def validate_limit_and_mqtt_credentials(self) -> "Settings":
        if self.API_DEFAULT_LIMIT > self.API_MAX_LIMIT:
            raise ValueError("API_DEFAULT_LIMIT cannot exceed API_MAX_LIMIT")
        if self.MQTT_PASSWORD and not self.MQTT_USERNAME:
            raise ValueError("MQTT_USERNAME is required when MQTT_PASSWORD is set")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
