from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from rest_framework import filters

# Importamos modelos
from users.models import CustomUser, Mantenimiento
from reports.models import Report

# Importamos serializers
from .serializers import (
    AdminUserManageSerializer, 
    ReportAssignSerializer, 
    DashboardStatsSerializer
)

User = get_user_model()

class AdminUserListView(generics.ListAPIView):
    """
    GET /api/admin/users/
    Devuelve la lista de todos los usuarios.
    """
    queryset = User.objects.select_related('perfil_mantenimiento', 'perfil_comunidad').all().order_by('-date_joined')
    serializer_class = AdminUserManageSerializer
    permission_classes = [IsAdminUser]
    
    filter_backends = [filters.SearchFilter]
    search_fields = ['email', 'first_name', 'last_name', 'perfil_mantenimiento__no_economico', 'perfil_comunidad__matricula_numeco']

# -----------------------------------------------------------------------------
# 1. GESTIÓN DE USUARIOS (ADMIN)
# -----------------------------------------------------------------------------

class AdminUserCreateView(generics.CreateAPIView):
    """
    POST /api/admin/users
    Crea un usuario (Comunidad o Mantenimiento) y su perfil asociado.
    """
    queryset = User.objects.all()
    serializer_class = AdminUserManageSerializer
    permission_classes = [IsAdminUser]

class AdminUserUpdateView(generics.RetrieveUpdateAPIView):
    """
    PUT /api/admin/users/{id}
    Edita un usuario existente.
    """
    queryset = User.objects.all()
    serializer_class = AdminUserManageSerializer
    lookup_field = 'id'

# -----------------------------------------------------------------------------
# 2. ASIGNACIÓN DE REPORTES
# -----------------------------------------------------------------------------

class ReportAssignView(generics.UpdateAPIView):
    """
    PUT /api/reports/{id}/assign
    Asigna un técnico (por No. Económico) a un reporte específico.
    """
    queryset = Report.objects.all()
    serializer_class = ReportAssignSerializer
    lookup_field = 'idreporte'
    lookup_url_kwarg = 'id'
    permission_classes = [IsAdminUser]

# -----------------------------------------------------------------------------
# 3. ESTADÍSTICAS (DASHBOARD)
# -----------------------------------------------------------------------------

class DashboardStatsView(views.APIView):
    """
    GET /api/stats
    Devuelve contadores para el dashboard administrativo.
    """

    def get(self, request):
        # 1. Calcular datos
        stats_data = {
            'total_users': User.objects.count(),
            'total_reports': Report.objects.count(),
            'reports_pending': Report.objects.filter(status='PENDIENTE').count(),
            'reports_resolved': Report.objects.filter(status='RESUELTO').count(),
        }

        # 2. Pasarlos por el serializer para validar formato
        serializer = DashboardStatsSerializer(data=stats_data)
        serializer.is_valid(raise_exception=True)

        return Response(serializer.data)