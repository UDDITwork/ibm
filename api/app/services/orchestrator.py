"""Workflow orchestrator for managing patent section generation."""
import re
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from ..models.project import Project
from ..models.document import Document
from ..models.section import Section, SectionDraft, ReviewResult
from ..agents.writer import WriterAgent
from ..agents.reviewer import ReviewerAgent
from .vector_service import get_vector_service


# Section dependencies
SECTION_DEPENDENCIES = {
    "background": [],  # No dependencies, but needs claims for avoidance
    "summary": [],  # Needs claims input but not dependent on other sections
    "brief_description_drawings": [],
    "technical_problems": ["background"],
    "technical_advantages": ["technical_problems"],
    "summary_paraphrasing": [],
    "figure_2_diagram": [],
    "figure_2_introduction": ["figure_2_diagram"],
    "figure_2_enablement": ["figure_2_introduction"],
    "scenario_diagram_generation": [],
    "scenario_diagram_introduction": ["scenario_diagram_generation"],
    "scenario_diagram_enablement": ["scenario_diagram_introduction"],
    "flowchart_generation": [],
    "abstract": [],
}

# Technology domain keywords for inference
TECHNOLOGY_DOMAIN_KEYWORDS = {
    "AI/ML": [
        "artificial intelligence", "machine learning", "neural network", "deep learning",
        "model", "training", "inference", "prediction", "classification", "embedding",
        "transformer", "attention", "weight", "parameter", "tensor", "gradient"
    ],
    "Cloud/Container": [
        "cloud", "container", "kubernetes", "docker", "orchestration", "deployment",
        "microservice", "serverless", "virtual machine", "instance", "cluster", "pod"
    ],
    "Data Systems": [
        "database", "query", "data store", "index", "cache", "storage", "retrieval",
        "sql", "nosql", "data warehouse", "data lake", "etl", "pipeline"
    ],
    "Network/Communication": [
        "network", "protocol", "packet", "routing", "communication", "transmission",
        "bandwidth", "latency", "socket", "tcp", "udp", "http", "api"
    ],
    "Security/Access Control": [
        "security", "authentication", "authorization", "encryption", "access control",
        "credential", "token", "certificate", "key", "permission", "policy"
    ],
    "Automation/Workflow": [
        "automation", "workflow", "orchestration", "pipeline", "task", "job",
        "scheduler", "trigger", "event", "notification", "process"
    ],
    "Quantum Computing": [
        "quantum", "qubit", "superposition", "entanglement", "quantum gate",
        "quantum circuit", "quantum algorithm"
    ],
    "Blockchain": [
        "blockchain", "distributed ledger", "smart contract", "consensus",
        "cryptocurrency", "token", "transaction", "block", "hash"
    ],
}

MAX_GENERATION_ATTEMPTS = 3


class WorkflowOrchestrator:
    """Orchestrates the patent section generation workflow."""

    def __init__(self, db: Session):
        """Initialize the orchestrator."""
        self.db = db
        self.writer = WriterAgent()
        self.reviewer = ReviewerAgent()

    async def process_section(
        self,
        project_id: str,
        section_type: str,
        tenant_id: str,
        custom_instructions: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a section through the generate-review-fix cycle.

        Args:
            project_id: Project ID
            section_type: Type of section to generate
            tenant_id: Tenant ID for isolation
            custom_instructions: Optional additional instructions

        Returns:
            Result dictionary with content and review status
        """
        # Get project and section
        project = self.db.query(Project).filter(
            Project.id == project_id,
            Project.tenant_id == tenant_id
        ).first()

        if not project:
            raise ValueError(f"Project not found: {project_id}")

        section = self.db.query(Section).filter(
            Section.project_id == project_id,
            Section.tenant_id == tenant_id,
            Section.section_type == section_type
        ).first()

        if not section:
            raise ValueError(f"Section not found: {section_type}")

        # Check dependencies
        missing_deps = self._check_dependencies(project_id, tenant_id, section_type)
        if missing_deps:
            raise ValueError(f"Missing dependencies: {', '.join(missing_deps)}")

        # Update section status
        section.status = "generating"
        self.db.commit()

        # Build context for this section
        context = self._build_context(project, section_type)

        # Generate-review-fix loop
        attempts = 0
        current_content = ""
        review_result = None
        violations = []

        while attempts < MAX_GENERATION_ATTEMPTS:
            attempts += 1

            # Generate content
            if attempts == 1:
                generation_result = await self.writer.generate_section(
                    section_type=section_type,
                    context=context,
                    custom_instructions=custom_instructions,
                )
            else:
                # Regenerate based on feedback
                generation_result = await self.writer.regenerate_section(
                    section_type=section_type,
                    previous_content=current_content,
                    review_feedback=violations,
                    context=context,
                    custom_instructions=custom_instructions,
                )

            current_content = generation_result.get("content", "")

            if not current_content:
                continue

            # Review content - pass context for intelligent review
            review_result = await self.reviewer.review_section(
                section_type=section_type,
                content=current_content,
                context=context,  # Pass context so reviewer knows what to check against
            )

            violations = review_result.get("violations", [])

            # If passed, break
            if review_result.get("overall_status") == "passed":
                break

            # If only minor issues, accept with warning
            if review_result.get("overall_status") == "warning":
                break

        # Save draft
        new_version = section.current_version + 1
        draft = SectionDraft(
            section_id=section.id,
            tenant_id=tenant_id,
            version=new_version,
            content=current_content,
            word_count=generation_result.get("word_count", len(current_content.split())),
            paragraph_count=generation_result.get("paragraph_count", len(current_content.split('\n\n'))),
            review_status=review_result.get("overall_status", "pending") if review_result else "pending",
            review_feedback=[v for v in violations],
            compliance_score=review_result.get("compliance_score") if review_result else None,
            generated_by="writer_agent",
            reviewed_by="reviewer_agent",
        )
        self.db.add(draft)

        # Save review results
        for violation in violations:
            review_record = ReviewResult(
                draft_id=draft.id,
                tenant_id=tenant_id,
                rule_category=violation.get("rule_category", "unknown"),
                rule_name=violation.get("rule_name", "unknown"),
                status="failed",
                details=violation,
                location_start=violation.get("location", {}).get("start"),
                location_end=violation.get("location", {}).get("end"),
                suggestion=violation.get("suggestion"),
            )
            self.db.add(review_record)

        # Update section
        section.current_version = new_version
        section.status = "review" if review_result else "pending"
        self.db.commit()
        self.db.refresh(draft)

        # Prepare result
        return {
            "section_id": section.id,
            "section_type": section_type,
            "status": section.status,
            "content": current_content,
            "review_status": review_result.get("overall_status", "pending") if review_result else "pending",
            "compliance_score": review_result.get("compliance_score") if review_result else None,
            "violations": self.db.query(ReviewResult).filter(
                ReviewResult.draft_id == draft.id
            ).all(),
            "attempts": attempts,
            "message": self._generate_message(review_result, attempts),
        }

    def _check_dependencies(
        self,
        project_id: str,
        tenant_id: str,
        section_type: str
    ) -> List[str]:
        """Check if section dependencies are met."""
        dependencies = SECTION_DEPENDENCIES.get(section_type, [])
        missing = []

        for dep in dependencies:
            section = self.db.query(Section).filter(
                Section.project_id == project_id,
                Section.tenant_id == tenant_id,
                Section.section_type == dep
            ).first()

            if not section or section.status not in ["review", "approved"]:
                missing.append(dep)

        return missing

    def _build_context(self, project: Project, section_type: str) -> Dict[str, Any]:
        """Build context for section generation."""
        context = {
            "invention_title": project.invention_title or project.title,
            "technology_domain": project.technology_domain or "Computer Systems",
        }

        # Get documents
        documents = self.db.query(Document).filter(
            Document.project_id == project.id
        ).all()

        claims_text = ""
        idf_text = ""
        transcription_text = ""

        for doc in documents:
            if doc.document_type == "idf_pdf":
                idf_text = doc.extracted_text or ""
                context["idf_content"] = idf_text
                # Extract background section from IDF if present
                context["idf_background"] = self._extract_idf_background(idf_text)
            elif doc.document_type == "claims_doc":
                claims_text = doc.extracted_text or ""
                context["claims_content"] = claims_text
                # Extract title from claims document
                extracted_title = self._extract_title_from_claims(claims_text)
                if extracted_title:
                    context["invention_title"] = extracted_title
                    # Update project if title was extracted
                    if not project.invention_title:
                        project.invention_title = extracted_title
                        self.db.commit()
                # Extract independent claim
                context["independent_claim"] = self._extract_independent_claim(claims_text)
                context["dependent_claims"] = self._extract_dependent_claims(claims_text)
                context["all_claims"] = claims_text
            elif doc.document_type == "transcription_docx":
                transcription_text = doc.extracted_text or ""
                context["transcription_content"] = transcription_text

        # Set defaults if not found
        context.setdefault("idf_content", "No IDF content provided.")
        context.setdefault("idf_background", "No inventor background provided. Generate based on technology domain.")
        context.setdefault("independent_claim", "No independent claim provided.")
        context.setdefault("dependent_claims", "No dependent claims provided.")
        context.setdefault("all_claims", "No claims provided.")

        # Infer technology domain from claims if not set
        if not project.technology_domain and context.get("independent_claim"):
            inferred_domain = self._infer_technology_domain(context["independent_claim"])
            context["technology_domain"] = inferred_domain
            project.technology_domain = inferred_domain
            self.db.commit()

        # Get previous sections for context (for sections that need them)
        if section_type == "technical_advantages":
            tech_problems = self.db.query(Section).filter(
                Section.project_id == project.id,
                Section.section_type == "technical_problems"
            ).first()

            if tech_problems and tech_problems.current_version > 0:
                draft = self.db.query(SectionDraft).filter(
                    SectionDraft.section_id == tech_problems.id,
                    SectionDraft.version == tech_problems.current_version
                ).first()

                if draft:
                    context["technical_problems"] = draft.content

        # Add semantic search context for relevant information
        context["semantic_context"] = self._get_semantic_context(
            project.tenant_id,
            project.id,
            section_type,
            context
        )

        return context

    def _extract_title_from_claims(self, claims_text: str) -> Optional[str]:
        """
        Extract invention title from claims document.

        The title is typically centered at the top of the claims document,
        in ALL CAPS, before the "CLAIMS" marker.

        Format example:
        P202501028US01

        PERFORMANCE MANAGEMENT OF REGULAR EXPRESSION QUERY
        SEARCHES ON DATA STORES

        CLAIMS
        What is claimed is:
        """
        if not claims_text:
            return None

        lines = claims_text.strip().split('\n')

        # Find the CLAIMS marker
        claims_index = -1
        for i, line in enumerate(lines):
            if line.strip().upper() == "CLAIMS":
                claims_index = i
                break

        if claims_index == -1:
            # Try alternative markers
            for i, line in enumerate(lines):
                if "what is claimed" in line.lower():
                    claims_index = i
                    break

        if claims_index == -1:
            return None

        # Look for title in lines before CLAIMS marker
        # Title is typically ALL CAPS and may span multiple lines
        title_lines = []
        for i in range(claims_index):
            line = lines[i].strip()

            # Skip empty lines and case numbers (like P202501028US01)
            if not line:
                continue
            if re.match(r'^[A-Z]\d+[A-Z]*\d*$', line):  # Case number pattern
                continue
            if re.match(r'^P\d+US\d+$', line):  # Another case number pattern
                continue

            # Check if line is mostly uppercase (title indicator)
            uppercase_ratio = sum(1 for c in line if c.isupper()) / max(len(line.replace(' ', '')), 1)

            if uppercase_ratio > 0.7 and len(line) > 5:
                title_lines.append(line)

        if title_lines:
            # Join multi-line title
            title = ' '.join(title_lines)
            # Clean up extra spaces
            title = ' '.join(title.split())
            return title

        return None

    def _extract_independent_claim(self, claims_text: str) -> str:
        """
        Extract independent claim (Claim 1) from claims text.

        Independent claim format:
        1. A computer-implemented method, comprising:
           receiving...;
           identifying...;
           selecting...;
           applying...; and
           executing....
        """
        if not claims_text:
            return "No independent claim provided."

        # Normalize line endings
        claims_text = claims_text.replace('\r\n', '\n').replace('\r', '\n')

        # Method 1: Look for "1." or "Claim 1" pattern
        patterns = [
            r'(?:^|\n)\s*1\.\s*(.*?)(?=\n\s*2\.|\n\s*Claim\s*2|$)',
            r'(?:^|\n)\s*Claim\s*1[.:]?\s*(.*?)(?=\n\s*2\.|\n\s*Claim\s*2|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, claims_text, re.DOTALL | re.IGNORECASE)
            if match:
                claim = match.group(1).strip()
                # Clean up the claim text
                claim = ' '.join(claim.split())
                if len(claim) > 50:  # Sanity check
                    return f"1. {claim}"

        # Method 2: Find text after "What is claimed is:" up to "2."
        marker_match = re.search(r'what\s+is\s+claimed\s+is\s*:', claims_text, re.IGNORECASE)
        if marker_match:
            after_marker = claims_text[marker_match.end():]
            # Find claim 1
            claim_match = re.search(r'1\.\s*(.*?)(?=\n\s*2\.|\Z)', after_marker, re.DOTALL)
            if claim_match:
                claim = claim_match.group(1).strip()
                claim = ' '.join(claim.split())
                if len(claim) > 50:
                    return f"1. {claim}"

        # Fallback: return first substantial paragraph
        paragraphs = [p.strip() for p in claims_text.split('\n\n') if p.strip()]
        for p in paragraphs:
            if 'comprising' in p.lower() or 'method' in p.lower():
                return p

        return "No independent claim could be extracted."

    def _extract_dependent_claims(self, claims_text: str) -> str:
        """
        Extract dependent claims (Claims 2-10) from claims text.

        Dependent claims reference the independent claim:
        "The computer-implemented method of claim 1, wherein..."
        """
        if not claims_text:
            return "No dependent claims provided."

        dependent_claims = []

        # Find claims 2-10 (typical dependent claims for method)
        for claim_num in range(2, 11):
            patterns = [
                rf'(?:^|\n)\s*{claim_num}\.\s*(.*?)(?=\n\s*{claim_num + 1}\.|\n\s*Claim\s*{claim_num + 1}|$)',
                rf'(?:^|\n)\s*Claim\s*{claim_num}[.:]?\s*(.*?)(?=\n\s*{claim_num + 1}\.|\n\s*Claim\s*{claim_num + 1}|$)',
            ]

            for pattern in patterns:
                match = re.search(pattern, claims_text, re.DOTALL | re.IGNORECASE)
                if match:
                    claim = match.group(1).strip()
                    claim = ' '.join(claim.split())
                    if len(claim) > 20:
                        dependent_claims.append(f"{claim_num}. {claim}")
                    break

        if dependent_claims:
            return '\n\n'.join(dependent_claims)

        return "No dependent claims found."

    def _extract_idf_background(self, idf_text: str) -> str:
        """
        Extract background section from IDF document if provided by inventor.

        Look for sections titled "Background", "Background of the Invention",
        "Technical Background", etc.
        """
        if not idf_text:
            return "No inventor background provided. Generate based on technology domain."

        # Patterns to find background section
        background_patterns = [
            r'(?:^|\n)\s*(?:BACKGROUND|Background|TECHNICAL\s+BACKGROUND)\s*(?:OF\s+THE\s+INVENTION)?\s*[:\n](.*?)(?=\n\s*(?:SUMMARY|Summary|DESCRIPTION|Description|DETAILED|CLAIMS|Claims|BRIEF|TECHNICAL\s+FIELD|INVENTION|PROBLEMS?|SOLUTION)|\Z)',
            r'(?:^|\n)\s*(?:\d+\.\s*)?(?:BACKGROUND|Background)\s*[:\n](.*?)(?=\n\s*(?:\d+\.\s*)?(?:SUMMARY|DESCRIPTION|DETAILED|CLAIMS|BRIEF)|\Z)',
        ]

        for pattern in background_patterns:
            match = re.search(pattern, idf_text, re.DOTALL | re.IGNORECASE)
            if match:
                background = match.group(1).strip()
                # Clean up
                background = ' '.join(background.split())
                if len(background) > 50:
                    return background

        return "No inventor background provided. Generate based on technology domain."

    def _infer_technology_domain(self, claim_text: str) -> str:
        """
        Infer the technology domain from the independent claim text.

        Analyzes keywords in the claim to determine the most likely domain.
        """
        if not claim_text:
            return "Computer Systems"

        claim_lower = claim_text.lower()

        # Count keyword matches for each domain
        domain_scores = {}
        for domain, keywords in TECHNOLOGY_DOMAIN_KEYWORDS.items():
            score = sum(1 for keyword in keywords if keyword.lower() in claim_lower)
            if score > 0:
                domain_scores[domain] = score

        if domain_scores:
            # Return domain with highest score
            return max(domain_scores, key=domain_scores.get)

        return "Computer Systems"

    def _get_semantic_context(
        self,
        tenant_id: str,
        project_id: str,
        section_type: str,
        context: Dict[str, Any]
    ) -> str:
        """Get relevant context from vector store using semantic search."""
        try:
            vector_service = get_vector_service()

            # Create a query based on section type
            query_templates = {
                "background": "technical background prior art conventional systems general field",
                "summary": "invention summary main features key aspects benefits",
                "technical_problems": "problems challenges limitations issues in the field",
                "technical_advantages": "advantages benefits improvements technical solutions",
                "brief_description_drawings": "figures drawings diagrams illustrations",
            }

            query = query_templates.get(section_type, f"{section_type} invention details")

            # Add invention title to query for relevance
            if context.get("invention_title"):
                query = f"{context['invention_title']} {query}"

            # Query vector store
            results = vector_service.query(
                tenant_id=tenant_id,
                project_id=project_id,
                query_text=query,
                top_k=5
            )

            # Combine relevant chunks
            relevant_texts = []
            for result in results:
                if result.get("metadata", {}).get("text"):
                    relevant_texts.append(result["metadata"]["text"])

            if relevant_texts:
                return "\n\n---\n\n".join(relevant_texts)

        except Exception as e:
            print(f"Warning: Semantic search failed: {e}")

        return ""

    def _generate_message(self, review_result: Optional[Dict], attempts: int) -> str:
        """Generate status message."""
        if not review_result:
            return f"Generation completed after {attempts} attempt(s). No review performed."

        status = review_result.get("overall_status", "unknown")
        score = review_result.get("compliance_score", 0)

        if status == "passed":
            return f"Section generated and passed review (score: {score:.1f}%) after {attempts} attempt(s)."
        elif status == "warning":
            return f"Section generated with warnings (score: {score:.1f}%) after {attempts} attempt(s). Minor issues found."
        else:
            return f"Section generated but failed review (score: {score:.1f}%) after {attempts} attempt(s). Please review violations."
