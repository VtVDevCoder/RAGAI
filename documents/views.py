from .models import Document, Query
from .tasks import process_query_task
from .serializers import QueryCreateSerializer, QueryReadSerializer
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .serializers import DocumentSerializer, DocumentUploadSerializer, QuerySerializer  # noqa: E501
from .tasks import process_pdf_document_task
from .services.rag import query_document


class DocumentListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        return DocumentUploadSerializer if self.request.method == 'POST' else DocumentSerializer  # noqa: E501

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        import os
        file = self.request.FILES.get('file')
        if file:
            name, ext = os.path.splitext(file.name)
            file.name = name[:90] + ext
        document = serializer.save(user=self.request.user)
        process_pdf_document_task.delay(str(document.id))

    def create(self, request, *args, **kwargs):
        import os
        file = request.FILES.get('file')
        if file:
            name, ext = os.path.splitext(file.name)
            file.name = (name[:90] + ext)[:100]
        return super().create(request, *args, **kwargs)


class DocumentDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentSerializer

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)


class DocumentQueryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        document = get_object_or_404(Document, id=pk, user=request.user)

        if document.status != 'INDEXED':
            return Response(
                {'detail': f'Document not ready. Status: {document.status}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = QuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = query_document(
            str(document.id), serializer.validated_data['question'])
        return Response(result)


class QueryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        return QueryCreateSerializer if self.request.method == 'POST' else QueryReadSerializer

    def get_queryset(self):
        qs = Query.objects.filter(
            user=self.request.user).select_related('document')
        doc_id = self.request.query_params.get('document')
        if doc_id:
            qs = qs.filter(document_id=doc_id)
        return qs

    def perform_create(self, serializer):
        # Valida que o documento pertence ao usuário e está indexado
        doc = get_object_or_404(
            Document,
            id=serializer.validated_data['document'].id,
            user=self.request.user,
            status='INDEXED',
        )
        query = serializer.save(user=self.request.user, document=doc)
        process_query_task.delay(str(query.id))


class QueryDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QueryReadSerializer

    def get_queryset(self):
        return Query.objects.filter(user=self.request.user).select_related('document')
