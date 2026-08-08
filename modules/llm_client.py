"""
Thin wrapper around the Google Gemini API (free tier via Google AI Studio) so
the rest of the app never touches the SDK directly. Centralizes model choice,
JSON-mode prompting, and error handling.

Get a free API key (no credit card required) at: https://aistudio.google.com/apikey
"""

import base64
import json
import os
import re

from google import genai
from google.genai import types

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # python-dotenv is a convenience only; env vars can be set another way.
    pass

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")

def get_api_key_status() -> bool:
    """Return True if an API key is present in the environment."""
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def _client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Get a free key at "
            "https://aistudio.google.com/apikey and add it to a .env file "
            "before using this feature."
        )
    return genai.Client(api_key=api_key)


def _strip_code_fences(text: str) -> str:
    """Remove ```json ... ``` or ``` ... ``` fences some models add anyway."""
    text = text.strip()
    text = re.sub(r"^```(?:json|python)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _to_gemini_parts(user_content):
    """
    Translate our internal content format into Gemini `contents` parts.

    user_content can be:
      - a plain string
      - a list of content blocks in the shape:
          {"type": "text", "text": "..."}
          {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "..."}}
    """
    if isinstance(user_content, str):
        return [user_content]

    parts = []
    for block in user_content:
        block_type = block.get("type")
        if block_type == "text":
            parts.append(block["text"])
        elif block_type == "image":
            source = block["source"]
            raw_bytes = base64.b64decode(source["data"])
            parts.append(
                types.Part.from_bytes(
                    data=raw_bytes, mime_type=source.get("media_type", "image/png")
                )
            )
        else:
            raise ValueError(f"Unsupported content block type: {block_type}")
    return parts


def call_llm(
    system_prompt: str,
    user_content,
    max_tokens: int = 2000,
    temperature: float = 0.0,
    model: str = None,
) -> str:
    """
    Make a single-turn call to Gemini and return the raw text response.

    user_content can be a plain string, or a list of content blocks
    (e.g. for image input) — see _to_gemini_parts().
    """
    client = _client()
    parts = _to_gemini_parts(user_content)
    response = client.models.generate_content(
        model=model or DEFAULT_MODEL,
        contents=parts,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
            max_output_tokens=max_tokens,
        ),
    )
    return (response.text or "").strip()


def call_llm_json(
    system_prompt: str,
    user_content,
    max_tokens: int = 2000,
    temperature: float = 0.0,
    model: str = None,
) -> dict:
    """
    Call Gemini with instructions to return ONLY JSON, then parse it.
    Raises ValueError with the raw text included if parsing fails, so
    callers can show the user what went wrong instead of a silent failure.
    """
    strict_system = (
        system_prompt
        + "\n\nCRITICAL: Respond with ONLY valid JSON. No preamble, no "
        "explanation, no markdown code fences. The first character of your "
        "response must be '{' or '['."
    )
    raw = call_llm(
        strict_system, user_content, max_tokens=max_tokens, temperature=temperature, model=model
    )
    cleaned = _strip_code_fences(raw)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Model did not return valid JSON ({exc}). Raw response:\n{raw}"
        ) from exc


# Backwards-compatible aliases (in case anything still imports the old names)
call_claude = call_llm
call_claude_json = call_llm_json
