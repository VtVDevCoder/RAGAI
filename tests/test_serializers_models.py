"""
Tests for documents/serializers.py  and  documents/models.py
"""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth.models import User


# ════════════════════════════════════════════════════════════════
# Serializers
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestDocumentSerializer:

    def test_serializes_expected_fields(self, document):
        from documents.serializers import DocumentSerializer

        data = DocumentSerializer(document).data
        expected = {"id", "title", "status", "page_count", "chunk_count",
                    "created_at", "updated_at"}
        assert expected == set(data.keys())

    def test_read_only_fields_cannot_be_written(self, document):
        from documents.serializers import DocumentSerializer

        s = DocumentSerializer(
            document,
            data={"id": "abc", "status": "FAILED", "title": "New"},
            partial=True,
        )
        # serializer may or may not be valid depending on other required fields,
        # but the read-only fields must be ignored
        s.is_valid()
        assert "status" not in s.validated_data
        assert "id" not in s.validated_data


@pytest.mark.django_db
class TestDocumentUploadSerializer:

    def test_valid_upload(self):
        from documents.serializers import DocumentUploadSerializer

        f = SimpleUploadedFile("doc.pdf", b"%PDF-1.4\n%%EOF",
                               content_type="application/pdf")
        s = DocumentUploadSerializer(data={"title": "My Doc", "file": f})
        assert s.is_valid(), s.errors

    def test_missing_title_is_invalid(self):
        from documents.serializers import DocumentUploadSerializer

        f = SimpleUploadedFile(
            "doc.pdf", b"%PDF", content_type="application/pdf")
        s = DocumentUploadSerializer(data={"file": f})
        assert not s.is_valid()
        assert "title" in s.errors

    def test_missing_file_is_invalid(self):
        from documents.serializers import DocumentUploadSerializer

        s = DocumentUploadSerializer(data={"title": "No file"})
        assert not s.is_valid()
        assert "file" in s.errors


@pytest.mark.django_db
class TestQuerySerializer:

    def test_valid_question(self):
        from documents.serializers import QuerySerializer

        s = QuerySerializer(data={"question": "What is the main conclusion?"})
        assert s.is_valid(), s.errors

    def test_question_too_short(self):
        from documents.serializers import QuerySerializer

        s = QuerySerializer(data={"question": "Hi"})
        assert not s.is_valid()
        assert "question" in s.errors

    def test_question_too_long(self):
        from documents.serializers import QuerySerializer

        s = QuerySerializer(data={"question": "a" * 501})
        assert not s.is_valid()
        assert "question" in s.errors

    def test_question_exactly_3_chars(self):
        from documents.serializers import QuerySerializer

        s = QuerySerializer(data={"question": "Why"})
        assert s.is_valid(), s.errors

    def test_question_exactly_500_chars(self):
        from documents.serializers import QuerySerializer

        s = QuerySerializer(data={"question": "a" * 500})
        assert s.is_valid(), s.errors


@pytest.mark.django_db
class TestQueryCreateSerializer:

    def test_valid_data(self, document):
        from documents.serializers import QueryCreateSerializer

        s = QueryCreateSerializer(
            data={"document": str(document.id),
                  "question": "Explain the results"}
        )
        assert s.is_valid(), s.errors

    def test_missing_document_is_invalid(self):
        from documents.serializers import QueryCreateSerializer

        s = QueryCreateSerializer(data={"question": "Explain the results"})
        assert not s.is_valid()
        assert "document" in s.errors


@pytest.mark.django_db
class TestQueryReadSerializer:

    def test_includes_doc_title(self, query_obj, document):
        from documents.serializers import QueryReadSerializer

        data = QueryReadSerializer(query_obj).data
        assert data["doc_title"] == document.title

    def test_all_fields_present(self, query_obj):
        from documents.serializers import QueryReadSerializer

        data = QueryReadSerializer(query_obj).data
        expected = {
            "id", "document", "doc_title", "question", "answer",
            "sources", "status", "created_at", "updated_at",
        }
        assert expected == set(data.keys())

    def test_all_fields_are_read_only(self, query_obj):
        from documents.serializers import QueryReadSerializer

        s = QueryReadSerializer(
            query_obj,
            data={"question": "Changed question", "answer": "Changed"},
            partial=True,
        )
        s.is_valid()
        assert "question" not in s.validated_data
        assert "answer" not in s.validated_data


# ════════════════════════════════════════════════════════════════
# Models
# ════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestDocumentModel:

    def test_default_status_is_pending(self, user):
        from documents.models import Document

        doc = Document.objects.create(
            user=user,
            title="New doc",
            file=SimpleUploadedFile(
                "f.pdf", b"%PDF", content_type="application/pdf"),
        )
        assert doc.status == "PENDING"

    def test_str_returns_title(self, document):
        assert str(document) == document.title

    def test_id_is_uuid(self, document):
        import uuid
        assert isinstance(document.id, uuid.UUID)

    def test_ordered_by_created_at_desc(self, db, user):
        from documents.models import Document

        d1 = Document.objects.create(
            user=user, title="First",
            file=SimpleUploadedFile(
                "a.pdf", b"%PDF", content_type="application/pdf"),
        )
        d2 = Document.objects.create(
            user=user, title="Second",
            file=SimpleUploadedFile(
                "b.pdf", b"%PDF", content_type="application/pdf"),
        )
        qs = list(Document.objects.filter(user=user))
        assert qs[0].id == d2.id  # newest first

    def test_cascade_delete_with_user(self, db, user, document):
        from documents.models import Document

        uid = user.id
        user.delete()
        assert not Document.objects.filter(id=document.id).exists()


@pytest.mark.django_db
class TestQueryModel:

    def test_default_status_is_queued(self, user, document):
        from documents.models import Query

        q = Query.objects.create(
            user=user, document=document, question="Test?"
        )
        assert q.status == "queued"

    def test_id_is_uuid(self, query_obj):
        import uuid
        assert isinstance(query_obj.id, uuid.UUID)

    def test_sources_default_is_empty_list(self, user, document):
        from documents.models import Query

        q = Query.objects.create(
            user=user, document=document, question="Any default?"
        )
        assert q.sources == []

    def test_cascade_delete_with_document(self, db, document, query_obj):
        from documents.models import Query

        qid = query_obj.id
        document.delete()
        assert not Query.objects.filter(id=qid).exists()

    def test_answer_nullable(self, user, document):
        from documents.models import Query

        q = Query.objects.create(
            user=user, document=document, question="Pending?"
        )
        assert q.answer is None
