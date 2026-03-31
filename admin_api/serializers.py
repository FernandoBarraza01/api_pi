from rest_framework import serializers
from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.models import F

# Importamos modelos de otras apps
from users.models import ComunidadUniversitaria, Mantenimiento
from reports.models import Report 

User = get_user_model()

# -----------------------------------------------------------------------------
# 1. GESTIÓN DE USUARIOS (POST y PUT)
# -----------------------------------------------------------------------------

class AdminUserManageSerializer(serializers.ModelSerializer):
    """
    Serializer para crear y editar usuarios completos (User + Perfil) desde el Admin.
    Maneja POST /api/admin/users y PUT /api/admin/users/{id}
    """
    # Campos para el perfil específico
    identifier = serializers.IntegerField(write_only=True, required=False, help_text="Matrícula o No. Económico (Solo creación)")
    area = serializers.CharField(required=False, allow_blank=True, help_text="Solo para Mantenimiento")
    area_read = serializers.SerializerMethodField()
    estado = serializers.CharField(required=False, default="Activo")
    
    # 1. Agregamos este campo para LEER el dato en el GET
    identifier_read = serializers.SerializerMethodField()
    # Password es opcional en PUT, obligatoria en POST (lo manejamos en validaciones)
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = (
            'id', 'email', 'password', 'first_name', 'last_name', 
            'tipo_usuario', 'identifier', 'area', 'estado', 'is_active','identifier_read','area_read'
        )
        extra_kwargs = {
            'tipo_usuario': {'required': True},
            'email': {'required': True}
        }

    def validate(self, data):
        # Validación: Si es creación, el identifier es obligatorio
        if not self.instance and not data.get('identifier'):
            raise serializers.ValidationError({"identifier": "Este campo es requerido para crear un usuario."})
        
        # Validación de duplicados para identifier (Solo en creación)
        if not self.instance:
            identifier = data.get('identifier')
            tipo = data.get('tipo_usuario')
            if tipo == User.TipoUsuario.COMUNIDAD:
                if ComunidadUniversitaria.objects.filter(matricula_numeco=identifier).exists():
                    raise serializers.ValidationError({"identifier": "Esta matrícula ya existe."})
            elif tipo == User.TipoUsuario.MANTENIMIENTO:
                if Mantenimiento.objects.filter(no_economico=identifier).exists():
                    raise serializers.ValidationError({"identifier": "Este No. Económico ya existe."})

        return data
    # 2. Lógica para obtener el dato según el tipo de usuario
   
    def get_identifier_read(self, obj):
        # 1. Convertimos el tipo de usuario a mayúsculas para comparar de forma segura
        tipo = str(obj.tipo_usuario).upper()

        # 2. Comparamos
        if tipo == 'MANTENIMIENTO' and hasattr(obj, 'perfil_mantenimiento'):
            return str(obj.perfil_mantenimiento.no_economico)
            
        elif tipo == 'COMUNIDAD' and hasattr(obj, 'perfil_comunidad'):
            return str(obj.perfil_comunidad.matricula_numeco)
            
        return None
    
    # 3. MÉTODO PARA OBTENER EL ÁREA
    def get_area_read(self, obj):
        # Convertimos a mayúsculas por seguridad
        tipo = str(obj.tipo_usuario).upper()

        # Si es de mantenimiento, sacamos el área de su perfil
        if tipo == 'MANTENIMIENTO' and hasattr(obj, 'perfil_mantenimiento'):
            return obj.perfil_mantenimiento.area
        
        # Si es comunidad o admin, no tienen área
        return None

    @transaction.atomic
    def create(self, validated_data):
        # 1. Extraer datos del perfil
        identifier = validated_data.pop('identifier')
        area = validated_data.pop('area', '')
        estado = validated_data.pop('estado', 'Activo')
        password = validated_data.pop('password')
        tipo_usuario = validated_data.get('tipo_usuario')

        # 2. Crear Usuario Base
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()

        # 3. Crear Perfil según tipo
        if tipo_usuario == User.TipoUsuario.COMUNIDAD:
            ComunidadUniversitaria.objects.create(
                user=user,
                matricula_numeco=identifier,
                estado=estado
            )
        elif tipo_usuario == User.TipoUsuario.MANTENIMIENTO:
            Mantenimiento.objects.create(
                user=user,
                no_economico=identifier, # La PK es manual
                area=area,
                estado=estado
            )
        
        return user

    @transaction.atomic
    def update(self, instance, validated_data):
        # 1. Actualizar datos del Usuario Base
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.email = validated_data.get('email', instance.email)
        instance.is_active = validated_data.get('is_active', instance.is_active)
        
        # Si mandaron password, la actualizamos
        password = validated_data.get('password')
        if password:
            instance.set_password(password)
        
        instance.save()

        # 2. Actualizar datos del Perfil
        area = validated_data.get('area')
        estado = validated_data.get('estado')

        if instance.tipo_usuario == User.TipoUsuario.MANTENIMIENTO:
            try:
                perfil = instance.perfil_mantenimiento
                if area is not None: perfil.area = area
                if estado is not None: perfil.estado = estado
                perfil.save()
            except Mantenimiento.DoesNotExist:
                pass # Manejar error si no tiene perfil creado

        elif instance.tipo_usuario == User.TipoUsuario.COMUNIDAD:
            try:
                perfil = instance.perfil_comunidad
                if estado is not None: perfil.estado = estado
                perfil.save()
            except ComunidadUniversitaria.DoesNotExist:
                pass

        return instance


# -----------------------------------------------------------------------------
# 2. ASIGNACIÓN DE REPORTES (PUT)
# -----------------------------------------------------------------------------

class ReportAssignSerializer(serializers.ModelSerializer):
    """
    Serializer para asignar un reporte a un personal de mantenimiento.
    Endpoint: PUT /api/reports/{id}/assign
    """
    # Recibimos el No. Económico, no el ID de usuario
    assigned_to_id = serializers.IntegerField(write_only=True, required=True, help_text="No. Económico del técnico")
    
    class Meta:
        model = Report
        fields = ('idreporte', 'assigned_to_id', 'status') 
        read_only_fields = ('idreporte', 'status')

    def validate_assigned_to_id(self, value):
        # Verificar que el técnico existe en la tabla Mantenimiento
        if not Mantenimiento.objects.filter(no_economico=value).exists():
            raise serializers.ValidationError("No existe personal de mantenimiento con este No. Económico.")
        return value

    def update(self, instance, validated_data):
        no_economico = validated_data.get('assigned_to_id')
        
        # Obtener la instancia del técnico
        tecnico = Mantenimiento.objects.get(no_economico=no_economico)
        
        # Actualizar reporte
        instance.assigned_to = tecnico
        # Lógica de negocio: Al asignar, cambiamos el estado automáticamente
        # Por ejemplo: de PENDIENTE a EN_REVISION o ASIGNADO
        if instance.status == 'PENDIENTE' or instance.status == 'RECHAZADO' or instance.status == 'EN_REVISION':
             instance.status = 'ASIGNADO' 
             instance.asignado= True
             tecnico.reportesasignados = F('reportesasignados') + 1
             tecnico.save()
        
        instance.save()
        return instance


# -----------------------------------------------------------------------------
# 3. ESTADÍSTICAS (GET)
# -----------------------------------------------------------------------------

class DashboardStatsSerializer(serializers.Serializer):
    """
    Serializer de solo lectura para el dashboard.
    No está atado a un modelo específico, sino que agrupa datos.
    Endpoint: GET /api/stats
    """
    total_users = serializers.IntegerField()
    total_reports = serializers.IntegerField()
    reports_pending = serializers.IntegerField()
    reports_resolved = serializers.IntegerField()