"""Configuration settings loader for referral-pathfinder."""

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

# Default constraint weights for multi-constraint pathfinding
DEFAULT_CONSTRAINT_WEIGHTS: dict[str, float] = {
    "distance": 0.3,
    "bed_availability": 0.4,
    "specialty_match": 0.2,
    "insurance": 0.1,
}

DEFAULT_LOG_LEVEL: str = "INFO"

# Default model configuration
DEFAULT_MODEL_NAME: str = "claude-sonnet-4-6-20250514"
DEFAULT_API_PROVIDER: str = "anthropic"  # "anthropic" or "openai"


@dataclass
class Config:
    """Application configuration container."""

    # API Keys
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None

    # Model settings
    model_name: str = DEFAULT_MODEL_NAME
    api_provider: str = DEFAULT_API_PROVIDER

    # Constraint weights
    default_weights: dict[str, float] = field(
        default_factory=lambda: DEFAULT_CONSTRAINT_WEIGHTS.copy()
    )

    # Logging
    log_level: str = DEFAULT_LOG_LEVEL

    # Rate limiting (for API)
    enable_rate_limit: bool = True
    rate_limit_per_minute: int = 60

    # Data paths
    data_dir: Path = field(default_factory=lambda: Path("data"))
    mock_data_file: str = "mock_alliance_data.json"
    config_file: str = "config.json"


def _find_config_file() -> Path | None:
    """Find config.json in data directory or current directory.

    Returns:
        Path to config file if found, None otherwise.
    """
    # Check data/ directory
    data_config = Path("data") / "config.json"
    if data_config.exists():
        return data_config

    # Check current directory
    current_config = Path("config.json")
    if current_config.exists():
        return current_config

    return None


def _load_weights_from_config(config_path: Path) -> dict[str, float]:
    """Load constraint weights from config file.

    Args:
        config_path: Path to config.json file.

    Returns:
        Dictionary of constraint weights.
    """
    try:
        with open(config_path, encoding="utf-8") as f:
            config_data = json.load(f)

        weights = config_data.get("constraint_weights", {})
        if weights:
            # Validate and fill in defaults for any missing keys
            result = DEFAULT_CONSTRAINT_WEIGHTS.copy()
            for key, value in weights.items():
                if key in result and isinstance(value, (int, float)):
                    result[key] = float(value)
            return result
    except (OSError, json.JSONDecodeError):
        pass

    return DEFAULT_CONSTRAINT_WEIGHTS.copy()


def load_config(config_path: str | None = None) -> Config:
    """Load configuration from environment variables and config file.

    Priority:
    1. Environment variables (highest priority)
    2. Config file (config.json in data/ or current directory)
    3. Defaults (lowest priority)

    Args:
        config_path: Optional explicit path to config.json file.

    Returns:
        Config object with loaded settings.
    """
    # Determine config file path
    if config_path:
        config_file = Path(config_path)
    else:
        config_file = _find_config_file()

    # Load from config file if exists
    file_weights = DEFAULT_CONSTRAINT_WEIGHTS.copy()
    file_log_level = DEFAULT_LOG_LEVEL
    file_model_name = DEFAULT_MODEL_NAME
    file_api_provider = DEFAULT_API_PROVIDER
    file_rate_limit = True
    file_rate_limit_per_minute = 60

    if config_file and config_file.exists():
        try:
            with open(config_file, encoding="utf-8") as f:
                config_data = json.load(f)

            file_weights = _load_weights_from_config(config_file)
            file_log_level = config_data.get("log_level", DEFAULT_LOG_LEVEL)
            file_model_name = config_data.get(
                "model_name", config_data.get("llm_model", DEFAULT_MODEL_NAME)
            )
            file_api_provider = config_data.get("api_provider", DEFAULT_API_PROVIDER)

            rate_limit_config = config_data.get("rate_limit", {})
            if isinstance(rate_limit_config, dict):
                file_rate_limit = rate_limit_config.get("enabled", True)
                file_rate_limit_per_minute = rate_limit_config.get("per_minute", 60)
            elif isinstance(rate_limit_config, bool):
                file_rate_limit = rate_limit_config

        except (OSError, json.JSONDecodeError) as e:
            logging.warning(f"Failed to load config from {config_file}: {e}")

    # Environment variables (highest priority)
    # API Keys
    openai_key = os.environ.get("OPENAI_API_KEY") or os.environ.get(
        "OPENAI_API_KEY_FILE", ""
    )
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get(
        "ANTHROPIC_API_KEY_FILE", ""
    )

    # If key files exist, read from them
    if openai_key and Path(openai_key).exists():
        with open(openai_key) as f:
            openai_key = f.read().strip()
    if anthropic_key and Path(anthropic_key).exists():
        with open(anthropic_key) as f:
            anthropic_key = f.read().strip()

    # Model settings from env
    env_model_name = os.environ.get("LLM_MODEL_NAME")
    env_api_provider = os.environ.get("API_PROVIDER")

    # Weights from env (format: "distance=0.3,bed_availability=0.4,...")
    env_weights_str = os.environ.get("CONSTRAINT_WEIGHTS")
    env_weights: dict[str, float] | None = None
    if env_weights_str:
        try:
            env_weights = {}
            for pair in env_weights_str.split(","):
                key, value = pair.split("=")
                env_weights[key.strip()] = float(value.strip())
        except (ValueError, TypeError):
            logging.warning(
                f"Invalid CONSTRAINT_WEIGHTS format: {env_weights_str}, "
                "using defaults"
            )

    # Log level from env
    env_log_level = os.environ.get("LOG_LEVEL")

    # Rate limit from env
    env_rate_limit = os.environ.get("API_ENABLE_RATE_LIMIT", "").lower()
    env_rate_limit_per_minute = int(
        os.environ.get("API_RATE_LIMIT_PER_MINUTE", "60")
    )

    # Build final config
    final_weights = env_weights or file_weights
    final_log_level = env_log_level or file_log_level
    final_model_name = env_model_name or file_model_name
    final_api_provider = env_api_provider or file_api_provider

    # Handle rate limit boolean from string
    if env_rate_limit in ("true", "1", "yes"):
        final_enable_rate_limit = True
    elif env_rate_limit in ("false", "0", "no"):
        final_enable_rate_limit = False
    else:
        final_enable_rate_limit = file_rate_limit

    return Config(
        openai_api_key=openai_key if openai_key else None,
        anthropic_api_key=anthropic_key if anthropic_key else None,
        model_name=final_model_name,
        api_provider=final_api_provider,
        default_weights=final_weights,
        log_level=final_log_level,
        enable_rate_limit=final_enable_rate_limit,
        rate_limit_per_minute=env_rate_limit_per_minute,
    )


def get_api_key(config: Config) -> str | None:
    """Get the appropriate API key based on configured provider.

    Args:
        config: Config object.

    Returns:
        API key string or None if not configured.
    """
    if config.api_provider == "openai":
        return config.openai_api_key
    return config.anthropic_api_key
