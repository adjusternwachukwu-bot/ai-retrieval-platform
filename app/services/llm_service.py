import httpx
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()


async def generate_answer(question: str, context: str) -> dict:
    """Send question + retrieved context to LLM, return answer."""

    system_prompt = (
        "You are a helpful AI assistant. Answer the user's question using ONLY "
        "the provided context. If the context doesn't contain enough information, "
        "say so. Be concise and accurate.\n\n"
        f"Context:\n{context}"
    )

    if settings.llm_provider == "ollama":
        return await _ollama_generate(system_prompt, question)
    else:
        return await _openai_generate(system_prompt, question)


async def _ollama_generate(system_prompt: str, question: str) -> dict:
    """Call local Ollama instance."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
                "stream": False,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "answer": data["message"]["content"],
            "model": settings.ollama_model,
            "tokens_used": data.get("eval_count"),
        }


async def _openai_generate(system_prompt: str, question: str) -> dict:
    """Call OpenAI API."""
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    return {
        "answer": resp.choices[0].message.content,
        "model": settings.openai_model,
        "tokens_used": resp.usage.total_tokens if resp.usage else None,
    }


async def check_llm_health() -> bool:
    """Check if LLM backend is reachable."""
    try:
        if settings.llm_provider == "ollama":
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{settings.ollama_base_url}/api/tags")
                return r.status_code == 200
        else:
            return bool(settings.openai_api_key)
    except Exception:
        return False
