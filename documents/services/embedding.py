from django.conf import settings
import ollama

_ollama_client: ollama.Client | None = None


def _client() -> ollama.Client:
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = ollama.Client(host=settings.OLLAMA_URL, timeout=300)
    return _ollama_client


def generate_embedding(text: str) -> list[float]:
    response = _client().embed(model=settings.OLLAMA_EMBEDDING_MODEL, input=text)
    embeddings = response["embeddings"] if isinstance(
        response, dict) else response.embeddings
    return embeddings[0]
