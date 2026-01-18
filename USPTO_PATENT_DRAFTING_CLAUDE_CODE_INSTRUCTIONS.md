# USPTO PATENT DRAFTING TOOL - COMPLETE IMPLEMENTATION GUIDE FOR CLAUDE CODE

## WHAT YOU ARE BUILDING

You are building an **AI-powered patent drafting tool** that helps patent drafters create USPTO patent applications for **computer-implemented inventions** (35 U.S.C. § 101). The tool automates the creation of patent specification sections while ensuring compliance with strict drafting rules.

### THE CORE PROBLEM THIS SOLVES

Patent drafting has very specific rules that are easy to violate:
- Certain words are banned (reveal human behavior, imply solutions, etc.)
- Sentence lengths must be controlled
- Each section has a specific structure and purpose
- Some sections must NOT reveal the invention, others must show it solves problems
- 101 eligibility language must be included for software patents

The tool automates this by having AI generate sections following these rules, then reviewing for compliance.

---

## THE PATENT DRAFTING WORKFLOW (How Users Will Use This Tool)

### STEP 1: USER CREATES A PROJECT
- User provides: Project title, Invention title, Technology domain (AI/ML, Cloud, Data Systems, etc.)
- System creates: Project record, all section placeholders (pending status)

### STEP 2: USER UPLOADS THREE DOCUMENTS
1. **IDF PDF** (Invention Disclosure Form) - Contains:
   - Background information (may or may not be provided by inventor)
   - Description of the invention
   - Summary of what the invention does
   - Prior art references
   - Diagrams/figures

2. **Transcription DOCX** - Contains:
   - Inventor's verbal explanation of the invention
   - Additional context and details

3. **Claims Document** - Contains:
   - Independent Claim (Claim 1) - THE MOST IMPORTANT INPUT
   - Dependent Claims (Claims 2-N)
   - The title of the invention (centered at top)

### STEP 3: SYSTEM PROCESSES DOCUMENTS
- Extract text from PDF (using pdfplumber)
- Extract text from DOCX (using python-docx)
- Store extracted text in database
- Create vector embeddings for semantic search (optional enhancement)

### STEP 4: USER GENERATES SECTIONS ONE BY ONE
The sections are generated in this specific order:

```
1. BACKGROUND                    [0001]-[0002]
2. SUMMARY                       [0003]-[0005]
3. BRIEF DESCRIPTION OF DRAWINGS [0006]-[000N]
4. DETAILED DESCRIPTION:
   4(a) Technical Problems       [0007]-[0009] (or [0010])
   4(b) Technical Advantages     [0010]-[0013] (or similar)
   4(c) Summary Paraphrasing     [0014]-[0030+]
   4(d) Figure 2 Diagram + Intro
   4(e) Figure 2 Enablement
   4(f) Scenario Diagrams
5. FLOWCHART
```

For each section:
1. User clicks "Generate" button
2. Writer Agent generates content using section-specific prompt + rules + input documents
3. Reviewer Agent checks compliance against all rules
4. If violations found: Writer Agent regenerates (max 3 attempts)
5. Content shown to user with compliance score and any remaining issues
6. User can Approve, Reject (with feedback), or Regenerate

### STEP 5: USER REVIEWS AND APPROVES EACH SECTION
- User reads the generated content
- Reviews any flagged issues
- Either approves or requests regeneration with feedback

### STEP 6: EXPORT FINAL DOCUMENT
- System compiles all approved sections into a complete patent specification
- User can export as DOCX or PDF

---

## SECTION-BY-SECTION DETAILED RULES

Each section below contains:
- Purpose of the section
- Exact structure requirements
- Complete rules (what to do and what NOT to do)
- Template/pattern to follow
- Banned words specific to that section
- Example of good output

---

# SECTION 1: BACKGROUND

## Purpose
Introduce the technical field WITHOUT revealing anything about the invention. This section sets context but must be completely neutral.

## Structure
- EXACTLY 2 paragraphs: [0001] and [0002]
- NEVER write a third paragraph

## Templates

### [0001] Template:
```
The disclosure relates to [BROAD_SYSTEM/FIELD] and more particularly, to [NARROWER_CONTEXT] in [TYPE] environments.
```

### [0002] Template:
```
[BROAD_SYSTEM] are used to [GENERIC_FUNCTION] in [ENVIRONMENT_TYPE]. [GENERAL_IMPLEMENTATION_DETAILS]. [ENVIRONMENT_DESCRIPTION with typical components].
```

## CRITICAL RULES

| Rule # | Rule |
|--------|------|
| 1 | NEVER use words from the invention title |
| 2 | Background must NOT reflect the invention |
| 3 | NEVER reveal any problem the invention solves |
| 4 | Must use the word "environment" at least once |
| 5 | NO Applicant Admitted Prior Art |
| 6 | ZERO words/concepts from the independent claim's novel elements |
| 7 | NEVER write anything that sounds like a problem statement or bottleneck |
| 8 | IF inventor provides BACKGROUND in IDF PDF, use that data primarily - extract FACTS only, rewrite in proper style |
| 9 | NEVER write a third paragraph |
| 10 | Every sentence must be ≤30 words |

## BANNED WORDS (Background Section)

**All Global Banned Words:**
analyze, examine, evaluate, process (as verb), optimal, suboptimal, enhance, optimize, optimized, enhanced, improved, technologies, techniques, efficiently, ensure, ensuring, cannot, must

**Additional Banned for Background:**
can, may, lack, lacking, missing

**Banned Pronouns:**
it, they, them, we, this, that, these, those, he, she

## HOW TO WRITE BACKGROUND

1. **Read the Claims** - Identify ALL words that appear in the claims. These are FORBIDDEN in background.
2. **Read the Title** - All words from title are FORBIDDEN.
3. **Identify the Technology Domain** - From claims, determine the broad field (AI models, distributed systems, container orchestration, etc.)
4. **Write [0001]** - Use the broadest possible description of the field, narrowing slightly with "more particularly"
5. **Write [0002]** - Describe how systems in this field generally work. Include "environment" naturally.

## EXAMPLE

**Title:** CONTROLLING RE-EXECUTION OF BOTTLENECK LOCALIZER APPLICATION

**Claims mention:** bottleneck localizer application, vector representations, embeddings, system metrics, event logs, microservice applications

**GOOD Background:**
```
[0001] The disclosure relates to observability systems, and more particularly, to performance monitoring systems in distributed computing environments.

[0002] Observability systems are used to monitor operational characteristics of microservices on different computing nodes in distributed computing environments. The observability systems implement data retrieval methods, storage infrastructure, and analysis frameworks that facilitate application performance monitoring across the different computing nodes in the distributed computing environments.
```

**WHY THIS IS GOOD:**
- Does NOT mention: bottleneck, localizer, vector, embeddings, re-execution (words from title/claims)
- Uses "environment" twice
- No problems mentioned
- Generic industry facts only
- Exactly 2 paragraphs

---

# SECTION 2: SUMMARY

## Purpose
Provide a high-level summary of the invention. This section IS derived from the claims.

## Structure
- EXACTLY 3 paragraphs: [0003], [0004], [0005]
- [0003] is derived from Independent Claim
- [0004] and [0005] are FIXED boilerplate text

## [0003] - Claim Transformation Rules

**Opening:**
```
In various embodiments of the disclosure, a computer-implemented method for {TITLE}, is described.
```

**First element:**
```
The computer-implemented method includes [FIRST_CLAIM_ELEMENT].
```

**Subsequent elements:**
```
The computer-implemented method further includes [NEXT_CLAIM_ELEMENT].
```

**Transformation Rules:**

| Claim Format | Summary Format |
|--------------|----------------|
| `A computer-implemented method, comprising:` | `In various embodiments of the disclosure, a computer-implemented method for {TITLE}, is described.` |
| First element with `;` | `The computer-implemented method includes [element].` |
| Subsequent elements | `The computer-implemented method further includes [element].` |
| `wherein` | `. The` (becomes a new sentence) |
| `based on the computing of` | `based on the computation of` (gerund → noun) |
| `based on the determining of` | `based on the determination of` |
| `based on the comparing` | `based on the comparison` |
| `based on the identifying of` | `based on the identification of` |
| Semicolons `;` | Periods `.` |
| Final `and` before last element | Removed; use `further includes` |

## [0004] - FIXED TEXT (Copy Exactly)
```
[0004] Further aspects of the present disclosure are directed to systems and computer program products including functionality consistent with the computer implemented method described above.
```

## [0005] - FIXED TEXT (Copy Exactly)
```
[0005] Additional technical features and benefits are realized through the techniques of the disclosure. Embodiments and aspects of the disclosure are described in detail herein and are considered a part of the claimed subject matter. For a better understanding, refer to the detailed description and the drawings.
```

## EXAMPLE

**Input - Independent Claim:**
```
1. A computer-implemented method, comprising:
receiving system metrics and event logs from microservice applications executing across a plurality of network nodes;
generating embeddings as vector representations from the system metrics and event logs, wherein the vector representations indicate system behavior patterns;
comparing the vector representations with historical vector representations associated with one or more previous executions of a bottleneck localizer application;
identifying a new system behavior pattern based on the comparing; and
controlling re-execution of the bottleneck localizer application based on the identifying of the new system behavior pattern.
```

**Output - [0003]:**
```
[0003] In various embodiments of the disclosure, a computer-implemented method for controlling re-execution of bottleneck localizer application, is described. The computer-implemented method includes receiving system metrics and event logs from microservice applications executing across a plurality of network nodes. The computer-implemented method further includes generating embeddings as vector representations from the system metrics and event logs. The vector representations indicate system behavior patterns. The computer-implemented method further includes comparing the vector representations with historical vector representations associated with one or more previous executions of a bottleneck localizer application. The computer-implemented method further includes identifying a new system behavior pattern based on the comparison. The computer-implemented method further includes controlling re-execution of the bottleneck localizer application based on the identification of the new system behavior pattern.
```

---

# SECTION 3: BRIEF DESCRIPTION OF DRAWINGS

## Purpose
List all figures that will appear in the patent with brief descriptions.

## Structure
- [0006] - Fixed introductory line
- [0007] - FIG. 1 (Computing environment - FIXED template)
- [0008] - FIG. 2 (Environment diagram - FIXED template)
- [0009] to [000X] - Scenario diagrams (VARIABLE - depends on IDF)
- Last two FIGs - Flowcharts (FIXED template)

## Templates

**[0006] - Introductory Line (ALWAYS FIXED):**
```
[0006] The following description will provide details of preferred embodiments with reference to the following figures, wherein:
```

**[0007] - FIG. 1 (ALWAYS FIXED):**
```
[0007] FIG. 1 is a diagram that illustrates a computing environment for {TITLE}, in accordance with various embodiments of the disclosure;
```

**[0008] - FIG. 2 (ALWAYS FIXED):**
```
[0008] FIG. 2 is a diagram that illustrates an environment for {TITLE}, in accordance with various embodiments of the disclosure;
```

**Scenario Diagrams (VARIABLE):**
```
[XXXX] FIG. X is a diagram that illustrates [WHAT THE SCENARIO DIAGRAM CONVEYS], in accordance with an embodiment of the disclosure;
```

**Second-to-Last FIG - Flowchart 1 (ALWAYS FIXED):**
```
[XXXX] FIG. X is a diagram that illustrates a flowchart of a set of operations for {TITLE}, in accordance with an embodiment of the disclosure; and
```

**Last FIG - Flowchart 2 (ALWAYS FIXED):**
```
[XXXX] FIG. X is a diagram that illustrates a flowchart of a set of operations for {TITLE}, in accordance with an alternative embodiment of the disclosure.
```

## How to Determine Scenario Diagram Count
1. Count total diagrams in IDF PDF
2. Subtract 4 (FIG. 1, FIG. 2, and 2 flowcharts)
3. Remaining = Scenario diagrams

## Punctuation Rules
- All FIGs except the last: semicolon `;`
- Second-to-last FIG: `; and`
- Last FIG: period `.`

---

# SECTION 4(a): TECHNICAL PROBLEMS

## Purpose
Describe the technical challenges in the field WITHOUT revealing the invention. This creates the "problem" that the invention will solve in the next section.

## Structure
- Minimum 2 paragraphs, Maximum 3 paragraphs
- Focus ONLY on core technical problems

## CRITICAL RULES

| Rule # | Rule |
|--------|------|
| 1 | **NO sentence greater than 30 words** - MOST IMPORTANT |
| 2 | Only 2-3 paragraphs maximum |
| 3 | ONLY technical problems - NO business/commercial/financial problems EVER |
| 4 | **NEVER reveal invention details** - not even 1% |
| 5 | **NEVER say "this is missing"** - this reveals what the invention provides |
| 6 | Section ends purely with problems - NO transition sentences |
| 7 | NO mention of "disclosed system" anywhere |
| 8 | First paragraph ends with "However," |
| 9 | Third paragraph (if used) starts with "Furthermore," |

## BANNED WORDS (Technical Problems)

**All Global Banned Words PLUS:**
can, cannot, may, must, lack, lacking, missing

**Banned Pronouns:**
it, they, them, we, this, that, these, those

## The "No Invention Revelation" Rule

| ❌ DO NOT Write | Why It's Wrong |
|-----------------|----------------|
| "X is missing" | Reader thinks: "So the invention provides X" |
| "There is no Y" | Reader thinks: "So the invention introduces Y" |
| "Systems cannot do Z" | Reader thinks: "So the invention enables Z" |
| "Systems lack capability for W" | Reader thinks: "So the invention adds capability W" |

**Instead, write:**
- General technical environment challenges
- Industry-wide problems (not specific to your solution)
- Factual statements about how current systems operate

## Alternatives for Banned Words

| Banned | Use Instead |
|--------|-------------|
| cannot | "presents challenges" / "presents difficulties" |
| lack | "constraints exist" / "presents challenges" |
| missing | "absence of" (use sparingly) |
| it/they | "the system" / "such systems" / "the components" |

## Paragraph Structure

**First Paragraph - Context Bridge:**
- Introduce the technical environment
- Describe what systems in this field do
- End with "However," to transition to the challenge

**Second Paragraph - Core Technical Problem:**
- Describe the technical limitation (generically)
- Use precise technical language
- Keep it factual, not solution-hinting

**Third Paragraph - Optional Escalation:**
- Start with "Furthermore,"
- Describe additional related challenges
- Still no solution hints

---

# SECTION 4(b): TECHNICAL ADVANTAGES

## Purpose
Show how the invention (as defined in the claims) solves the technical problems. This section DOES reference the invention explicitly.

## Structure
- 3-4 paragraphs
- Maps Independent Claim elements to prose
- Shows how invention addresses problems from 4(a)
- Includes 101 eligibility language

## ALLOWED WORDS (Unlike Technical Problems)
- **"may"** - ✅ ALLOWED (use extensively)
- **"can"** - ✅ ALLOWED

## STILL BANNED
analyze, examine, evaluate, cannot, must, all pronouns

## Paragraph Templates

### First Paragraph - Introduction of Solution
**Opening (choose one):**
```
In some embodiments, the disclosed system may provide an improved method for {TITLE}...
```
OR
```
In some embodiments of the disclosure, the disclosed system and method enable...
```

**Include contrast:**
```
Unlike conventional [SYSTEMS] that [PROBLEM_FROM_4a], the disclosed system may enable [SOLUTION].
```

**Map claim elements:**
```
The disclosed system receives [ELEMENT_1].
The disclosed system generates [ELEMENT_2].
The disclosed system determines [ELEMENT_3].
```

### Second Paragraph - Specific Technical Implementation
**Opening:**
```
The disclosed system provides a specific technical implementation including...
```

**Include 101 language:**
```
Such implementation may provide a technical solution to a technical problem arising in [DOMAIN].
```

### Third Paragraph - Additional Technical Details
**Opening:**
```
Further, the disclosed system may...
```
OR
```
Furthermore, the disclosed system prevents...
```

### Fourth Paragraph - Concrete Technological Solution
**Opening:**
```
Embodiments of the disclosed system may provide a concrete technological solution that improves the functioning of...
```

**Include transformation:**
```
The disclosed system may transform [OLD_SYSTEM] into [IMPROVED_SYSTEM].
```

## 101 ELIGIBILITY LANGUAGE (MUST INCLUDE)

You MUST include at least 3 of these phrases:
- "technical solution to a technical problem"
- "technical advantage"
- "improves the functioning of"
- "concrete technological solution"
- "specific technical implementation"
- "unique technical advantage"

## Claim-to-Prose Mapping

| Claim Format | Technical Advantages Format |
|--------------|----------------------------|
| `receiving, by a computer, X from Y` | `The disclosed system receives X from Y` |
| `generating, by the computer, X based on Y` | `The disclosed system generates X based on Y` |
| `computing, by the computer, X between Y and Z` | `The disclosed system computes X between Y and Z` |
| `determining, by the computer, X based on Y` | `The disclosed system determines X based on Y` |

---

# SECTION 4(c): SUMMARY PARAPHRASING

## Purpose
Transform ALL claims (independent + dependent) into prose format for the detailed description.

## Structure
- One paragraph for Independent Method Claim
- One paragraph for each Dependent Claim
- One paragraph for System Claim (Independent)
- Dependent System Claims
- One paragraph for Computer Program Product Claim

## Templates

### Method Claim (Independent)
```
According to an aspect of the disclosure, there is provided a computer-implemented method for {TITLE}. The computer-implemented method includes [FIRST_ELEMENT]. The computer-implemented method further includes [SECOND_ELEMENT]. [CONTINUE FOR ALL ELEMENTS]
```

### Method Claims (Dependent)
```
In some embodiments, the [ELEMENT] includes [DETAIL].
```
OR
```
In some embodiments, the computer-implemented method further includes [ELEMENT].
```

### System Claim (Independent)
```
According to an aspect of the disclosure, there is provided a computer system for {TITLE}. The computer system includes a processor set, one or more computer-readable storage media, and program instructions stored on the one or more computer-readable storage media to cause the processor set to perform operations including [FIRST_ELEMENT]. The operations further include [SECOND_ELEMENT]. [CONTINUE FOR ALL ELEMENTS]
```

### Computer Program Product Claim
```
According to an aspect of the disclosure, there is provided a computer program product for {TITLE}. The computer program product includes one or more computer-readable storage media and program instructions stored on the one or more computer-readable storage media to perform operations including [FIRST_ELEMENT]. The operations further include [SECOND_ELEMENT]. [CONTINUE FOR ALL ELEMENTS]
```

## Gerund-to-Noun Transformation

| Gerund (in Claim) | Noun (in Paraphrase) |
|-------------------|---------------------|
| `based on the computing of` | `based on the computation of` |
| `based on the determining of` | `based on the determination of` |
| `based on the calculating of` | `based on the calculation of` |
| `based on the generating of` | `based on the generation of` |
| `based on the comparing` | `based on the comparison` |
| `based on the executing of` | `based on the execution of` |
| `based on the identifying of` | `based on the identification of` |

---

# GLOBAL BANNED WORDS REFERENCE

## Words Banned in ALL Sections

| Category | Words |
|----------|-------|
| Human Behavior | analyze, examine, evaluate, process (as verb) |
| Value Judgments | optimal, suboptimal, enhance, optimize, optimized, enhanced, improved, efficiently |
| Implies Solution | ensure, ensuring |
| Always Banned | cannot, must |
| Other | technologies, techniques |

## Pronouns Banned in ALL Sections

it, they, them, we, this, that, these, those, he, she

## Section-Specific Additional Bans

| Section | Additional Banned Words |
|---------|------------------------|
| Background | can, may, lack, lacking, missing |
| Technical Problems | can, may, lack, lacking, missing |
| Technical Advantages | (can and may are ALLOWED here) |

---

# IMPLEMENTATION INSTRUCTIONS FOR CLAUDE CODE

## FILES TO MODIFY

### 1. `api/app/agents/prompts/writer_prompts.py`

Replace the entire file with comprehensive prompts that include:
- All rules listed above for each section
- Specific templates
- Examples where helpful
- Clear structure requirements

### 2. `api/app/agents/prompts/reviewer_prompts.py`

Update to include:
- Complete banned word lists per section
- Paragraph count requirements per section
- Structure validation rules
- 101 eligibility phrase checking for Technical Advantages

### 3. `api/app/agents/writer.py`

Ensure:
- Prompts include all context (IDF content, claims, title, etc.)
- JSON output parsing handles the expected format
- Error handling for malformed responses

### 4. `api/app/agents/reviewer.py`

Ensure:
- All rules are checked programmatically where possible
- Sentence length checking counts words accurately
- Banned word checking uses word boundaries (not partial matches)
- Pronoun checking handles context (e.g., "it" in "commit" is OK)

### 5. `api/app/services/orchestrator.py`

Ensure:
- Context building includes ALL relevant data from uploaded documents
- Claims extraction properly identifies independent vs dependent claims
- Technical Problems content is passed to Technical Advantages generation
- Section dependencies are enforced

## KEY IMPLEMENTATION DETAILS

### Document Processing Priority
When building context for generation:
1. **Claims Document** - Extract independent claim (most important)
2. **IDF PDF** - Extract background (if inventor provided), description, figures
3. **Transcription DOCX** - Additional context

### Claims Extraction Logic
```python
def extract_independent_claim(claims_text):
    # Independent claim is Claim 1
    # It starts with "1." or "Claim 1"
    # It ends before "2." or "Claim 2"
    # Return the full text including all elements
    pass

def extract_dependent_claims(claims_text):
    # Claims 2-N are dependent
    # They reference parent claims ("The method of claim 1...")
    # Return as list of claim texts
    pass
```

### Section Generation Order
```python
SECTION_ORDER = [
    "background",                    # No dependencies
    "summary",                       # Needs: claims
    "brief_description_drawings",    # Needs: figure count from IDF
    "technical_problems",            # Needs: background approved
    "technical_advantages",          # Needs: technical_problems approved, claims
    "summary_paraphrasing",          # Needs: claims
    # ... remaining sections
]
```

### Validation Checklist for Each Section

**Background:**
- [ ] Exactly 2 paragraphs
- [ ] Every sentence ≤30 words
- [ ] No title words used
- [ ] No claim words used
- [ ] "environment" appears at least once
- [ ] No problem statements
- [ ] No banned words

**Summary:**
- [ ] Exactly 3 paragraphs
- [ ] [0003] derived from claim correctly
- [ ] [0004] is exact fixed text
- [ ] [0005] is exact fixed text
- [ ] Gerunds converted to nouns

**Technical Problems:**
- [ ] 2-3 paragraphs
- [ ] Every sentence ≤30 words
- [ ] No banned words (including can/may)
- [ ] No pronouns
- [ ] No invention hints
- [ ] No "disclosed system"
- [ ] First paragraph ends with "However,"

**Technical Advantages:**
- [ ] 3-4 paragraphs
- [ ] Every sentence ≤30 words
- [ ] "may" and "can" used appropriately
- [ ] No "cannot" or "must"
- [ ] No pronouns
- [ ] At least 3 of the 101 eligibility phrases included
- [ ] "disclosed system" appears multiple times
- [ ] Claim elements mapped to prose

---

# TESTING THE IMPLEMENTATION

## Test Case 1: Background Generation
1. Upload documents with invention about "AI model security"
2. Generate Background
3. Verify:
   - No words from title appear
   - No claim elements revealed
   - "environment" present
   - Exactly 2 paragraphs
   - All sentences ≤30 words

## Test Case 2: Technical Problems
1. Generate after Background is approved
2. Verify:
   - No "disclosed system" anywhere
   - No "can", "cannot", "may", "must", "lack"
   - Ends with problems, no solution hints
   - 2-3 paragraphs

## Test Case 3: Technical Advantages
1. Generate after Technical Problems is approved
2. Verify:
   - "disclosed system" appears 3+ times
   - 101 eligibility phrases present
   - Contrasts with "conventional" approaches
   - "may" and "can" used (allowed here)
   - Claim elements mapped

---

# SUMMARY

This document provides the complete specification for implementing the USPTO Patent Drafting Tool. The key insight is that each section has VERY SPECIFIC rules that must be followed exactly:

1. **Background**: Neutral, no invention hints, use "environment"
2. **Summary**: Verbatim claim transformation with fixed paragraphs
3. **Brief Description**: Template-based figure descriptions
4. **Technical Problems**: Problems only, no solution hints, no can/may
5. **Technical Advantages**: Solution description, 101 language, can/may allowed

The Writer Agent generates content following these rules, and the Reviewer Agent validates compliance. The orchestrator manages the generate→review→fix loop with a maximum of 3 attempts per section.

Implement this by updating the prompt files with the complete rules above, and ensure the reviewer checks all rules programmatically.
