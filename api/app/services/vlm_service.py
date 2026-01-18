"""VLM (Vision Language Model) service for diagram understanding."""
import base64
import os
from typing import List, Optional, Dict, Any
from pathlib import Path

from ..config import get_settings


class VLMService:
    """Service for processing images with Vision Language Models."""

    def __init__(self, provider: str = "gemini"):
        """
        Initialize VLM service.

        Args:
            provider: VLM provider to use ("gemini", "claude", "openai")
        """
        self.provider = provider
        self.settings = get_settings()
        self._client = None

    def _get_gemini_client(self):
        """Get or create Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai

                api_key = self.settings.gemini_api_key
                if not api_key:
                    raise ValueError("GEMINI_API_KEY not configured")

                genai.configure(api_key=api_key)
                self._client = genai.GenerativeModel("gemini-2.5-pro-preview-05-06")
            except ImportError:
                raise ImportError("google-generativeai package not installed")

        return self._client

    def _encode_image(self, image_path: str) -> Dict[str, Any]:
        """Encode image for API request."""
        with open(image_path, "rb") as f:
            image_data = f.read()

        # Determine MIME type
        ext = Path(image_path).suffix.lower()
        mime_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".bmp": "image/bmp",
        }
        mime_type = mime_types.get(ext, "image/png")

        return {
            "mime_type": mime_type,
            "data": base64.b64encode(image_data).decode("utf-8"),
        }

    async def describe_diagram(
        self,
        image_path: str,
        context: Optional[str] = None,
        diagram_type: Optional[str] = None,
    ) -> str:
        """
        Describe a diagram or figure from a patent document.

        Args:
            image_path: Path to the image file
            context: Optional context about the document (e.g., patent title)
            diagram_type: Optional hint about diagram type (flowchart, block_diagram, etc.)

        Returns:
            Detailed description of the diagram
        """
        if self.provider == "gemini":
            return await self._describe_with_gemini(image_path, context, diagram_type)
        elif self.provider == "claude":
            return await self._describe_with_claude(image_path, context, diagram_type)
        else:
            raise ValueError(f"Unsupported VLM provider: {self.provider}")

    async def _describe_with_gemini(
        self,
        image_path: str,
        context: Optional[str] = None,
        diagram_type: Optional[str] = None,
    ) -> str:
        """Describe diagram using Gemini Vision."""
        try:
            import google.generativeai as genai
            from PIL import Image

            model = self._get_gemini_client()

            # Load image
            image = Image.open(image_path)

            # Build prompt
            prompt = self._build_diagram_prompt(context, diagram_type)

            # Generate description
            response = model.generate_content([prompt, image])

            return response.text

        except Exception as e:
            return f"[Error describing diagram: {str(e)}]"

    async def _describe_with_claude(
        self,
        image_path: str,
        context: Optional[str] = None,
        diagram_type: Optional[str] = None,
    ) -> str:
        """Describe diagram using Claude Vision."""
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=self.settings.anthropic_api_key)

            # Encode image
            image_data = self._encode_image(image_path)

            # Build prompt
            prompt = self._build_diagram_prompt(context, diagram_type)

            # Generate description
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": image_data["mime_type"],
                                    "data": image_data["data"],
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
            )

            return response.content[0].text

        except Exception as e:
            return f"[Error describing diagram: {str(e)}]"

    def _build_diagram_prompt(
        self,
        context: Optional[str] = None,
        diagram_type: Optional[str] = None,
    ) -> str:
        """Build prompt for diagram description."""
        base_prompt = """You are analyzing a figure from a patent document.

Your task is to provide a detailed, technical description of this diagram that could be used in a patent specification.

Please describe:
1. **Type of Diagram**: What kind of diagram is this (flowchart, block diagram, system architecture, etc.)?
2. **Main Components**: List and describe the main components, blocks, or elements shown.
3. **Relationships**: Describe how the components are connected or related.
4. **Data/Process Flow**: If applicable, describe the flow of data or process steps.
5. **Key Labels**: Note any important labels, numbers, or text in the diagram.

Be precise and technical. Use patent-appropriate language.
Do NOT use pronouns (it, they, this, that). Use specific nouns.
Keep sentences under 30 words each."""

        if context:
            base_prompt += f"\n\nContext: This diagram is from a patent about: {context}"

        if diagram_type:
            base_prompt += f"\n\nThis appears to be a: {diagram_type}"

        return base_prompt

    async def describe_multiple_diagrams(
        self,
        image_paths: List[str],
        context: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """
        Describe multiple diagrams in batch.

        Args:
            image_paths: List of paths to image files
            context: Optional context about the document

        Returns:
            List of dicts with image_path and description
        """
        results = []

        for path in image_paths:
            description = await self.describe_diagram(path, context)
            results.append({
                "image_path": path,
                "description": description,
            })

        return results

    async def classify_diagram_type(self, image_path: str) -> str:
        """
        Classify the type of diagram in an image.

        Args:
            image_path: Path to the image file

        Returns:
            Diagram type classification
        """
        if self.provider == "gemini":
            try:
                import google.generativeai as genai
                from PIL import Image

                model = self._get_gemini_client()
                image = Image.open(image_path)

                prompt = """Classify this patent diagram into ONE of these categories:
- flowchart: Shows process steps with decision points
- block_diagram: Shows system components as blocks
- architecture: Shows system or software architecture
- circuit: Shows electrical or electronic circuits
- mechanical: Shows mechanical parts or assemblies
- screenshot: Shows a user interface or screen capture
- graph: Shows data visualization (bar chart, line graph, etc.)
- table: Shows tabular data
- schematic: Shows technical schematic
- other: None of the above

Respond with ONLY the category name, nothing else."""

                response = model.generate_content([prompt, image])
                return response.text.strip().lower()

            except Exception:
                return "other"

        return "other"

    async def extract_text_from_diagram(self, image_path: str) -> str:
        """
        Extract any text visible in a diagram.

        Args:
            image_path: Path to the image file

        Returns:
            Extracted text from the diagram
        """
        if self.provider == "gemini":
            try:
                import google.generativeai as genai
                from PIL import Image

                model = self._get_gemini_client()
                image = Image.open(image_path)

                prompt = """Extract ALL text visible in this diagram.
List each text element on a new line.
Include labels, annotations, and any readable text.
If no text is visible, respond with "No text found"."""

                response = model.generate_content([prompt, image])
                return response.text

            except Exception as e:
                return f"[Error extracting text: {str(e)}]"

        return "[Text extraction not supported for this provider]"


# Singleton instance
_vlm_service: Optional[VLMService] = None


def get_vlm_service(provider: str = "gemini") -> VLMService:
    """Get or create VLM service instance."""
    global _vlm_service
    if _vlm_service is None or _vlm_service.provider != provider:
        _vlm_service = VLMService(provider=provider)
    return _vlm_service
