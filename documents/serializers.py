from .models import Document, Query
from rest_framework import serializers
from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['id', 'title', 'status', 'page_count',
                  'chunk_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'page_count',
                            'chunk_count', 'created_at', 'updated_at']


class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['title', 'file']


class QuerySerializer(serializers.Serializer):
    question = serializers.CharField(min_length=3, max_length=500)


class QueryCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Query
        fields = ['id', 'document', 'question', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']


class QueryReadSerializer(serializers.ModelSerializer):
    doc_title = serializers.CharField(source='document.title', read_only=True)

    class Meta:
        model = Query
        fields = ['id', 'document', 'doc_title', 'question', 'answer',
                  'sources', 'status', 'created_at', 'updated_at']
        read_only_fields = fields
