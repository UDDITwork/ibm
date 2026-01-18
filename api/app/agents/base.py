"""Base agent class for AI agents."""
import json
from typing import Optional, Dict, Any
from anthropic import Anthropic
from ..config import get_settings

settings = get_settings()


class BaseAgent:
    """Base class for AI agents using Anthropic Claude."""

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        """Initialize the agent with Anthropic client."""
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.model = model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """
        Generate a response from the AI model.

        Args:
            system_prompt: System instructions for the model
            user_prompt: User message/prompt
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )

            return response.content[0].text
        except Exception as e:
            raise RuntimeError(f"Agent generation failed: {e}")

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        """
        Generate a JSON response from the AI model.

        Args:
            system_prompt: System instructions for the model
            user_prompt: User message/prompt
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (lower for structured output)

        Returns:
            Parsed JSON response
        """
        # Add JSON instruction to system prompt
        json_system = system_prompt + "\n\nYou MUST respond with valid JSON only. No additional text."

        response = await self.generate(
            system_prompt=json_system,
            user_prompt=user_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        # Parse JSON from response
        try:
            # Try to find JSON in the response
            response = response.strip()

            # Handle markdown code blocks
            if response.startswith("```json"):
                response = response[7:]
            elif response.startswith("```"):
                response = response[3:]

            if response.endswith("```"):
                response = response[:-3]

            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response: {e}\nResponse: {response}")

    def count_words(self, text: str) -> int:
        """Count words in text."""
        return len(text.split())

    def count_sentences(self, text: str) -> list:
        """Split text into sentences and return list."""
        import re
        # Split on sentence boundaries
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def count_paragraphs(self, text: str) -> int:
        """Count paragraphs in text."""
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        return len(paragraphs)
