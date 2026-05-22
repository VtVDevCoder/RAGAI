from django.conf import settings
from httpx import RemoteProtocolError
import time
from .embedding import generate_embedding, _client as ollama_client
from .vectorstore import get_client as qdrant_client, search


def query_document(document_id: str, question: str) -> dict:
    query_vector = generate_embedding(question)
    results = search(qdrant_client(), query_vector, document_id)

    if not results:
        return {
            'answer': 'Não encontrei informações relevantes neste documento.',
            'sources': [],
        }

    sources = [{'text': r.payload['text'], 'page': r.payload['page']}
               for r in results]
    context = '\n\n'.join(s['text'] for s in sources)

    prompt = f"""Você é um assistente de análise de documentos corporativos.
Responda APENAS com base no contexto abaixo.
Se a resposta não estiver no contexto, diga: "Não encontrei essa informação no documento."

CONTEXTO:
{context}

PERGUNTA:
{question}

RESPOSTA:"""

    # Retry para lidar com cold start do modelo
    last_exc = None
    for attempt in range(3):
        try:
            response = ollama_client().chat(
                model=settings.OLLAMA_LLM_MODEL,
                messages=[{'role': 'user', 'content': prompt}],
            )
            return {
                'answer': response.message.content,
                'sources': sources,
            }
        except RemoteProtocolError as e:
            last_exc = e
            time.sleep(5 * (attempt + 1))

    raise last_exc
