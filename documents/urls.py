from django.urls import path
from . import views

urlpatterns = [
    # documentos existentes
    path('', views.DocumentListCreateView.as_view(), name='document-list-create'),
    path('<uuid:pk>/', views.DocumentDetailView.as_view(), name='document-detail'),
    path('<uuid:pk>/query/', views.DocumentQueryView.as_view(),
         name='document-query'),
]
