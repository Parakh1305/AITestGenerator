"""
claude_client.py

Thin wrapper around the Anthropic API for this project: sends the system +
user prompt, and parses the JSON test case array back out of the response.
"""

import json
import os
import re

from anthropic import Anthropic

DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5")


class ClaudeTestCaseClient:
    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL):
        self.client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = model

    def generate_test_cases(self, system_prompt: str, user_prompt: str) -> list[dict]:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = "".join(block.text for block in response.content if block.type == "text")
        return self._parse_json_array(text)

    @staticmethod
    def _parse_json_array(text: str) -> list[dict]:
        # Strip markdown code fences if the model added them despite instructions
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Could not parse Claude's response as JSON.\nError: {e}\nRaw text:\n{text}"
            )
