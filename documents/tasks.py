from .models import Query
from .services.rag import query_document
import uuid
from celery import shared_task
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client.models import PointStruct
import pypdf

from .models import Document
from .services.embedding import generate_embedding
from .services.vectorstore import get_client, ensure_collection, upsert_points


@shared_task(bind=True, max_retries=3)
def process_pdf_document_task(self, document_id: str):
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        return

    document.status = 'PROCESSING'
    document.save(update_fields=['status'])

    try:
        reader = pypdf.PdfReader(document.file.path)
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages.append({'text': text, 'page': i + 1})

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=150)
        chunks = []
        for item in pages:
            for chunk_text in splitter.split_text(item['text']):
                chunks.append({'text': chunk_text, 'page': item['page']})

        qdrant = get_client()
        ensure_collection(qdrant)

        points = []
        for chunk in chunks:
            embedding = generate_embedding(chunk['text'])
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload={
                        'document_id': document_id,
                        'text': chunk['text'],
                        'page': chunk['page'],
                        'title': document.title,
                    },
                )
            )

        batch_size = 100
        for i in range(0, len(points), batch_size):
            upsert_points(qdrant, points[i:i + batch_size])

        document.status = 'INDEXED'
        document.page_count = len(reader.pages)
        document.chunk_count = len(chunks)
        document.save(update_fields=['status', 'page_count', 'chunk_count'])

    except Exception as exc:
        document.status = 'FAILED'
        document.save(update_fields=['status'])
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def process_query_task(self, query_id: str):
    try:
        query = Query.objects.get(id=query_id)
    except Query.DoesNotExist:
        return

    query.status = 'processing'
    query.save(update_fields=['status', 'updated_at'])

    try:
        result = query_document(str(query.document_id), query.question)
        query.answer = result['answer']
        query.sources = result['sources']
        query.status = 'done'
    except Exception as exc:
        query.answer = str(exc)
        query.status = 'error'
        raise self.retry(exc=exc, countdown=10)
    finally:
        query.save(update_fields=['answer', 'sources', 'status', 'updated_at'])
