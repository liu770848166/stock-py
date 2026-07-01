"""项目路径与配置加载。"""

import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = PROJECT_ROOT / "logs"
MODELS_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "data"
CONFIG_DIR = PROJECT_ROOT / "config"

for directory in (LOGS_DIR, MODELS_DIR, DATA_DIR):
    directory.mkdir(parents=True, exist_ok=True)

load_dotenv(PROJECT_ROOT / ".env")


def get_db_config() -> Dict[str, str]:
    """从环境变量读取数据库配置。"""
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "stock"),
        "charset": os.getenv("DB_CHARSET", "utf8mb4"),
    }


def get_tushare_token() -> str:
    """读取 Tushare API Token。"""
    return os.getenv("TUSHARE_TOKEN", "")
