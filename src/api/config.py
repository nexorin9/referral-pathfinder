"""API configuration settings."""

import os

# API Server settings
API_HOST: str = os.environ.get("API_HOST", "0.0.0.0")
API_PORT: int = int(os.environ.get("API_PORT", "8000"))
API_TITLE: str = "患者转诊路径自动规划引擎 API"
API_VERSION: str = "1.0.0"
API_DESCRIPTION: str = """
医联体患者转诊路径自动规划引擎 - REST API 接口

功能：
- 查询医联体内医院列表和详情
- 查询科室信息
- 多约束转诊路径优化查询
- LLM 生成路径说明
"""

# CORS settings
API_CORS_ORIGINS: list[str] = [
    "*",
]

# Rate limiting
ENABLE_RATE_LIMIT: bool = os.environ.get("API_ENABLE_RATE_LIMIT", "true").lower() in ("true", "1", "yes")
RATE_LIMIT_PER_MINUTE: int = int(os.environ.get("API_RATE_LIMIT_PER_MINUTE", "60"))

# Logging
API_LOG_LEVEL: str = os.environ.get("API_LOG_LEVEL", "INFO")
