from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated,IsAdminUser, SAFE_METHODS, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import F
from rest_framework.exceptions import ValidationError 
from rest_framework.views import APIView
from django.core.files.storage import FileSystemStorage
from .serializers import ImageUploadSerializer
# 1. Importamos los Modelos 
from .models import (
    Report, 
    Comment, 
    Evidence, 
    Rejection, 
    Revision,
    Category
)

from users.models import ComunidadUniversitaria, Mantenimiento

# 2. Importamos los Serializers
from .serializers import (
    ReportSerializer, 
    CommentSerializer,
    ReportStatusSerializer,
    EvidenceSerializer,
    RejectionSerializer,
    RevisionSerializer,
    EvidenceUrlSerializer,
    CategorySerializer
)

class ReportViewSet(viewsets.ModelViewSet):
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtra los reportes según el tipo de usuario logueado.
        """
        user = self.request.user
        
         # 1. Si es Admin
        if user.is_staff or user.is_superuser:
            #return Report.objects.all()
            return Report.objects.filter(status__in=['PENDIENTE',"EN_REVISION","RECHAZADO"])
        
        # 2. Si es Comunidad Universitaria (Estudiante/Profesor)
        elif hasattr(user, 'perfil_comunidad'):
            # Usamos 'owner' porque así lo definimos en models.py
            return Report.objects.filter(owner=user.perfil_comunidad)
            
        # 3. Si es Personal de Mantenimiento
        elif hasattr(user, 'perfil_mantenimiento'):
            # Usamos 'assigned_to'
            return Report.objects.filter(assigned_to=user.perfil_mantenimiento)
            
        return Report.objects.none()



    
    def perform_create(self, serializer):
        user = self.request.user
        
        # 1. Verificamos si es Comunidad (Alumno/Profesor)
        # Usamos 'perfil_comunidad' que es el related_name correcto
        if hasattr(user, 'perfil_comunidad'):
            perfil = user.perfil_comunidad
            serializer.save(owner=perfil, status='PENDIENTE')
            
        # 2. Verificamos si es Mantenimiento (Por si ellos también reportan)
        elif hasattr(user, 'perfil_mantenimiento'):
            perfil = user.perfil_mantenimiento
            serializer.save(owner=None, status='PENDIENTE')
            
        # 3. Si no tiene perfil, lanzamos error para no crear reportes "huerfanos"
        else:
            print("Error")
            raise ValidationError("No tienes un perfil válido para crear reportes.")
        
    # --- ENDPOINTS EXTRA ---

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        GET /api/reports/me
        Muestra reportes asignados al usuario de mantenimiento actual.
        """
        if not hasattr(request.user, 'perfil_mantenimiento'):
            return Response({"detail": "No eres personal de mantenimiento."}, status=403)
            
        reportes = Report.objects.filter(assigned_to=request.user.perfil_mantenimiento)
        serializer = self.get_serializer(reportes, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def myTasks(self, request):
        """
        GET /api/reports/myTasks
        Tareas pendientes asignadas al trabajador actual.
        """
        if not hasattr(request.user, 'perfil_mantenimiento'):
             return Response({"detail": "No eres personal de mantenimiento."}, status=403)

        # Filtramos 'status' para mostrar solo tareas activas (no resueltas ni rechazadas)
        tasks = Report.objects.filter(
            assigned_to=request.user.perfil_mantenimiento
        ).exclude(status__in=['RESUELTO', 'RECHAZADO'])
        
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)

    # --- ACCIONES SOBRE UN REPORTE ESPECÍFICO ---

    @action(detail=True, methods=['put'])
    def status(self, request, pk=None):
        """
        PUT /api/reports/{id}/status
        """
        report = self.get_object()
        serializer = ReportStatusSerializer(report, data=request.data, partial=True)
        
        if serializer.is_valid():
            nuevo_estado = serializer.validated_data.get('status')
            
            # 1. Guardamos el cambio de estado primero
            serializer.save()
            
            # 2. Si se marca como RESUELTO, actualizamos fecha y contador
            if nuevo_estado == 'RESUELTO':
                report.fechatermino = timezone.now().date()
                report.save()

                if report.assigned_to:
                    report.assigned_to.reportesresueltos = F('reportesresueltos') + 1
                    report.assigned_to.save()
                    
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def evidences(self, request, pk=None):
        """
        POST /api/reports/{id}/evidences/
        Agrega una nueva evidencia (URL) a un reporte existente.
        """
        # 1. Obtenemos el reporte base (ej. ID 15)
        report = self.get_object()
        
        # 2. Instanciamos el serializer con los datos recibidos
        serializer = EvidenceUrlSerializer(data=request.data)
        
        if serializer.is_valid():
            # 3. Guardamos la evidencia vinculándola al reporte encontrado
            evidence_instance = serializer.save(report=report)        
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """
        POST /api/reports/{id}/reject
        """
        report = self.get_object()
        serializer = RejectionSerializer(data=request.data)
        
        if serializer.is_valid():
            # Guardamos también el usuario
            Rejection.objects.create(
                report=report,
                justificacion=serializer.validated_data['justificacion'],
                usuario=request.user
            )
            
            # Lógica de DECREMENTO del contador del técnico asignado (si es que hay uno)
            if report.assigned_to:
                tecnico = report.assigned_to
                tecnico.reportesasignados = F('reportesasignados') - 1
                tecnico.save()

            # Actualizar Reporte
            report.status = 'RECHAZADO'
            report.asignado = False
            report.assigned_to = None
            report.save()
            
            return Response({'status': 'Reporte rechazado correctamente'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['patch'], parser_classes=[MultiPartParser, FormParser])
    def finish_work(self, request, pk=None):
        """
        PATCH /api/reports/{id}/finish_work/
        Finaliza el reporte y crea un registro en la tabla EVIDENCIA con es_resolucion=True.
        """
        report = self.get_object()
        
        # 1. Obtenemos el archivo
        file_obj = request.FILES.get('evidencia_final') # Debe coincidir con Android
        new_status = request.data.get('status')

        if not file_obj:
            return Response({"detail": "Es obligatoria la evidencia fotográfica."}, status=status.HTTP_400_BAD_REQUEST)
        
        if new_status != 'RESUELTO':
            return Response({"detail": "El estado debe ser RESUELTO."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # 2. Guardar la imagen físicamente
            fs = FileSystemStorage()
            # Nombre único: resolution_{idreporte}_{nombre_archivo}
            filename_gen = f"resolution_{report.pk}_{file_obj.name}"
            filename = fs.save(filename_gen, file_obj)
            file_url = fs.url(filename)
            
            # URL completa
            full_url = request.build_absolute_uri(file_url)

            # 3. CREAR EL REGISTRO EN LA TABLA EVIDENCIA
            Evidence.objects.create(
                report=report,
                tipo='IMAGEN',
                url=full_url,          # Aquí guardamos la URL
                es_resolucion=True     # ¡IMPORTANTE! Esto indica que es del técnico
            )

            # 4. Actualizar el Reporte (Solo estado y fecha término)
            report.status = 'RESUELTO'
            report.fechatermino = timezone.now().date()
            report.save()

            # 5. Actualizar contador del Técnico
            if report.assigned_to:
                report.assigned_to.reportesresueltos = F('reportesresueltos') + 1
                report.assigned_to.save()

            return Response({'status': 'Reporte finalizado y evidencia guardada.'}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    @action(detail=True, methods=['post'])
    def comments(self, request, pk=None):
        """
        POST /api/reports/{id}/comments
        """
        report = self.get_object()
        serializer = CommentSerializer(data=request.data)
        
        if serializer.is_valid():
            serializer.save(report=report)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def revision(self, request, pk=None):
        """
        POST /api/reports/{id}/revision
        """
        report = self.get_object()
        serializer = RevisionSerializer(data=request.data)

        if serializer.is_valid():
            Revision.objects.create(
                report=report,
                fechasolicitud=timezone.now().date(),
                motivo=serializer.validated_data.get('motivo', 'Solicitud de revisión'),
                estadorevision='PENDIENTE'
            )
            
            report.status = 'EN_REVISION'
            report.save()
            return Response({'status': 'Enviado a revisión'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class CategoryViewSet(viewsets.ModelViewSet):
    """
    Endpoint para categorías.
    - Lectura (GET): Permitido a cualquier usuario autenticado (Comunidad/Mantenimiento).
    - Escritura (POST, PUT, DELETE): Solo Administradores.
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    
    def get_permissions(self):
        """
        Define permisos según la acción (Método HTTP).
        """
        # Si la solicitud es de lectura (GET, HEAD, OPTIONS)
        if self.request.method in SAFE_METHODS:
            # Cualquier usuario logueado puede ver las categorías
            permission_classes = [AllowAny]
        else:
            # Para crear, editar o borrar (POST, PUT, DELETE) hay que ser Admin
            permission_classes = [IsAdminUser]
            
        return [permission() for permission in permission_classes]
    

class UploadImageView(APIView):
    """
    Endpoint dedicado para subir imágenes.
    Recibe un archivo 'file' y devuelve la URL absoluta del mismo.
    """
    # Estos parsers permiten a Django entender solicitudes de archivos (multipart/form-data)
    parser_classes = (MultiPartParser, FormParser)
    permission_classes = [IsAuthenticated] 

    def post(self, request, *args, **kwargs):
        serializer = ImageUploadSerializer(data=request.data)
        
        if serializer.is_valid():
            # 1. Obtenemos el archivo de la solicitud
            file_obj = request.FILES['file']
            
            # 2. Guardamos el archivo físicamente
            # FileSystemStorage usa MEDIA_ROOT por defecto
            fs = FileSystemStorage() 
            # fs.save guarda el archivo y devuelve el nombre final (maneja duplicados)
            filename = fs.save(file_obj.name, file_obj)
            
            # 3. Obtenemos la URL relativa (ej: /media/foto.jpg)
            file_url = fs.url(filename)
            
            # 4. Construimos la URL completa (ej: http://192.168.x.x:8000/media/foto.jpg)
            full_url = request.build_absolute_uri(file_url)
            
            return Response({
                'url': full_url,
                'filename': filename
            }, status=status.HTTP_201_CREATED)
            
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)