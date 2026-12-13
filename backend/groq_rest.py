
"""Pemanggil Groq API lewat REST murni (stdlib)."""
import json
import logging
import urllib.error
import urllib.request

log = logging.getLogger(__name__)

BASE = "https://api.groq.com/openai/v1/chat/completions"


class GroqRestError(Exception):
    pass


def generate(
    system: str,
    user: str,
    *,
    model: str,
    api_key: str,
    timeout: float = 60,
    temperature: float = 0.1,
    max_tokens: int = 1024,
) -> str | None:
    if not api_key:
        raise GroqRestError("GROQ_API_KEY belum diatur.")

    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode("utf-8")

    req = urllib.request.Request(
        BASE,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "ChatbotLayananAkademikProdi/1.0",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)

        log.info("Groq model=%s", data.get("model"))

        choices = data.get("choices") or []
        if not choices:
            return None

        content = choices[0].get("message", {}).get("content")
        return content.strip() if isinstance(content, str) and content.strip() else None

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:1000]
        log.error("Groq HTTP %s: %s", exc.code, detail)
        raise GroqRestError(f"HTTP {exc.code}: {detail}") from exc

    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log.error("Groq network error: %s", exc)
        raise GroqRestError(f"Gagal menghubungi Groq: {exc}") from exc
