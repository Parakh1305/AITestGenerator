"""
gemini_client.py

Free-tier alternative to claude_client.py. Uses Google's current Gen AI SDK
(google-genai) against the Gemini API (no credit card required for the free
tier) to generate the same structured JSON test-case output, so it's a
drop-in replacement for ClaudeTestCaseClient.

Get a free API key at: https://aistudio.google.com/app/apikey
"""

import json
import os
import re

from google import genai
from google.genai import types

# "gemini-flash-latest" is a Google-maintained alias that always points at
# the current recommended Flash model, so this won't break every time Google
# retires a specific dated model (e.g. gemini-2.5-flash).
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")


class GeminiTestCaseClient:
    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL):
        self.client = genai.Client(api_key=api_key or os.environ.get("GEMINI_API_KEY"))
        self.model = model

    def generate_test_cases(self, system_prompt: str, user_prompt: str) -> list[dict]:
        response = self.client.models.generate_content(
            model=self.model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.4,
                max_output_tokens=4000,
            ),
        )
        return self._parse_json_array(response.text)

    @staticmethod
    def _parse_json_array(text: str) -> list[dict]:
        # Strip markdown code fences if the model added them despite instructions
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Could not parse Gemini's response as JSON.\nError: {e}\nRaw text:\n{text}"
            )
