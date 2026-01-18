"""Reviewer agent for checking patent section compliance."""
import re
from typing import Dict, Any, List, Optional
from .base import BaseAgent
from .prompts.reviewer_prompts import (
    REVIEWER_SYSTEM_PROMPT,
    REVIEW_RULES,
    SECTION_REVIEW_PROMPTS,
    WORD_ALTERNATIVES,
    get_section_review_prompt,
)


class ReviewerAgent(BaseAgent):
    """Agent for reviewing patent section compliance."""

    def __init__(self):
        """Initialize the reviewer agent."""
        super().__init__()
        self.system_prompt = REVIEWER_SYSTEM_PROMPT

    async def review_section(
        self,
        section_type: str,
        content: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Review a patent section for compliance.

        Args:
            section_type: Type of section being reviewed
            content: Content to review
            context: Optional context including invention_title, independent_claim, etc.

        Returns:
            Review results as dictionary
        """
        context = context or {}

        # First, do rule-based checking
        rule_violations = self._check_rules(section_type, content, context)

        # Then, use AI for additional context-aware checking (if needed)
        ai_violations = await self._ai_review(section_type, content, context)

        # Merge violations
        all_violations = rule_violations + ai_violations

        # Calculate metrics
        total_rules = self._count_applicable_rules(section_type)
        rules_failed = len(all_violations)
        rules_passed = max(0, total_rules - rules_failed)

        # Determine overall status
        critical_violations = [v for v in all_violations if v.get("severity") == "critical"]
        major_violations = [v for v in all_violations if v.get("severity") == "major"]

        if critical_violations:
            overall_status = "failed"
        elif major_violations:
            overall_status = "warning"
        else:
            overall_status = "passed"

        # Calculate compliance score
        compliance_score = max(
            0,
            100 - (len(critical_violations) * 20) - (len(major_violations) * 10) - (len(all_violations) * 2)
        )

        return {
            "section_type": section_type,
            "overall_status": overall_status,
            "compliance_score": compliance_score,
            "total_rules_checked": total_rules,
            "rules_passed": rules_passed,
            "rules_failed": rules_failed,
            "violations": all_violations,
            "summary": self._generate_summary(overall_status, all_violations),
        }

    def _count_applicable_rules(self, section_type: str) -> int:
        """Count the number of rules applicable to this section type."""
        count = 0

        # Sentence length
        if section_type in REVIEW_RULES["sentence_length"]["applies_to"]:
            count += 1

        # Banned words global
        if section_type in REVIEW_RULES["banned_words_global"]["applies_to"]:
            count += 1

        # Banned words background
        if section_type in REVIEW_RULES.get("banned_words_background", {}).get("applies_to", []):
            count += 1

        # Banned words technical problems
        if section_type in REVIEW_RULES.get("banned_words_technical_problems", {}).get("applies_to", []):
            count += 1

        # Pronouns
        if section_type in REVIEW_RULES["banned_pronouns"]["applies_to"]:
            count += 1

        # Paragraph limits
        if section_type in REVIEW_RULES["paragraph_limits"]:
            count += 1

        # Structure rules
        if section_type in REVIEW_RULES.get("structure_rules", {}):
            count += 1

        # Required 101 phrases
        if section_type in REVIEW_RULES.get("required_101_phrases", {}).get("applies_to", []):
            count += 1

        # Required phrases
        if section_type in REVIEW_RULES.get("required_phrases", {}):
            count += 1

        # Forbidden phrases
        if section_type in REVIEW_RULES.get("forbidden_phrases", {}):
            count += 1

        # Word count limits
        if section_type in REVIEW_RULES.get("word_count_limits", {}):
            count += 1

        return max(count, 5)  # Minimum 5 rules

    def _check_rules(
        self,
        section_type: str,
        content: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform rule-based compliance checking."""
        violations = []

        # Check sentence length (MOST IMPORTANT - 30 word limit)
        violations.extend(self._check_sentence_length(section_type, content))

        # Check banned words (global)
        violations.extend(self._check_banned_words_global(section_type, content))

        # Check section-specific banned words
        violations.extend(self._check_banned_words_section(section_type, content))

        # Check pronouns
        violations.extend(self._check_pronouns(section_type, content))

        # Check paragraph count
        violations.extend(self._check_paragraph_count(section_type, content))

        # Check structure rules
        violations.extend(self._check_structure_rules(section_type, content))

        # Check forbidden phrases
        violations.extend(self._check_forbidden_phrases(section_type, content))

        # Check required phrases
        violations.extend(self._check_required_phrases(section_type, content))

        # Check 101 eligibility phrases (for technical_advantages)
        violations.extend(self._check_101_phrases(section_type, content))

        # Check word count limits (for abstract)
        violations.extend(self._check_word_count(section_type, content))

        # Section-specific checks
        if section_type == "background":
            violations.extend(self._check_background_specific(content, context))

        return violations

    def _check_sentence_length(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check if any sentence exceeds 30 words."""
        violations = []
        rule = REVIEW_RULES["sentence_length"]

        if section_type not in rule["applies_to"]:
            return violations

        # Split content into paragraphs and sentences
        paragraphs = content.split('\n\n')

        for para_idx, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                continue

            # Find paragraph number if present
            para_match = re.match(r'\[(\d+)\]', paragraph)
            para_num = f"[{para_match.group(1)}]" if para_match else f"Paragraph {para_idx + 1}"

            # Split into sentences (handle multiple punctuation marks)
            sentences = re.split(r'(?<=[.!?])\s+', paragraph)

            for sent_idx, sentence in enumerate(sentences):
                # Clean the sentence
                sentence = sentence.strip()
                if not sentence:
                    continue

                # Count words
                words = sentence.split()
                word_count = len(words)

                if word_count > rule["max_words"]:
                    violations.append({
                        "rule_category": "sentence_length",
                        "rule_name": f"Sentence exceeds {rule['max_words']} words",
                        "severity": rule["severity"],
                        "location": {
                            "paragraph": para_num,
                            "sentence_index": sent_idx,
                            "text_excerpt": sentence[:100] + "..." if len(sentence) > 100 else sentence
                        },
                        "violation_text": sentence,
                        "explanation": f"Sentence has {word_count} words, exceeds maximum of {rule['max_words']}",
                        "suggestion": "Split this sentence into multiple shorter sentences, each 30 words or fewer"
                    })

        return violations

    def _check_banned_words_global(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for globally banned words."""
        violations = []
        rule = REVIEW_RULES["banned_words_global"]

        if section_type not in rule["applies_to"]:
            return violations

        content_lower = content.lower()

        for word in rule["words"]:
            if self._word_exists(word, content_lower):
                violations.append({
                    "rule_category": "banned_words",
                    "rule_name": f"Globally banned word: '{word}'",
                    "severity": rule["severity"],
                    "location": self._find_word_location(word, content),
                    "violation_text": word,
                    "explanation": f"The word '{word}' is banned in all patent sections",
                    "suggestion": self._get_word_alternative(word)
                })

        return violations

    def _check_banned_words_section(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for section-specific banned words."""
        violations = []
        content_lower = content.lower()

        # Background-specific banned words
        if section_type == "background":
            rule = REVIEW_RULES.get("banned_words_background", {})
            if rule:
                for word in rule.get("words", []):
                    if self._word_exists(word, content_lower):
                        violations.append({
                            "rule_category": "banned_words",
                            "rule_name": f"Banned in Background: '{word}'",
                            "severity": rule.get("severity", "critical"),
                            "location": self._find_word_location(word, content),
                            "violation_text": word,
                            "explanation": f"The word '{word}' is banned in Background section",
                            "suggestion": self._get_word_alternative(word)
                        })

        # Technical Problems-specific banned words
        if section_type == "technical_problems":
            rule = REVIEW_RULES.get("banned_words_technical_problems", {})
            if rule:
                for word in rule.get("words", []):
                    if self._word_exists(word, content_lower):
                        violations.append({
                            "rule_category": "banned_words",
                            "rule_name": f"Banned in Technical Problems: '{word}'",
                            "severity": rule.get("severity", "critical"),
                            "location": self._find_word_location(word, content),
                            "violation_text": word,
                            "explanation": f"The word '{word}' is banned in Technical Problems (allowed in Technical Advantages)",
                            "suggestion": self._get_word_alternative(word)
                        })

        return violations

    def _check_pronouns(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for banned pronouns."""
        violations = []
        rule = REVIEW_RULES["banned_pronouns"]

        if section_type not in rule["applies_to"]:
            return violations

        content_lower = content.lower()

        for pronoun in rule["words"]:
            # Use word boundary matching to avoid false positives
            # e.g., "it" in "commit" should not be flagged
            pattern = r'\b' + re.escape(pronoun) + r'\b'
            matches = list(re.finditer(pattern, content_lower))

            for match in matches:
                # Get context around the match
                start = max(0, match.start() - 30)
                end = min(len(content), match.end() + 30)
                context_text = content[start:end]

                violations.append({
                    "rule_category": "pronouns",
                    "rule_name": f"Banned pronoun: '{pronoun}'",
                    "severity": rule["severity"],
                    "location": {
                        "start": match.start(),
                        "end": match.end(),
                        "text_excerpt": context_text
                    },
                    "violation_text": pronoun,
                    "explanation": "Pronouns are not allowed in patent sections. Use specific nouns.",
                    "suggestion": self._get_word_alternative(pronoun)
                })

        return violations

    def _check_paragraph_count(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check paragraph count limits."""
        violations = []
        limits = REVIEW_RULES["paragraph_limits"].get(section_type)

        if not limits:
            return violations

        # Count paragraphs (non-empty blocks separated by double newlines)
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        count = len(paragraphs)

        if count < limits["min"]:
            violations.append({
                "rule_category": "structure",
                "rule_name": "Insufficient paragraphs",
                "severity": "critical" if limits["min"] == limits["max"] else "major",
                "location": {"paragraph": "entire section"},
                "violation_text": f"{count} paragraphs found",
                "explanation": limits["description"],
                "suggestion": f"Add {limits['min'] - count} more paragraph(s). {limits['description']}"
            })
        elif count > limits["max"]:
            violations.append({
                "rule_category": "structure",
                "rule_name": "Too many paragraphs",
                "severity": "critical" if limits["min"] == limits["max"] else "major",
                "location": {"paragraph": "entire section"},
                "violation_text": f"{count} paragraphs found",
                "explanation": limits["description"],
                "suggestion": f"Remove {count - limits['max']} paragraph(s). {limits['description']}"
            })

        return violations

    def _check_structure_rules(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check section structure rules."""
        violations = []
        rules = REVIEW_RULES.get("structure_rules", {}).get(section_type)

        if not rules:
            return violations

        content_lower = content.lower()
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

        # Check first paragraph must start with
        if "first_paragraph_must_start_with" in rules and paragraphs:
            first_para = paragraphs[0]
            # Remove paragraph number like [0001]
            first_para_text = re.sub(r'^\[\d+\]\s*', '', first_para)

            matches = any(
                first_para_text.lower().startswith(phrase.lower())
                for phrase in rules["first_paragraph_must_start_with"]
            )

            if not matches:
                violations.append({
                    "rule_category": "structure",
                    "rule_name": "First paragraph opening",
                    "severity": "major",
                    "location": {"paragraph": "[0001]"},
                    "violation_text": first_para_text[:50] + "...",
                    "explanation": f"First paragraph must start with: {rules['first_paragraph_must_start_with']}",
                    "suggestion": f"Start the first paragraph with '{rules['first_paragraph_must_start_with'][0]}'"
                })

        # Check first paragraph must end with (for Technical Problems)
        if "first_paragraph_must_end_with" in rules and paragraphs:
            first_para = paragraphs[0].strip()

            matches = any(
                first_para.endswith(phrase)
                for phrase in rules["first_paragraph_must_end_with"]
            )

            if not matches:
                violations.append({
                    "rule_category": "structure",
                    "rule_name": "First paragraph ending",
                    "severity": "major",
                    "location": {"paragraph": "first paragraph"},
                    "violation_text": first_para[-50:],
                    "explanation": f"First paragraph must end with: {rules['first_paragraph_must_end_with']}",
                    "suggestion": f"End the first paragraph with '{rules['first_paragraph_must_end_with'][0]}'"
                })

        # Check must contain word
        if "must_contain_word" in rules:
            for word in rules["must_contain_word"]:
                if not self._word_exists(word, content_lower):
                    violations.append({
                        "rule_category": "structure",
                        "rule_name": f"Missing required word: '{word}'",
                        "severity": "major",
                        "location": {"paragraph": "entire section"},
                        "violation_text": f"Word '{word}' not found",
                        "explanation": f"The word '{word}' must appear in this section",
                        "suggestion": f"Include the word '{word}' naturally in the content"
                    })

        # Check must not contain
        if "must_not_contain" in rules:
            for phrase in rules["must_not_contain"]:
                if phrase.lower() in content_lower:
                    violations.append({
                        "rule_category": "structure",
                        "rule_name": f"Forbidden content: '{phrase}'",
                        "severity": "critical",
                        "location": self._find_word_location(phrase, content),
                        "violation_text": phrase,
                        "explanation": f"This section must NOT contain '{phrase}'",
                        "suggestion": f"Remove or rephrase to avoid '{phrase}'"
                    })

        return violations

    def _check_forbidden_phrases(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for forbidden phrases."""
        violations = []
        forbidden = REVIEW_RULES.get("forbidden_phrases", {}).get(section_type)

        if not forbidden:
            return violations

        content_lower = content.lower()

        for phrase in forbidden.get("phrases", []):
            if phrase.lower() in content_lower:
                violations.append({
                    "rule_category": "forbidden_phrase",
                    "rule_name": f"Forbidden phrase: '{phrase}'",
                    "severity": forbidden.get("severity", "critical"),
                    "location": self._find_word_location(phrase, content),
                    "violation_text": phrase,
                    "explanation": forbidden.get("description", f"The phrase '{phrase}' is not allowed"),
                    "suggestion": "Remove or rephrase to avoid hinting at the solution"
                })

        return violations

    def _check_required_phrases(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for required phrases."""
        violations = []
        required = REVIEW_RULES.get("required_phrases", {}).get(section_type)

        if not required:
            return violations

        content_lower = content.lower()

        for phrase in required.get("phrases", []):
            min_count = required.get("min_occurrences", {}).get(phrase, 1)
            actual_count = content_lower.count(phrase.lower())

            if actual_count < min_count:
                violations.append({
                    "rule_category": "required_phrase",
                    "rule_name": f"Missing required phrase: '{phrase}'",
                    "severity": "major",
                    "location": {"paragraph": "entire section"},
                    "violation_text": f"Found {actual_count} times, need {min_count}",
                    "explanation": required.get("description", f"Phrase '{phrase}' should appear at least {min_count} time(s)"),
                    "suggestion": f"Add '{phrase}' to the content ({min_count - actual_count} more time(s))"
                })

        return violations

    def _check_101_phrases(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check for 101 eligibility phrases in Technical Advantages."""
        violations = []
        rule = REVIEW_RULES.get("required_101_phrases", {})

        if section_type not in rule.get("applies_to", []):
            return violations

        content_lower = content.lower()
        phrases_found = 0

        for phrase in rule.get("phrases", []):
            if phrase.lower() in content_lower:
                phrases_found += 1

        min_required = rule.get("minimum_required", 3)

        if phrases_found < min_required:
            violations.append({
                "rule_category": "101_eligibility",
                "rule_name": "Insufficient 101 eligibility phrases",
                "severity": rule.get("severity", "major"),
                "location": {"paragraph": "entire section"},
                "violation_text": f"Found {phrases_found} of {min_required} required phrases",
                "explanation": rule.get("description", f"Must include at least {min_required} of the 101 eligibility phrases"),
                "suggestion": f"Add {min_required - phrases_found} more of these phrases: {', '.join(rule.get('phrases', []))}"
            })

        return violations

    def _check_word_count(self, section_type: str, content: str) -> List[Dict[str, Any]]:
        """Check word count limits (e.g., for Abstract)."""
        violations = []
        limits = REVIEW_RULES.get("word_count_limits", {}).get(section_type)

        if not limits:
            return violations

        word_count = len(content.split())

        if "max" in limits and word_count > limits["max"]:
            violations.append({
                "rule_category": "word_count",
                "rule_name": "Exceeds word limit",
                "severity": "critical",
                "location": {"paragraph": "entire section"},
                "violation_text": f"{word_count} words",
                "explanation": limits.get("description", f"Maximum {limits['max']} words allowed"),
                "suggestion": f"Reduce by {word_count - limits['max']} words"
            })

        return violations

    def _check_background_specific(
        self,
        content: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Background-specific checks including title word avoidance."""
        violations = []
        content_lower = content.lower()

        # Check if "environment" word is present
        if not self._word_exists("environment", content_lower):
            if not self._word_exists("environments", content_lower):
                violations.append({
                    "rule_category": "structure",
                    "rule_name": "Missing required word: 'environment'",
                    "severity": "major",
                    "location": {"paragraph": "entire section"},
                    "violation_text": "Word 'environment' not found",
                    "explanation": "Background must contain the word 'environment' or 'environments'",
                    "suggestion": "Add a phrase like 'distributed computing environments' or 'enterprise environments'"
                })

        # Check for title words in content (if title provided)
        invention_title = context.get("invention_title", "")
        if invention_title:
            # Extract significant words from title (skip common words)
            stop_words = {"a", "an", "the", "of", "to", "and", "or", "for", "in", "on", "by", "with", "from"}
            title_words = [
                word.lower() for word in re.findall(r'\b\w+\b', invention_title)
                if word.lower() not in stop_words and len(word) > 2
            ]

            for word in title_words:
                if self._word_exists(word, content_lower):
                    violations.append({
                        "rule_category": "title_word_leak",
                        "rule_name": f"Title word found in Background: '{word}'",
                        "severity": "critical",
                        "location": self._find_word_location(word, content),
                        "violation_text": word,
                        "explanation": f"The word '{word}' is from the invention title and must NOT appear in Background",
                        "suggestion": f"Remove or replace '{word}' with a more generic term"
                    })

        return violations

    async def _ai_review(
        self,
        section_type: str,
        content: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Use AI for additional context-aware review."""
        # For now, return empty list
        # This can be expanded to use LLM for semantic checking
        # e.g., checking if Background reveals invention concepts
        return []

    def _word_exists(self, word: str, content: str) -> bool:
        """Check if word exists as a whole word in content."""
        pattern = r'\b' + re.escape(word) + r'\b'
        return bool(re.search(pattern, content, re.IGNORECASE))

    def _find_word_location(self, word: str, content: str) -> Dict[str, Any]:
        """Find location of word in content."""
        pattern = r'\b' + re.escape(word) + r'\b'
        match = re.search(pattern, content, re.IGNORECASE)

        if match:
            start = max(0, match.start() - 30)
            end = min(len(content), match.end() + 30)
            return {
                "start": match.start(),
                "end": match.end(),
                "text_excerpt": content[start:end]
            }

        return {"text_excerpt": "Location not found"}

    def _get_word_alternative(self, word: str) -> str:
        """Get suggested alternative for banned word."""
        return WORD_ALTERNATIVES.get(word.lower(), f"[find alternative for '{word}']")

    def _generate_summary(self, status: str, violations: List[Dict]) -> str:
        """Generate a summary of the review."""
        if status == "passed":
            return "All compliance checks passed."

        critical = len([v for v in violations if v.get("severity") == "critical"])
        major = len([v for v in violations if v.get("severity") == "major"])
        minor = len([v for v in violations if v.get("severity") == "minor"])

        parts = []
        if critical:
            parts.append(f"{critical} critical")
        if major:
            parts.append(f"{major} major")
        if minor:
            parts.append(f"{minor} minor")

        return f"Review found {', '.join(parts)} violation(s). Please address critical and major issues."
