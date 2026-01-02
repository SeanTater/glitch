"""Caption client for vLLM or Ollama (OpenAI-compatible)."""

import base64
import json
from pathlib import Path

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import get_settings
from .models import Caption


class CaptionClient:
    """Client for generating captions using vLLM or Ollama."""

    def __init__(self, base_url: str | None = None, model: str | None = None):
        settings = get_settings().llm
        self.base_url = base_url or settings.url
        self.model = model or settings.model
        self.temperature = settings.temperature
        self.client = AsyncOpenAI(base_url=self.base_url, api_key="dummy")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
    )
    async def caption(
        self, image_path: Path, photo_id: int, user_context: str | None = None
    ) -> Caption:
        """Generate caption using vLLM or Ollama.

        Args:
            image_path: Path to the image
            photo_id: Photo ID from database
            user_context: Optional user-provided context

        Returns:
            Caption object with generated metadata
        """
        # Read and encode image
        with open(image_path, "rb") as f:
            img_base64 = base64.b64encode(f.read()).decode()

        # Build prompt with optional context
        context_prompt = f"Context: {user_context}\n\n" if user_context else ""
        prompt = f"""{context_prompt}Analyze this photo and provide:
1. A brief caption (1-2 sentences)
2. A list of objects and scenes visible
3. The number of people visible (0 if none)
4. Location hints based on visual clues

Respond in JSON format:
{{"caption": "...", "objects": [...], "people_count": 0, "location_hints": "..."}}"""

        # Call LLM
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a photo analysis assistant."},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{img_base64}"
                            },
                        },
                    ],
                },
            ],
            temperature=self.temperature,
        )

        # Parse JSON response
        result = json.loads(response.choices[0].message.content)

        return Caption(
            photo_id=photo_id,
            caption=result["caption"],
            objects=result.get("objects", []),
            people_count=result.get("people_count", 0),
            location_hints=result.get("location_hints", ""),
        )
