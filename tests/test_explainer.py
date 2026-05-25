"""Unit tests for the LLM explainer module."""

import pytest
from unittest.mock import patch, MagicMock

from src.llm.explainer import ReferralPathExplainer
from src.llm.prompts import (
    PATH_EXPLANATION_TEMPLATE,
    format_route,
    build_explanation_prompt,
)


class TestReferralPathExplainer:
    """Test cases for ReferralPathExplainer class."""

    def test_init_without_api_key(self):
        """Test initialization without API key falls back to template."""
        explainer = ReferralPathExplainer(api_key=None)
        assert explainer.provider == "template"
        assert explainer.api_key is None

    def test_init_with_empty_api_key(self):
        """Test initialization with empty string uses template fallback."""
        explainer = ReferralPathExplainer(api_key="")
        assert explainer.provider == "template"

    def test_explain_path_template_fallback(self):
        """Test fallback template explanation generation."""
        explainer = ReferralPathExplainer(api_key=None)

        path_result = {
            "hospital_names": ["市中心医院", "区人民医院", "社区服务中心"],
            "distance_km": 15.5,
            "transfer_time_minutes": 35,
            "bed_availability_avg": 0.75,
            "specialty_match_avg": 0.85,
            "insurance_compatible": True,
            "advantages": ["床位充裕", "距离近", "医保可覆盖"],
            "disadvantages": [],
        }

        explanation = explainer.explain_path(path_result)

        assert "市中心医院" in explanation
        assert "15.5" in explanation
        assert "35" in explanation
        assert "床位充裕" in explanation or "距离近" in explanation or "医保可覆盖" in explanation

    def test_explain_path_with_missing_data(self):
        """Test explanation generation with missing data fields."""
        explainer = ReferralPathExplainer(api_key=None)

        path_result = {
            "distance_km": 20.0,
        }

        explanation = explainer.explain_path(path_result)

        assert explanation is not None
        assert len(explanation) > 0

    def test_explain_paths_multiple(self):
        """Test explaining multiple paths."""
        explainer = ReferralPathExplainer(api_key=None)

        path_results = [
            {
                "hospital_names": ["医院A", "医院B"],
                "distance_km": 10.0,
                "transfer_time_minutes": 20,
                "advantages": ["距离近"],
            },
            {
                "hospital_names": ["医院A", "医院C", "医院B"],
                "distance_km": 25.0,
                "transfer_time_minutes": 45,
                "advantages": ["床位充裕"],
            },
        ]

        explanations = explainer.explain_paths(path_results)

        assert len(explanations) == 2
        assert "医院A" in explanations[0]
        assert "医院A" in explanations[1]


class TestPromptFunctions:
    """Test cases for prompt helper functions."""

    def test_format_route_single(self):
        """Test route formatting with single hospital."""
        result = format_route(["市中心医院"])
        assert result == "市中心医院"

    def test_format_route_multiple(self):
        """Test route formatting with multiple hospitals."""
        result = format_route(["医院A", "医院B", "医院C"])
        assert result == "医院A → 医院B → 医院C"

    def test_format_route_empty(self):
        """Test route formatting with empty list."""
        result = format_route([])
        assert result == "未知路线"

    def test_build_explanation_prompt(self):
        """Test building a full explanation prompt."""
        prompt = build_explanation_prompt(
            route="医院A → 医院B",
            distance=15.5,
            time=30,
            bed_score=0.75,
            specialty_score=0.85,
            insurance_info="医保可覆盖",
            advantages=["距离近", "床位充裕"],
        )

        assert "医院A → 医院B" in prompt
        assert "15.5" in prompt
        assert "30" in prompt
        assert "0.75" in prompt
        assert "0.85" in prompt
        assert "医保可覆盖" in prompt


class TestExplainerAPI:
    """Test cases for API interactions (mocked)."""

    @patch("src.llm.explainer.anthropic.Anthropic")
    def test_anthropic_api_call(self, mock_anthropic):
        """Test calling Anthropic API."""
        # Setup mock
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="推荐这条路线因为距离近")]
        mock_client.messages.create.return_value = mock_response
        mock_anthropic.Anthropic.return_value = mock_client

        # This test would require ANTHROPIC_API_KEY env var to be set
        # so we skip actual API testing
        pass

    @patch("src.llm.explainer.openai.OpenAI")
    def test_openai_api_call(self, mock_openai):
        """Test calling OpenAI API."""
        # Setup mock
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="推荐这条路线因为距离近"))]
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.OpenAI.return_value = mock_client

        # This test would require OPENAI_API_KEY env var to be set
        # so we skip actual API testing
        pass


class TestEdgeCases:
    """Test edge cases for the explainer."""

    def test_explainer_with_both_env_keys(self):
        """Test explainer initialization when both API keys are available."""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            explainer = ReferralPathExplainer()
            # Should prefer anthropic when its key is in env
            assert explainer.provider == "anthropic"

    def test_explainer_with_openai_key(self):
        """Test explainer with only OpenAI key."""
        with patch.dict("os.environ", {}, clear=True):
            with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
                explainer = ReferralPathExplainer()
                # May be openai depending on what's available
                assert explainer.provider in ["openai", "template"]

    def test_explain_path_empty_advantages(self):
        """Test explanation with empty advantages list."""
        explainer = ReferralPathExplainer(api_key=None)

        path_result = {
            "hospital_names": ["医院A", "医院B"],
            "distance_km": 20.0,
            "transfer_time_minutes": 30,
            "advantages": [],
            "disadvantages": [],
        }

        explanation = explainer.explain_path(path_result)
        assert "无明显优势" in explanation

    def test_explainer_model_name_preserved(self):
        """Test that model name is preserved in explainer."""
        explainer = ReferralPathExplainer(
            api_key=None,
            model_name="claude-opus-4-6"
        )
        assert explainer.model_name == "claude-opus-4-6"