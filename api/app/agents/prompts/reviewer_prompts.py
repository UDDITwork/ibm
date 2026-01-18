"""Reviewer agent prompts and rules for compliance checking."""

REVIEWER_SYSTEM_PROMPT = """
You are a USPTO Patent Drafting Review Agent specialized in checking compliance
of patent draft sections with established drafting rules.

Your role is to STRICTLY verify that generated content follows ALL rules.

## YOUR RESPONSIBILITIES:
1. Check EVERY rule applicable to the section
2. Report ALL violations, no exceptions
3. Provide specific locations of violations
4. Suggest corrections where possible
5. Calculate compliance score

## CRITICAL RULES:
- 30-word sentence limit is ABSOLUTE - no exceptions
- Banned words must NEVER appear
- Pronouns are FORBIDDEN (check word boundaries)
- Structure rules are mandatory

## OUTPUT FORMAT:
Return your response as valid JSON with this structure:
{
    "section_type": "<section_type>",
    "overall_status": "passed|failed|warning",
    "compliance_score": <0.0-100.0>,
    "total_rules_checked": <count>,
    "rules_passed": <count>,
    "rules_failed": <count>,
    "violations": [
        {
            "rule_category": "<category>",
            "rule_name": "<specific_rule>",
            "severity": "critical|major|minor",
            "location": {
                "paragraph": "[0001]",
                "sentence_index": 2,
                "text_excerpt": "<the problematic text>"
            },
            "violation_text": "<the problematic text>",
            "explanation": "<why it violates the rule>",
            "suggestion": "<how to fix it>"
        }
    ],
    "summary": "<brief summary of review results>"
}
"""

# Comprehensive review rules for all sections
REVIEW_RULES = {
    # ==========================================================================
    # SENTENCE LENGTH RULE (MOST IMPORTANT - 30 WORD LIMIT)
    # ==========================================================================
    "sentence_length": {
        "max_words": 30,
        "applies_to": [
            "background", "summary", "technical_problems", "technical_advantages",
            "brief_description_drawings", "abstract", "detailed_description"
        ],
        "severity": "critical",
        "description": "Every sentence must be 30 words or fewer. NO EXCEPTIONS."
    },

    # ==========================================================================
    # GLOBALLY BANNED WORDS (Apply to ALL sections)
    # ==========================================================================
    "banned_words_global": {
        "words": [
            # Vague analysis words
            "analyze", "examine", "evaluate", "process",
            # Subjective/marketing words
            "optimal", "suboptimal", "enhance", "optimize", "optimized",
            "enhanced", "improved", "technologies", "techniques",
            # Certainty words
            "efficiently", "ensure", "ensuring", "cannot", "must",
            # Other problematic
            "innovative", "novel", "unique", "best", "better", "worse",
            "perfect", "ideal", "superior", "inferior"
        ],
        "applies_to": [
            "background", "summary", "technical_problems", "technical_advantages",
            "brief_description_drawings", "abstract", "detailed_description"
        ],
        "severity": "critical",
        "description": "These words are banned in all patent sections."
    },

    # ==========================================================================
    # BACKGROUND-SPECIFIC BANNED WORDS
    # ==========================================================================
    "banned_words_background": {
        "words": [
            # Words that hint at invention
            "invention", "inventive", "disclose", "disclosed", "present",
            "solution", "solve", "solves", "solving", "address", "addresses",
            "overcome", "overcomes", "improve", "improves", "improving"
        ],
        "applies_to": ["background"],
        "severity": "critical",
        "description": "Background must NOT reveal or hint at the invention."
    },

    # ==========================================================================
    # TECHNICAL PROBLEMS - SPECIFIC BANNED WORDS
    # ==========================================================================
    "banned_words_technical_problems": {
        "words": [
            "can", "may", "could", "might",  # Possibility words
            "lack", "lacking", "missing",  # Absence words
            "need", "needs", "needed", "require", "requires"  # Requirement words
        ],
        "applies_to": ["technical_problems"],
        "severity": "critical",
        "description": "Technical Problems must state facts, not possibilities."
    },

    # ==========================================================================
    # BANNED PRONOUNS (ALL SECTIONS)
    # ==========================================================================
    "banned_pronouns": {
        "words": [
            "it", "they", "them", "we", "us", "our",
            "this", "that", "these", "those",
            "he", "she", "his", "her", "its"
        ],
        "applies_to": [
            "background", "summary", "technical_problems", "technical_advantages",
            "brief_description_drawings", "abstract", "detailed_description"
        ],
        "severity": "critical",
        "note": "Check in word boundary context - 'it' as part of 'commit' is OK",
        "description": "Pronouns create ambiguity. Use specific nouns instead."
    },

    # ==========================================================================
    # PARAGRAPH LIMITS PER SECTION
    # ==========================================================================
    "paragraph_limits": {
        "background": {
            "min": 2,
            "max": 2,
            "description": "Background must have EXACTLY 2 paragraphs."
        },
        "technical_problems": {
            "min": 2,
            "max": 3,
            "description": "Technical Problems should have 2-3 paragraphs."
        },
        "technical_advantages": {
            "min": 3,
            "max": 4,
            "description": "Technical Advantages should have 3-4 paragraphs."
        },
        "summary": {
            "min": 3,
            "max": 3,
            "description": "Summary must have EXACTLY 3 paragraphs."
        },
        "abstract": {
            "min": 1,
            "max": 1,
            "description": "Abstract must be EXACTLY 1 paragraph."
        },
        "brief_description_drawings": {
            "min": 1,
            "max": 10,
            "description": "One paragraph per figure, minimum 1 figure."
        }
    },

    # ==========================================================================
    # STRUCTURE RULES PER SECTION
    # ==========================================================================
    "structure_rules": {
        "background": {
            "first_paragraph_must_start_with": ["The disclosure relates to"],
            "must_contain_word": ["environment"],
            "must_not_contain": [
                "invention", "disclosed system", "present disclosure",
                "solves", "addresses", "overcomes"
            ],
            "description": "Background sets context without revealing invention."
        },
        "technical_problems": {
            "first_paragraph_must_end_with": ["However,"],
            "must_not_contain": [
                "disclosed system", "invention provides", "solves this problem",
                "the solution", "our method", "present disclosure"
            ],
            "description": "Technical Problems states issues, not solutions."
        },
        "technical_advantages": {
            "first_paragraph_must_start_with": ["In some embodiments"],
            "must_contain_word": ["disclosed system", "technical"],
            "description": "Technical Advantages lists concrete improvements."
        },
        "summary": {
            "first_paragraph_must_start_with": ["In one embodiment", "In some embodiments"],
            "must_contain_word": ["processor", "memory", "instructions"],
            "description": "Summary mirrors Claim 1 structure."
        }
    },

    # ==========================================================================
    # FORBIDDEN PHRASES PER SECTION
    # ==========================================================================
    "forbidden_phrases": {
        "background": {
            "phrases": [
                "the present invention",
                "the disclosed system",
                "this disclosure",
                "according to the invention",
                "solves the problem",
                "addresses the issue"
            ],
            "severity": "critical",
            "description": "Background must not reference the invention."
        },
        "technical_problems": {
            "phrases": [
                "disclosed system",
                "invention provides",
                "solves this problem",
                "the solution",
                "our method",
                "present disclosure",
                "according to the invention"
            ],
            "severity": "critical",
            "description": "Technical Problems must not hint at solutions."
        }
    },

    # ==========================================================================
    # REQUIRED PHRASES PER SECTION
    # ==========================================================================
    "required_phrases": {
        "technical_advantages": {
            "phrases": ["disclosed system", "technical"],
            "min_occurrences": {
                "disclosed system": 3,
                "technical": 2
            },
            "description": "Technical Advantages must emphasize the disclosed system."
        },
        "summary": {
            "phrases": ["processor", "memory"],
            "min_occurrences": {
                "processor": 1,
                "memory": 1
            },
            "description": "Summary must include hardware elements from Claim 1."
        }
    },

    # ==========================================================================
    # 101 ELIGIBILITY PHRASES (For Technical Advantages)
    # ==========================================================================
    "required_101_phrases": {
        "applies_to": ["technical_advantages"],
        "phrases": [
            "technical solution",
            "technical advantage",
            "improves the functioning",
            "concrete technological solution",
            "specific technical implementation",
            "unique technical advantage",
            "technical problem",
            "reduces processing time",
            "reduces memory usage",
            "reduces network latency",
            "improves computational efficiency"
        ],
        "minimum_required": 3,
        "severity": "major",
        "description": "Technical Advantages must include 101 eligibility language."
    },

    # ==========================================================================
    # WORD COUNT LIMITS (For Abstract)
    # ==========================================================================
    "word_count_limits": {
        "abstract": {
            "min": 50,
            "max": 150,
            "description": "Abstract must be 50-150 words per USPTO requirements."
        }
    }
}

# ==========================================================================
# SECTION-SPECIFIC REVIEW PROMPTS
# ==========================================================================
SECTION_REVIEW_PROMPTS = {
    "background": """
## BACKGROUND SECTION REVIEW

Review the Background section for compliance with these rules:

1. **Structure**: Exactly 2 paragraphs
2. **Opening**: Must start with "The disclosure relates to"
3. **Required Word**: Must contain "environment" or "environments"
4. **Banned Content**: Must NOT reveal the invention, solutions, or improvements
5. **Sentence Length**: Every sentence ≤30 words
6. **Banned Words**: {banned_words}
7. **Pronouns**: No pronouns allowed
8. **Title Words**: Must NOT use any significant words from the invention title

Context:
- Invention Title: {invention_title}
- Technology Domain: {technology_domain}

Content to Review:
{content}
""",

    "technical_problems": """
## TECHNICAL PROBLEMS SECTION REVIEW

Review the Technical Problems section for compliance:

1. **Structure**: 2-3 paragraphs
2. **First Paragraph**: Must end with "However,"
3. **Content**: State problems factually, no solutions
4. **Sentence Length**: Every sentence ≤30 words
5. **Banned Words**: {banned_words}
6. **Pronouns**: No pronouns allowed
7. **No Solution Hints**: Must not reference "disclosed system" or solutions

Content to Review:
{content}
""",

    "technical_advantages": """
## TECHNICAL ADVANTAGES SECTION REVIEW

Review the Technical Advantages section for compliance:

1. **Structure**: 3-4 paragraphs
2. **Opening**: Must start with "In some embodiments"
3. **Required Phrases**: "disclosed system" (3x), "technical" (2x)
4. **101 Language**: At least 3 eligibility phrases
5. **Sentence Length**: Every sentence ≤30 words
6. **Banned Words**: {banned_words}
7. **Pronouns**: No pronouns allowed

Content to Review:
{content}
""",

    "summary": """
## SUMMARY SECTION REVIEW

Review the Summary section for compliance:

1. **Structure**: Exactly 3 paragraphs
2. **Opening**: Must start with "In one embodiment" or "In some embodiments"
3. **Content**: Mirror Claim 1 structure (method, system, medium)
4. **Required Words**: processor, memory, instructions
5. **Sentence Length**: Every sentence ≤30 words
6. **Banned Words**: {banned_words}
7. **Pronouns**: No pronouns allowed

Content to Review:
{content}
""",

    "abstract": """
## ABSTRACT SECTION REVIEW

Review the Abstract for compliance:

1. **Structure**: Exactly 1 paragraph
2. **Length**: 50-150 words
3. **Content**: High-level overview without "invention" language
4. **Sentence Length**: Every sentence ≤30 words
5. **Banned Words**: {banned_words}
6. **Pronouns**: No pronouns allowed

Content to Review:
{content}
""",

    "brief_description_drawings": """
## BRIEF DESCRIPTION OF DRAWINGS REVIEW

Review the Brief Description of Drawings for compliance:

1. **Structure**: One paragraph per figure
2. **Format**: "FIG. X illustrates..."
3. **Content**: Describe what each figure shows
4. **Sentence Length**: Every sentence ≤30 words
5. **Banned Words**: {banned_words}
6. **Pronouns**: No pronouns allowed

Content to Review:
{content}
"""
}

# ==========================================================================
# WORD ALTERNATIVES (Suggestions for banned words)
# ==========================================================================
WORD_ALTERNATIVES = {
    # Globally banned words
    "analyze": "review, assess, examine (if allowed)",
    "examine": "review, inspect",
    "evaluate": "assess, determine",
    "process": "handle, execute, perform",
    "optimal": "suitable, appropriate",
    "suboptimal": "less suitable, inadequate",
    "enhance": "increase, augment",
    "optimize": "adjust, configure, tune",
    "optimized": "configured, tuned, adjusted",
    "enhanced": "increased, augmented",
    "improved": "increased, modified",
    "technologies": "systems, approaches, methods",
    "techniques": "methods, approaches, procedures",
    "efficiently": "in a resource-conscious manner",
    "ensure": "verify, confirm, check",
    "ensuring": "verifying, confirming",
    "cannot": "does not, is unable to",
    "must": "is configured to, is required to",
    "innovative": "[remove - too subjective]",
    "novel": "[remove - claim language only]",
    "unique": "specific, particular",

    # Pronouns
    "it": "[replace with the specific noun]",
    "they": "[replace with the specific noun]",
    "them": "[replace with the specific noun]",
    "we": "[remove or use passive voice]",
    "us": "[remove or use passive voice]",
    "our": "[remove or use 'the']",
    "this": "[replace with specific noun, e.g., 'the system']",
    "that": "[replace with specific noun]",
    "these": "[replace with 'the [nouns]']",
    "those": "[replace with 'the [nouns]']",
    "he": "[replace with specific role/noun]",
    "she": "[replace with specific role/noun]",
    "his": "[replace with specific noun's]",
    "her": "[replace with specific noun's]",
    "its": "[replace with 'the [noun]'s']",

    # Technical Problems specific
    "can": "[state as fact, not possibility]",
    "may": "[state as fact, not possibility]",
    "could": "[state as fact, not possibility]",
    "might": "[state as fact, not possibility]",
    "lack": "absence of, without",
    "lacking": "without, absent",
    "missing": "absent, not present",
    "need": "requirement for",
    "needs": "requires, demands",
    "require": "demand, necessitate",

    # Background specific
    "invention": "[never use in Background]",
    "solution": "[never use in Background]",
    "solve": "[never use in Background]",
    "address": "[never use in Background - too solution-oriented]",
    "overcome": "[never use in Background]",
    "improve": "[never use in Background]"
}


def get_section_review_prompt(
    section_type: str,
    content: str,
    context: dict = None
) -> str:
    """
    Get the review prompt for a specific section type.

    Args:
        section_type: Type of section (background, technical_problems, etc.)
        content: The content to review
        context: Optional context dict with invention_title, technology_domain, etc.

    Returns:
        Formatted review prompt string
    """
    context = context or {}

    # Get base prompt for section
    base_prompt = SECTION_REVIEW_PROMPTS.get(section_type, "")

    if not base_prompt:
        return f"Review the following {section_type} section for compliance:\n\n{content}"

    # Collect banned words for this section
    banned_words = list(REVIEW_RULES["banned_words_global"]["words"])

    # Add section-specific banned words
    if section_type == "background":
        banned_words.extend(REVIEW_RULES.get("banned_words_background", {}).get("words", []))
    elif section_type == "technical_problems":
        banned_words.extend(REVIEW_RULES.get("banned_words_technical_problems", {}).get("words", []))

    # Add pronouns
    banned_words.extend(REVIEW_RULES["banned_pronouns"]["words"])

    # Format the prompt
    return base_prompt.format(
        content=content,
        banned_words=", ".join(banned_words),
        invention_title=context.get("invention_title", "[not provided]"),
        technology_domain=context.get("technology_domain", "[not provided]"),
        independent_claim=context.get("independent_claim", "[not provided]")
    )
