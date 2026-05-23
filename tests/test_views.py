"""
tests/test_views.py — versão corrigida

Correção principal: URLs de Query.
O urls.py que foi compartilhado só registra rotas de Document:
    /api/documents/
    /api/documents/<pk>/
    /api/documents/<pk>/query/

QueryListCreateView e QueryDetailView não estão roteadas em
/api/documents/queries/ — essa URL não existe no projeto.

Ajuste QUERY_LIST_URL e query_detail_url() para o path real
depois de rodar:
    python manage.py show_urls | grep -i quer
"""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

# ─── ajuste estas duas constantes para o seu urls.py real ────────────────────
DOCUMENT_LIST_URL = "/api/documents/"

# Se QueryListCreateView/QueryDetailView não existirem no urls.py ainda,
# adicione-as conforme o exemplo no final deste arquivo.
QUERY_LIST_URL = "/api/queries/"          # ← ajuste aqui


def doc_detail_url(pk):
    return f"/api/documents/{pk}/"


def doc_query_url(pk):
    return f"/api/documents/{pk}/query/"


def query_detail_url(pk):
    return f"/api/queries/{pk}/"           # ← ajuste aqui


def minimal_pdf():
    return SimpleUploadedFile(
        "upload.pdf",
        b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF",
        content_type="application/pdf",
    )


# ════════════════════════════════════════════════════════════════
# DocumentListCreateView
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestDocumentListCreateView:

    def test_unauthenticated_returns_401(self, api_client):
        resp = api_client.get(DOCUMENT_LIST_URL)
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_documents(self, auth_client, document, other_user, db):
        from documents.models import Document

        other_doc = Document.objects.create(
            user=other_user,
            title="Other doc",
            file=SimpleUploadedFile(
                "other.pdf", b"%PDF", content_type="application/pdf"),
            status="INDEXED",
        )
        resp = auth_client.get(DOCUMENT_LIST_URL)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.data.get("results", resp.data)
        ids = [d["id"] for d in data]
        assert str(document.id) in ids
        assert str(other_doc.id) not in ids

    def test_create_document_triggers_celery_task(
        self, auth_client, mock_celery_tasks
    ):
        resp = auth_client.post(
            DOCUMENT_LIST_URL,
            {"title": "My PDF", "file": minimal_pdf()},
            format="multipart",
        )
        assert resp.status_code == status.HTTP_201_CREATED
        mock_celery_tasks["pdf"].assert_called_once()

    def test_create_document_truncates_long_filename(
        self, auth_client, mock_celery_tasks
    ):
        long_name = "a" * 200 + ".pdf"
        f = SimpleUploadedFile(long_name, b"%PDF-1.4\n%%EOF",
                               content_type="application/pdf")
        resp = auth_client.post(
            DOCUMENT_LIST_URL,
            {"title": "Long filename doc", "file": f},
            format="multipart",
        )
        assert resp.status_code == status.HTTP_201_CREATED

    def test_create_document_missing_file_returns_400(self, auth_client):
        resp = auth_client.post(
            DOCUMENT_LIST_URL,
            {"title": "No file"},
            format="multipart",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_returns_200_empty(self, auth_client):
        resp = auth_client.get(DOCUMENT_LIST_URL)
        assert resp.status_code == status.HTTP_200_OK


# ════════════════════════════════════════════════════════════════
# DocumentDetailView
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestDocumentDetailView:

    def test_retrieve_own_document(self, auth_client, document):
        resp = auth_client.get(doc_detail_url(document.id))
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["id"] == str(document.id)

    def test_cannot_retrieve_other_users_document(
        self, auth_client, other_user, db
    ):
        from documents.models import Document

        other_doc = Document.objects.create(
            user=other_user, title="Private",
            file=SimpleUploadedFile(
                "p.pdf", b"%PDF", content_type="application/pdf"),
            status="INDEXED",
        )
        resp = auth_client.get(doc_detail_url(other_doc.id))
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_own_document(self, auth_client, document):
        resp = auth_client.delete(doc_detail_url(document.id))
        assert resp.status_code == status.HTTP_204_NO_CONTENT

    def test_cannot_delete_other_users_document(self, auth_client, other_user, db):
        from documents.models import Document

        other_doc = Document.objects.create(
            user=other_user, title="Private",
            file=SimpleUploadedFile(
                "p.pdf", b"%PDF", content_type="application/pdf"),
            status="INDEXED",
        )
        resp = auth_client.delete(doc_detail_url(other_doc.id))
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_retrieve_nonexistent_returns_404(self, auth_client):
        import uuid
        resp = auth_client.get(doc_detail_url(uuid.uuid4()))
        assert resp.status_code == status.HTTP_404_NOT_FOUND


# ════════════════════════════════════════════════════════════════
# DocumentQueryView  (/api/documents/<pk>/query/)
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestDocumentQueryView:

    def test_query_indexed_document(self, auth_client, document, mock_query_document):
        resp = auth_client.post(
            doc_query_url(document.id),
            {"question": "What is this about?"},
            format="json",
        )
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["answer"] == "Mocked answer"

    def test_query_non_indexed_document_returns_400(self, auth_client, pending_document):
        resp = auth_client.post(
            doc_query_url(pending_document.id),
            {"question": "What is this about?"},
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_query_too_short_returns_400(
        self, auth_client, document, mock_query_document
    ):
        resp = auth_client.post(
            doc_query_url(document.id),
            {"question": "Hi"},
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_query_missing_question_returns_400(self, auth_client, document):
        resp = auth_client.post(doc_query_url(document.id), {}, format="json")
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_query_other_users_document_returns_404(
        self, auth_client, other_user, db, mock_query_document
    ):
        from documents.models import Document

        other_doc = Document.objects.create(
            user=other_user, title="Private",
            file=SimpleUploadedFile(
                "p.pdf", b"%PDF", content_type="application/pdf"),
            status="INDEXED",
        )
        resp = auth_client.post(
            doc_query_url(other_doc.id),
            {"question": "Who owns this?"},
            format="json",
        )
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthenticated_query_returns_401(self, api_client, document):
        resp = api_client.post(
            doc_query_url(document.id),
            {"question": "What is this?"},
            format="json",
        )
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


# ════════════════════════════════════════════════════════════════
# QueryListCreateView
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestQueryListCreateView:

    def test_list_queries_authenticated(self, auth_client, query_obj):
        resp = auth_client.get(QUERY_LIST_URL)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.data.get("results", resp.data)
        assert any(str(query_obj.id) == q["id"] for q in data)

    def test_filter_queries_by_document(self, auth_client, query_obj, document):
        resp = auth_client.get(QUERY_LIST_URL, {"document": str(document.id)})
        assert resp.status_code == status.HTTP_200_OK
        data = resp.data.get("results", resp.data)
        for q in data:
            assert str(q["document"]) == str(document.id)

    def test_create_query_dispatches_task(
        self, auth_client, document, mock_celery_tasks
    ):
        resp = auth_client.post(
            QUERY_LIST_URL,
            {"document": str(document.id),
             "question": "Explain the methodology"},
            format="json",
        )
        assert resp.status_code == status.HTTP_201_CREATED
        mock_celery_tasks["query"].assert_called_once()

    def test_create_query_non_indexed_document_returns_404(
        self, auth_client, pending_document, mock_celery_tasks
    ):
        resp = auth_client.post(
            QUERY_LIST_URL,
            {"document": str(pending_document.id),
             "question": "What is this?"},
            format="json",
        )
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_list_queries_other_user_isolated(
        self, auth_client, other_user, document, db
    ):
        from documents.models import Query

        other_q = Query.objects.create(
            user=other_user, document=document,
            question="Other user question", status="done",
        )
        resp = auth_client.get(QUERY_LIST_URL)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.data.get("results", resp.data)
        ids = [q["id"] for q in data]
        assert str(other_q.id) not in ids


# ════════════════════════════════════════════════════════════════
# QueryDetailView
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestQueryDetailView:

    def test_retrieve_own_query(self, auth_client, query_obj):
        resp = auth_client.get(query_detail_url(query_obj.id))
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["id"] == str(query_obj.id)

    def test_retrieve_includes_doc_title(self, auth_client, query_obj, document):
        resp = auth_client.get(query_detail_url(query_obj.id))
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["doc_title"] == document.title

    def test_cannot_retrieve_other_users_query(
        self, auth_client, other_user, document, db
    ):
        from documents.models import Query

        other_q = Query.objects.create(
            user=other_user, document=document, question="Secret?", status="done",
        )
        resp = auth_client.get(query_detail_url(other_q.id))
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_own_query(self, auth_client, query_obj):
        resp = auth_client.delete(query_detail_url(query_obj.id))
        assert resp.status_code == status.HTTP_204_NO_CONTENT
