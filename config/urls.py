from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from documents import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('users.urls')),
    path('api/documents/', include('documents.urls')),
    path('api/queries/', views.QueryListCreateView.as_view(),
         name='query-list-create'),
    path('api/queries/<uuid:pk>/',
         views.QueryDetailView.as_view(), name='query-detail'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
