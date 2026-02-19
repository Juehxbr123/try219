from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    database_url: str = 'mysql+pymysql://root:root@db:3306/chel3d'
    jwt_secret: str = 'change-me'
    jwt_algorithm: str = 'HS256'
    jwt_exp_hours: int = 24

    admin_username: str = 'admin'
    admin_password: str = 'admin123'

    bot_token: str = ''
    manager_chat_id: int = 5288005751


settings = Settings()
