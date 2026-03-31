# # from django.urls import path, include
# # from rest_framework.routers import DefaultRouter
# # from .views import AdminUserViewSet, AdminReportViewSet

# # router = DefaultRouter()
# # router.register(r'users', AdminUserViewSet, basename='admin-user')
# # router.register(r'reports', AdminReportViewSet, basename='admin-report')

# # urlpatterns = [
# #     path('', include(router.urls)),
# # ]

# from django.urls import path
# from .views import (
#     AdminUserCreateView, 
#     AdminUserUpdateView, 
#     ReportAssignView, 
#     DashboardStatsView
# )

# urlpatterns = [
#     # Gestión de Usuarios
#     path('users/', AdminUserCreateView.as_view(), name='admin-user-create'),
#     path('users/<int:id>/', AdminUserUpdateView.as_view(), name='admin-user-update'),

#     # Asignación de Reportes
#     # Nota: El <int:id> aquí es el ID del REPORTE
#     path('reports/<int:id>/assign/', ReportAssignView.as_view(), name='report-assign'),

#     # Dashboard
#     path('stats/', DashboardStatsView.as_view(), name='admin-stats'),
# ]

from django.urls import path
from .views import (
    AdminUserCreateView, 
    AdminUserUpdateView, 
    ReportAssignView, 
    DashboardStatsView,
    AdminUserListView  # <--- 1. IMPORTANTE: Agrega esta importación
)

urlpatterns = [
    # --- GESTIÓN DE USUARIOS ---
    
    # GET api/admin/users/ -> Devuelve la lista de usuarios
    path('users/', AdminUserListView.as_view(), name='admin-user-list'),

    # POST api/admin/users/create/ -> Crea un nuevo usuario
    path('users/create/', AdminUserCreateView.as_view(), name='admin-user-create'),

    # PUT api/admin/users/{id}/ -> Edita un usuario existente
    path('users/<int:id>/', AdminUserUpdateView.as_view(), name='admin-user-update'),


    # --- GESTIÓN DE REPORTES ---
    
    # PUT api/admin/reports/{id}/assign/ -> Asigna técnico
    path('reports/<int:id>/assign/', ReportAssignView.as_view(), name='report-assign'),

    # --- DASHBOARD ---
    
    # GET api/admin/stats/ -> Estadísticas
    path('stats/', DashboardStatsView.as_view(), name='admin-stats'),
]