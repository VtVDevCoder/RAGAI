import pytest
from unittest.mock import MagicMock, patch
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient


# ── helpers ───────────────────────────────────────────────────────────────────

def make_pdf_bytes() -> bytes:
    return (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f\n"
        b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n9\n%%EOF"
    )


# ── database fixtures ─────────────────────────────────────────────────────────

@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser", password="testpass123", email="test@example.com"
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(
        username="otheruser", password="testpass123"
    )


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def document(db, user):
    from documents.models import Document

    pdf_file = SimpleUploadedFile(
        "test.pdf", make_pdf_bytes(), content_type="application/pdf"
    )
    return Document.objects.create(
        user=user,
        title="Test Document",
        file=pdf_file,
        status="INDEXED",
        page_count=1,
        chunk_count=5,
    )


@pytest.fixture
def pending_document(db, user):
    from documents.models import Document

    pdf_file = SimpleUploadedFile(
        "pending.pdf", make_pdf_bytes(), content_type="application/pdf"
    )
    return Document.objects.create(
        user=user,
        title="Pending Document",
        file=pdf_file,
        status="PENDING",
    )


@pytest.fixture
def query_obj(db, user, document):
    from documents.models import Query

    return Query.objects.create(
        user=user,
        document=document,
        question="What is this document about?",
        answer="It is about testing.",
        sources=[{"page": 1, "text": "sample"}],
        status="done",
    )


# ── service / external mocks ──────────────────────────────────────────────────
#
# RULE: patch the name in the module that IMPORTS and USES it, not where
# it is defined.  Read each import chain before choosing the patch target.
#
# embedding.py  → defines generate_embedding, uses ollama._client()
# tasks.py      → from .services.embedding import generate_embedding
#                 from .services.vectorstore import get_client, ensure_collection, upsert_points
# rag.py        → from .embedding import generate_embedding, _client as ollama_client
#                 from .vectorstore import get_client as qdrant_client, search
# views.py      → from .services.rag import query_document
#                 from .tasks import process_pdf_document_task, process_query_task

@pytest.fixture
def mock_embedding():
    """
    Patches generate_embedding in BOTH consumers (tasks and rag service).
    tasks.py and rag.py each hold their own local reference after import.
    """
    with (
        patch("documents.tasks.generate_embedding", return_value=[0.1] * 768) as m_task,
        patch("documents.services.rag.generate_embedding",
              return_value=[0.1] * 768),
    ):
        # return the tasks-side mock (most tests only need one handle)
        yield m_task


@pytest.fixture
def mock_qdrant():
    """
    Patches the three vectorstore helpers where tasks.py imported them.
    Also patches rag.py's qdrant_client (aliased get_client) and search.
    """
    fake_client = MagicMock()
    with (
        # ── tasks.py bindings ──────────────────────────────────────────────
        patch("documents.tasks.get_client", return_value=fake_client) as m_get,
        patch("documents.tasks.ensure_collection") as m_ensure,
        patch("documents.tasks.upsert_points") as m_upsert,
        # ── rag.py bindings (aliased at import time) ───────────────────────
        patch("documents.services.rag.qdrant_client", return_value=fake_client),
        patch("documents.services.rag.search", return_value=[]),
    ):
        yield {
            "client": fake_client,
            "get_client": m_get,
            "ensure": m_ensure,
            "upsert": m_upsert,
        }


@pytest.fixture
def mock_query_document():
    """
    Patches query_document in views.py (that is where the view calls it).
    views.py:  from .services.rag import query_document
    """
    with patch("documents.views.query_document") as m:
        m.return_value = {
            "answer": "Mocked answer",
            "sources": [{"page": 1, "text": "chunk text"}],
        }
        yield m


@pytest.fixture
def mock_query_document_in_tasks():
    """
    Patches query_document in tasks.py (process_query_task uses it).
    tasks.py:  from .services.rag import query_document
    """
    with patch("documents.tasks.query_document") as m:
        m.return_value = {
            "answer": "Mocked answer",
            "sources": [{"page": 1, "text": "chunk text"}],
        }
        yield m


@pytest.fixture
def mock_ollama_client():
    """
    Patches the Ollama client factory used by rag.py.
    rag.py:  from .embedding import _client as ollama_client
    The local name after the alias import is 'ollama_client'.
    """
    fake_ollama = MagicMock()
    fake_ollama.return_value.chat.return_value.message.content = "LLM response"
    with patch("documents.services.rag.ollama_client", return_value=fake_ollama()):
        yield fake_ollama


@pytest.fixture
def mock_celery_tasks():
    """
    Patches .delay() on the task objects as bound in views.py.
    views.py:  from .tasks import process_pdf_document_task
    The task object is the same object everywhere, but patching .delay on
    the module-level name in views ensures the call graph stays intact.
    """
    with (
        patch("documents.views.process_pdf_document_task.delay") as pdf_delay,
        patch("documents.views.process_query_task.delay") as query_delay,
    ):
        yield {"pdf": pdf_delay, "query": query_delay}
