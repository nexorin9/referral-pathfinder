"""LLM-based path explanation generator for referral recommendations."""

import os

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

from .prompts import (
    PATH_EXPLANATION_TEMPLATE,
    SYSTEM_PROMPT,
    build_explanation_prompt,
    format_route,
)


class ReferralPathExplainer:
    """Generates natural language explanations for referral paths using LLM.

    Supports both Anthropic and OpenAI APIs with automatic fallback to
    template-based explanation when API key is not available or call fails.

    Attributes:
        api_key: API key for the LLM service.
        model_name: Name of the LLM model to use.
        provider: LLM provider ('anthropic', 'openai', or 'template').
    """

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "claude-sonnet-4-6-20250514",
    ):
        """Initialize the explainer.

        Args:
            api_key: API key for LLM service. If None, uses template fallback.
            model_name: Name of the model to use (default: claude-sonnet-4-6-20250514).
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.model_name = model_name

        # Determine provider based on available API keys and packages
        if self.api_key:
            if "ANTHROPIC_API_KEY" in os.environ or (
                not HAS_OPENAI and HAS_ANTHROPIC
            ):
                self.provider = "anthropic"
            elif "OPENAI_API_KEY" in os.environ or HAS_OPENAI:
                self.provider = "openai"
            else:
                self.provider = "template"
        else:
            self.provider = "template"

        self._client = None

    def _get_client(self):
        """Get or create the LLM client.

        Returns:
            The API client instance.
        """
        if self._client is None:
            if self.provider == "anthropic":
                self._client = anthropic.Anthropic(api_key=self.api_key)
            elif self.provider == "openai":
                self._client = openai.OpenAI(api_key=self.api_key)
        return self._client

    def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic API for explanation.

        Args:
            prompt: The formatted prompt string.

        Returns:
            LLM response text.
        """
        client = self._get_client()
        response = client.messages.create(
            model=self.model_name,
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": prompt}
            ],
        )
        return response.content[0].text

    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API for explanation.

        Args:
            prompt: The formatted prompt string.

        Returns:
            LLM response text.
        """
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model_name,
            max_tokens=300,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        return response.choices[0].message.content

    def _generate_template_fallback(
        self,
        path_result: dict,
    ) -> str:
        """Generate explanation using template when no API is available.

        Args:
            path_result: Path result dictionary.

        Returns:
            Template-filled explanation string.
        """
        hospital_names = path_result.get("hospital_names", [])
        route = format_route(hospital_names) if hospital_names else "未知路线"
        distance = path_result.get("distance_km", 0.0)
        time = path_result.get("transfer_time_minutes", 0)
        advantages = path_result.get("advantages", [])
        advantages_text = "；".join(advantages) if advantages else "无明显优势"

        return PATH_EXPLANATION_TEMPLATE.format(
            route=route,
            distance=f"{distance:.1f}",
            time=f"{time:.0f}",
            advantages=advantages_text,
        )

    def explain_path(self, path_result: dict) -> str:
        """Generate explanation for a single path result.

        Args:
            path_result: Dictionary containing path information:
                - hospital_names: List of hospital names in the path
                - distance_km: Total distance in km
                - transfer_time_minutes: Total transfer time in minutes
                - bed_availability_avg: Average bed availability score
                - specialty_match_avg: Average specialty match score
                - insurance_compatible: Boolean flag
                - advantages: List of advantage strings
                - disadvantages: List of disadvantage strings

        Returns:
            Natural language explanation string.
        """
        # Build explanation data
        route = format_route(path_result.get("hospital_names", []))
        distance = path_result.get("distance_km", 0.0)
        time = path_result.get("transfer_time_minutes", 0)
        advantages = path_result.get("advantages", [])
        advantages_text = "；".join(advantages) if advantages else "无明显优势"

        # Check if we should use template fallback
        if self.provider == "template" or not self.api_key:
            return self._generate_template_fallback(path_result)

        # Build the prompt
        prompt = build_explanation_prompt(
            route=route,
            distance=distance,
            time=time,
            bed_score=path_result.get("bed_availability_avg", 0.5),
            specialty_score=path_result.get("specialty_match_avg", 0.5),
            insurance_info="医保可覆盖" if path_result.get("insurance_compatible", True) else "存在医保不可覆盖段",
            advantages=advantages,
        )

        # Call the appropriate API
        try:
            if self.provider == "anthropic":
                return self._call_anthropic(prompt)
            elif self.provider == "openai":
                return self._call_openai(prompt)
            else:
                return self._generate_template_fallback(path_result)
        except Exception:
            # Fallback on any API error
            return self._generate_template_fallback(path_result)

    def explain_paths(self, path_results: list[dict]) -> list[str]:
        """Generate explanations for multiple paths.

        Args:
            path_results: List of path result dictionaries.

        Returns:
            List of explanation strings.
        """
        return [self.explain_path(path_result) for path_result in path_results]
