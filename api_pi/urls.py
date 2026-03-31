from django.contrib import admin
from django.urls import path,include
from django.conf import settings             
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls), # El panel web
    
    # API de Usuarios
    path('api/users/', include('users.urls')), 
    path('api/auth/', include('users.urls')),
    
    # API de Reportes
    path('api/', include('reports.urls')),

    # API de Admin 
    path('api/admin/', include('admin_api.urls')),
]
# Permite ver los archivos de la carpeta media mientras estás en modo DEBUG (Desarrollo)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)