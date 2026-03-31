from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ReportViewSet, CategoryViewSet, UploadImageView

router = DefaultRouter()
router.register(r'reports', ReportViewSet, basename='report')
router.register(r'categories', CategoryViewSet, basename='category') 
urlpatterns = [
    path('', include(router.urls)),
    # RUTA PARA SUBIR IMÁGENES
    path('upload/', UploadImageView.as_view(), name='image-upload'),
]