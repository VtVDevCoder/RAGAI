"""
tests/test_tasks.py  — versão corrigida
Correção: process_query_task chama query_document que está em tasks.py
como `from .services.rag import query_document`.
Os testes que dependem desse mock devem usar mock_query_document_in_tasks,
não mock_query_document (que patcha views.py).
"""
import uuid
import pytest
from unittest.mock import MagicMock, patch
from django.core.files.uploadedfile import SimpleUploadedFile


# ════════════════════════════════════════════════════════════════
# process_pdf_document_task
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestProcessPdfDocumentTask:

    def _make_document(self, user, status="PENDING"):
        from documents.models import Document

        return Document.objects.create(
            user=user,
            title="Task Test Doc",
            file=SimpleUploadedFile(
                "task.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf"
            ),
            status=status,
        )

    def test_missing_document_returns_early(self):
        from documents.tasks import process_pdf_document_task

        result = process_pdf_document_task(str(uuid.uuid4()))
        assert result is None

    def test_successful_indexing(self, db, user, mock_embedding, mock_qdrant):
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)
        fake_page = MagicMock()
        fake_page.extract_text.return_value = "Hello world. " * 50

        with patch("pypdf.PdfReader") as mock_reader:
            mock_reader.return_value.pages = [fake_page]
            process_pdf_document_task(str(document.id))

        document.refresh_from_db()
        assert document.status == "INDEXED"
        assert document.chunk_count is not None and document.chunk_count > 0
        assert document.page_count == 1

    def test_sets_status_processing_then_indexed(
        self, db, user, mock_embedding, mock_qdrant
    ):
        from documents.models import Document
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)
        statuses = []
        original_save = Document.save

        def spy_save(self, *args, **kwargs):
            statuses.append(self.status)
            original_save(self, *args, **kwargs)

        fake_page = MagicMock()
        fake_page.extract_text.return_value = "Some text content here." * 20

        with patch.object(Document, "save", spy_save), \
                patch("pypdf.PdfReader") as mock_reader:
            mock_reader.return_value.pages = [fake_page]
            process_pdf_document_task(str(document.id))

        assert "PROCESSING" in statuses
        assert statuses[-1] == "INDEXED"

    def test_failed_indexing_sets_status_failed(self, db, user, mock_qdrant):
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)

        with patch("pypdf.PdfReader", side_effect=Exception("PDF read error")), \
                pytest.raises(Exception):
            process_pdf_document_task(str(document.id))

        document.refresh_from_db()
        assert document.status == "FAILED"

    def test_empty_pages_produces_no_points(
        self, db, user, mock_embedding, mock_qdrant
    ):
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)
        fake_page = MagicMock()
        fake_page.extract_text.return_value = "   "

        with patch("pypdf.PdfReader") as mock_reader:
            mock_reader.return_value.pages = [fake_page]
            process_pdf_document_task(str(document.id))

        mock_qdrant["upsert"].assert_not_called()

    def test_batches_upsert_for_many_chunks(
        self, db, user, mock_embedding, mock_qdrant
    ):
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)
        fake_page = MagicMock()
        fake_page.extract_text.return_value = "word " * 1000

        with patch("pypdf.PdfReader") as mock_reader:
            mock_reader.return_value.pages = [fake_page] * 30
            process_pdf_document_task(str(document.id))

        assert mock_qdrant["upsert"].call_count >= 1

    def test_generates_embedding_per_chunk(
        self, db, user, mock_embedding, mock_qdrant
    ):
        from documents.tasks import process_pdf_document_task

        document = self._make_document(user)
        fake_page = MagicMock()
        fake_page.extract_text.return_value = "Some content. " * 30

        with patch("pypdf.PdfReader") as mock_reader:
            mock_reader.return_value.pages = [fake_page]
            process_pdf_document_task(str(document.id))

        assert mock_embedding.call_count >= 1


# ════════════════════════════════════════════════════════════════
# process_query_task
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestProcessQueryTask:

    def test_missing_query_returns_early(self):
        from documents.tasks import process_query_task

        result = process_query_task(str(uuid.uuid4()))
        assert result is None

    def test_successful_query(self, db, query_obj, mock_query_document_in_tasks):
        # ↑ usa mock_query_document_in_tasks (patcha documents.tasks.query_document)
        # NÃO mock_query_document (que patcha documents.views.query_document)
        from documents.tasks import process_query_task

        query_obj.status = "queued"
        query_obj.save()

        process_query_task(str(query_obj.id))

        query_obj.refresh_from_db()
        assert query_obj.status == "done"
        assert query_obj.answer == "Mocked answer"
        assert query_obj.sources == [{"page": 1, "text": "chunk text"}]

    def test_sets_status_processing_before_running(
        self, db, query_obj, mock_query_document_in_tasks
    ):
        # ↑ idem
        from documents.models import Query
        from documents.tasks import process_query_task

        query_obj.status = "queued"
        query_obj.save()

        statuses = []
        original_save = Query.save

        def spy_save(self, *args, **kwargs):
            statuses.append(self.status)
            original_save(self, *args, **kwargs)

        with patch.object(Query, "save", spy_save):
            process_query_task(str(query_obj.id))

        assert "processing" in statuses

    def test_failed_query_sets_error_status(self, db, query_obj):
        from documents.tasks import process_query_task

        query_obj.status = "queued"
        query_obj.save()

        # Patcha no módulo tasks onde query_document foi importado
        with patch(
            "documents.tasks.query_document",
            side_effect=Exception("Vector store offline"),
        ), pytest.raises(Exception):
            process_query_task(str(query_obj.id))

        query_obj.refresh_from_db()
        assert query_obj.status == "error"
        assert "Vector store offline" in query_obj.answer

    def test_error_answer_saved_even_on_failure(self, db, query_obj):
        from documents.tasks import process_query_task

        with patch(
            "documents.tasks.query_document",
            side_effect=ValueError("Bad input"),
        ), pytest.raises(Exception):
            process_query_task(str(query_obj.id))

        query_obj.refresh_from_db()
        assert query_obj.answer is not None
