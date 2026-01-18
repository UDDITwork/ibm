"""Writer agent for generating patent sections."""
from typing import Dict, Any, Optional
from .base import BaseAgent
from .prompts.writer_prompts import WRITER_SYSTEM_PROMPT, SECTION_PROMPTS


class WriterAgent(BaseAgent):
    """Agent for generating patent section content."""

    def __init__(self):
        """Initialize the writer agent."""
        super().__init__()
        self.system_prompt = WRITER_SYSTEM_PROMPT

    async def generate_section(
        self,
        section_type: str,
        context: Dict[str, Any],
        custom_instructions: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a patent section.

        Args:
            section_type: Type of section to generate
            context: Context data including invention info and documents
            custom_instructions: Optional additional instructions

        Returns:
            Generated section data as dictionary
        """
        if section_type not in SECTION_PROMPTS:
            raise ValueError(f"Unknown section type: {section_type}")

        # Get section-specific prompt template
        prompt_template = SECTION_PROMPTS[section_type]

        # Format prompt with context
        user_prompt = self._format_prompt(prompt_template, context)

        # Add custom instructions if provided
        if custom_instructions:
            user_prompt += f"\n\nAdditional Instructions:\n{custom_instructions}"

        # Generate content
        try:
            result = await self.generate_json(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                max_tokens=4096,
                temperature=0.7,
            )

            # Validate required fields
            required_fields = ["section_type", "content", "word_count", "paragraph_count"]
            for field in required_fields:
                if field not in result:
                    result[field] = self._compute_field(field, result.get("content", ""))

            return result

        except Exception as e:
            # Return error structure
            return {
                "section_type": section_type,
                "content": "",
                "word_count": 0,
                "paragraph_count": 0,
                "max_sentence_length": 0,
                "confidence_score": 0.0,
                "notes": [f"Generation failed: {str(e)}"],
                "error": str(e),
            }

    async def regenerate_section(
        self,
        section_type: str,
        previous_content: str,
        review_feedback: list,
        context: Dict[str, Any],
        custom_instructions: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Regenerate a section based on review feedback.

        Args:
            section_type: Type of section to regenerate
            previous_content: Previously generated content
            review_feedback: List of review violations
            context: Context data
            custom_instructions: Optional additional instructions

        Returns:
            Regenerated section data
        """
        if section_type not in SECTION_PROMPTS:
            raise ValueError(f"Unknown section type: {section_type}")

        # Get section-specific prompt template
        prompt_template = SECTION_PROMPTS[section_type]

        # Format prompt with context
        user_prompt = self._format_prompt(prompt_template, context)

        # Add feedback for regeneration
        feedback_text = self._format_feedback(review_feedback)
        user_prompt += f"""

## REGENERATION REQUIRED

The previous version had the following issues that MUST be fixed:

{feedback_text}

Previous content (DO NOT repeat these issues):
{previous_content}

Generate a corrected version that addresses ALL the issues above.
"""

        if custom_instructions:
            user_prompt += f"\n\nAdditional Instructions:\n{custom_instructions}"

        # Generate corrected content
        try:
            result = await self.generate_json(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                max_tokens=4096,
                temperature=0.5,  # Lower temperature for corrections
            )

            # Validate required fields
            required_fields = ["section_type", "content", "word_count", "paragraph_count"]
            for field in required_fields:
                if field not in result:
                    result[field] = self._compute_field(field, result.get("content", ""))

            return result

        except Exception as e:
            return {
                "section_type": section_type,
                "content": "",
                "word_count": 0,
                "paragraph_count": 0,
                "max_sentence_length": 0,
                "confidence_score": 0.0,
                "notes": [f"Regeneration failed: {str(e)}"],
                "error": str(e),
            }

    def _format_prompt(self, template: str, context: Dict[str, Any]) -> str:
        """Format prompt template with context data."""
        # Default values for missing context
        defaults = {
            "invention_title": "Computer-Implemented Method",
            "technology_domain": "Computer Systems",
            "idf_content": "No IDF content provided.",
            "independent_claim": "No independent claim provided.",
            "dependent_claims": "No dependent claims provided.",
            "technical_problems": "No technical problems provided.",
            "figure_count": "1",
            "figure_descriptions": "Figure 1: System overview",
        }

        # Merge context with defaults
        format_data = {**defaults, **context}

        # Format template
        try:
            return template.format(**format_data)
        except KeyError as e:
            # Return template with missing key noted
            return template + f"\n\n[Missing context key: {e}]"

    def _format_feedback(self, violations: list) -> str:
        """Format review violations as feedback text."""
        if not violations:
            return "No specific violations noted."

        feedback_parts = []
        for i, v in enumerate(violations, 1):
            if isinstance(v, dict):
                rule = v.get("rule_name", "Unknown rule")
                text = v.get("violation_text", "")
                suggestion = v.get("suggestion", "")

                feedback = f"{i}. **{rule}**"
                if text:
                    feedback += f"\n   Problematic text: \"{text}\""
                if suggestion:
                    feedback += f"\n   Suggestion: {suggestion}"

                feedback_parts.append(feedback)
            else:
                feedback_parts.append(f"{i}. {v}")

        return "\n".join(feedback_parts)

    def _compute_field(self, field: str, content: str) -> Any:
        """Compute missing field value from content."""
        if field == "word_count":
            return self.count_words(content)
        elif field == "paragraph_count":
            return self.count_paragraphs(content)
        elif field == "max_sentence_length":
            sentences = self.count_sentences(content)
            if sentences:
                return max(self.count_words(s) for s in sentences)
            return 0
        elif field == "section_type":
            return "unknown"
        return None
