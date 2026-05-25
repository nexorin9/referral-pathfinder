"""Unit tests for the config module."""

import pytest
from src.config.settings import (
    DEFAULT_CONSTRAINT_WEIGHTS,
    Config,
    get_api_key,
    load_config,
)


class TestConfigSettings:
    """Test cases for config.settings module."""

    def test_default_constraint_weights(self):
        """Test DEFAULT_CONSTRAINT_WEIGHTS has correct structure."""
        assert isinstance(DEFAULT_CONSTRAINT_WEIGHTS, dict)
        assert "distance" in DEFAULT_CONSTRAINT_WEIGHTS
        assert "bed_availability" in DEFAULT_CONSTRAINT_WEIGHTS
        assert "specialty_match" in DEFAULT_CONSTRAINT_WEIGHTS
        assert "insurance" in DEFAULT_CONSTRAINT_WEIGHTS
        # Check values sum to ~1.0
        total = sum(DEFAULT_CONSTRAINT_WEIGHTS.values())
        assert abs(total - 1.0) < 0.01

    def test_load_config_returns_config(self):
        """Test load_config returns a Config instance."""
        config = load_config()
        assert isinstance(config, Config)

    def test_config_default_values(self):
        """Test Config dataclass has expected defaults."""
        config = load_config()
        assert config.model_name == "claude-sonnet-4-6-20250514"
        assert config.api_provider == "anthropic"
        assert config.log_level == "INFO"
        assert config.default_weights == DEFAULT_CONSTRAINT_WEIGHTS

    def test_get_api_key_anthropic(self):
        """Test get_api_key returns anthropic key when provider is anthropic."""
        config = Config(anthropic_api_key="test-key", api_provider="anthropic")
        assert get_api_key(config) == "test-key"

    def test_get_api_key_openai(self):
        """Test get_api_key returns openai key when provider is openai."""
        config = Config(openai_api_key="openai-key", api_provider="openai")
        assert get_api_key(config) == "openai-key"

    def test_get_api_key_none(self):
        """Test get_api_key returns None when no key configured."""
        config = Config(api_provider="anthropic")
        assert get_api_key(config) is None

    def test_config_rate_limit_defaults(self):
        """Test rate limiting configuration defaults."""
        config = load_config()
        assert config.enable_rate_limit is True
        assert config.rate_limit_per_minute == 60
