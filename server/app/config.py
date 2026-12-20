"""应用配置（环境变量可覆盖）。

作者：李其蔓 2024214355（班级号 13002403）
"""
import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


class Settings:
    def __init__(self, **overrides):
        self.database_url = overrides.get(
            "database_url",
            os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "lostfound.db")),
        )
        self.secret_key = overrides.get(
            "secret_key",
            os.environ.get("SECRET_KEY", "campus-lostfound-secret-2024214355"),
        )
        self.token_ttl_hours = int(overrides.get("token_ttl_hours", os.environ.get("TOKEN_TTL_HOURS", "168")))
        self.max_items_per_user = int(overrides.get("max_items_per_user", os.environ.get("MAX_ITEMS_PER_USER", "50")))
        self.frontend_dist = overrides.get(
            "frontend_dist",
            os.environ.get("FRONTEND_DIST", os.path.join(BASE_DIR, "web", "dist")),
        )
        self.title = "校园失物招领平台 API"
        self.version = "1.0.0"
