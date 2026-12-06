import asyncio
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings


class ProviderError(RuntimeError):
    pass


@dataclass
class Generation:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    thought_tokens: int | None
    thoughts: str | None


async def generate(
    provider: str,
    model: str,
    prompt: str,
    system_instruction: str,
    max_output_tokens: int,
    think: bool = False,
) -> Generation:
    if provider == "ollama":
        return await _generate_ollama(model, prompt, system_instruction, max_output_tokens, think)
    if provider in {"vertex_ai", "gemini_api"}:
        return await asyncio.to_thread(
            _generate_gemini,
            provider,
            model,
            prompt,
            system_instruction,
            max_output_tokens,
            think,
        )
    raise ProviderError(f"Unsupported provider '{provider}'.")


async def _generate_ollama(
    model: str,
    prompt: str,
    system_instruction: str,
    max_output_tokens: int,
    think: bool = False,
) -> Generation:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt},
        ],
        "think": think,
        "stream": False,
        "options": {"num_predict": -2 if think else max_output_tokens},
    }
    try:
        '''ollama has double the timeout for thinking requests, since it can take longer to generate thoughts depending on the machine resources.'''
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds*2) as client:
            response = await client.post(f"{settings.ollama_base_url.rstrip('/')}/api/chat", json=body)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ProviderError(f"Ollama request failed: {type(error).__name__}.") from error

    message = payload.get("message", {})
    text = message.get("content")
    if not isinstance(text, str) or not text.strip():
        raise ProviderError("Ollama returned an empty response.")
    return Generation(
        text=text.strip(),
        input_tokens=_optional_int(payload.get("prompt_eval_count")),
        output_tokens=_optional_int(payload.get("eval_count")),
        thought_tokens=_optional_int(int((len(message.get("thinking"))/(len(message.get("content"))+len(message.get("thinking"))))*payload.get("eval_count"))) if think else 0,
        thoughts=message.get("thinking", None),
    )


def _generate_gemini(
    provider: str,
    model: str,
    prompt: str,
    system_instruction: str,
    max_output_tokens: int,
    think: bool = False,
) -> Generation:
    try:
        from google import genai
        from google.genai import types

        if provider == "gemini_api":
            if not settings.google_api_key:
                raise ProviderError("GOOGLE_API_KEY is required for the Gemini API provider.")
            client = genai.Client(enterprise=True, api_key=settings.google_api_key)
        else:
            if not settings.google_cloud_project:
                raise ProviderError("GOOGLE_CLOUD_PROJECT is required for Vertex AI.")
            client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )

        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens= None if think else int(max_output_tokens * 1),
                thinking_config=types.ThinkingConfig(
                          include_thoughts=True,
                          thinking_level=types.ThinkingLevel.HIGH if think else types.ThinkingLevel.LOW,
                      ),
            ),
        )
    except ProviderError:
        raise
    except Exception as error:
        raise ProviderError(f"{provider} request failed: {type(error).__name__}.") from error

    text = getattr(response, "text", None)
    if not isinstance(text, str) or not text.strip():
        raise ProviderError(f"{provider} returned an empty response.")
    usage: Any = getattr(response, "usage_metadata", None)
    parts = getattr(response, "parts", [None])
    thoughts = None
    for x in parts:
        if x.thought:
            thoughts = getattr(x, "text", None)
            break
        else:
         x = None
    return Generation(
        text=text.strip(),
        input_tokens=_optional_int(getattr(usage, "prompt_token_count", None)),
        output_tokens=_optional_int(getattr(usage, "candidates_token_count", None)),
        thought_tokens=_optional_int(getattr(usage, "thoughts_token_count", None)),
        thoughts=thoughts,
    )


def _optional_int(value: Any) -> int | None:
    return value if isinstance(value, int) and value >= 0 else None
