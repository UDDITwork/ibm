"""Agent prompts."""
from .writer_prompts import WRITER_SYSTEM_PROMPT, SECTION_PROMPTS
from .reviewer_prompts import REVIEWER_SYSTEM_PROMPT, REVIEW_RULES

__all__ = [
    "WRITER_SYSTEM_PROMPT",
    "SECTION_PROMPTS",
    "REVIEWER_SYSTEM_PROMPT",
    "REVIEW_RULES",
]
