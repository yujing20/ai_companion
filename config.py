from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path  # 这一行必须有，用来处理路径

class Settings(BaseSettings):
    # 数据库配置
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_NAME: str = "ai_companion"
    
    # 接口配置（注意：为了避开你电脑里的旧环境变量，咱们把名字改了）
    NEW_DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"

    @property
    def database_url(self):
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # 获取当前 config.py 所在的绝对路径，并拼接 .env
    env_path: Path = Path(__file__).parent / ".env"

    # 指定配置文件路径
    model_config = SettingsConfigDict(
        env_file=str(env_path), 
        env_file_encoding="utf-8",
        extra="ignore"
    )

# 实例化配置对象
settings = Settings()