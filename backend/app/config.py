"""全局配置。后续可改为读取环境变量 / .env。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SQLITE_PATH = DATA_DIR / "car_radar.db"

# 前端开发服务器地址（Vite 默认 5173）
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

# 第一版只支持的车型
DEFAULT_MAKE = "Mercedes-Benz"
DEFAULT_MODEL = "E350"
DEFAULT_CHASSIS = "W211"

# TODO: LLM / embedding 的 API key、模型名、向量库路径等配置
