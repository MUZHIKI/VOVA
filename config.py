import os
from dataclasses import dataclass

@dataclass
class DatabaseConfig:
    """Конфигурация подключения через проброс портов VirtualBox"""
    # Используем данные из теста коллеги, но для своей базы
    host: str = os.getenv("DB_HOST", "127.0.0.1")
    port: int = int(os.getenv("DB_PORT", "5433"))
    database: str = os.getenv("DB_NAME", "station_db")  # Наша база
    user: str = os.getenv("DB_USER", "postgres")  # Используем postgres
    password: str = os.getenv("DB_PASSWORD", "postgres")  # Или ваш пароль
    
    @property
    def connection_string(self):
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

# Создаем экземпляр класса
db_config = DatabaseConfig()

# Для обратной совместимости
DB_CONFIG = {
    'host': db_config.host,
    'port': db_config.port,
    'database': db_config.database,
    'user': db_config.user,
    'password': db_config.password,
}
