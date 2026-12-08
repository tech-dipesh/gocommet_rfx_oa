from pydantic import PostgresDsn, RedisDsn, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Env(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    DB_URL: PostgresDsn
    REDIS_URL: RedisDsn
    WEB_URL: str = "http://localhost:5173"
    PORT: int = 8000


try:
    env = Env()
except ValidationError as e:
    keys = [str(err["loc"][0]) for err in e.errors()]
    print("please enter these env keys, they are missing or invalid and the server won't work:", keys)
    raise SystemExit(1) from None
