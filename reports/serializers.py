from rest_framework import serializers
from drf_extra_fields.geo_fields import PointField as DRFPointField
from .models import (
    Report, 
    Comment, 
    Evidence, 
    Rejection, 
    Category,
    Revision
)
from users.models import ComunidadUniversitaria, Mantenimiento

# -----------------------------------------------------------------------------
# SERIALIZERS AUXILIARES
# -----------------------------------------------------------------------------
class ImageUploadSerializer(serializers.Serializer):
    # Solo necesitamos un campo para recibir el archivo
    file = serializers.ImageField(required=True)
    
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['idcategoria', 'nombre']

class CreadorInfoSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()
    email = serializers.ReadOnlyField(source='user.email')
    
    class Meta:
        model = ComunidadUniversitaria
        fields = ['matricula_numeco', 'nombre_completo', 'email']
        
    def get_nombre_completo(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"

class MantenimientoInfoSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()
    
    class Meta:
        model = Mantenimiento
        fields = ['no_economico', 'area', 'nombre_completo']
        
    def get_nombre_completo(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"

# -----------------------------------------------------------------------------
# SERIALIZER PRINCIPAL
# -----------------------------------------------------------------------------

class ReportSerializer(serializers.ModelSerializer):

    evidencia_principal = serializers.SerializerMethodField()
    # 1. CAMPOS DE LECTURA (OUTPUT - Lo que se ve en el JSON)
    category_info = CategorySerializer(source='category', read_only=True)
    creado_por = CreadorInfoSerializer(source='owner', read_only=True)
    asignado_a = MantenimientoInfoSerializer(source='assigned_to', read_only=True)
    coordenadas = DRFPointField(write_only=True)
    fechainicio = serializers.ReadOnlyField(source='created_at')
    estado = serializers.ReadOnlyField(source='status')
    justificacion_rechazo = serializers.SerializerMethodField()
    rechazado_por_nombre = serializers.SerializerMethodField()
    evidencia_resolucion = serializers.SerializerMethodField()
    motivo_revision = serializers.SerializerMethodField()
    
    latitud = serializers.SerializerMethodField()
    longitud = serializers.SerializerMethodField()

    # 2. CAMPOS DE ESCRITURA (INPUT - Lo que se envía en el POST)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True
    )
    
    evidencia_url = serializers.URLField(write_only=True, required=True)
    evidencia_tipo = serializers.ChoiceField(
        choices=['AUDIO', 'VIDEO', 'IMAGEN'], 
        write_only=True, 
        required=True
    )

    class Meta:
        model = Report
        # 3. LISTA EXACTA DE CAMPOS A MOSTRAR
        fields = [
            'idreporte',           
            'titulo',
            'descripcion',
            'ubicacion',
            'coordenadas',
            'estado',              
            'fechainicio',         
            'fechatermino',
            'asignado',            
            'evidencia_principal',
            'evidencia_resolucion',
            'creado_por',          
            'asignado_a',          
            'category_info',       
            'category_id',
            'evidencia_url',
            'motivo_revision',
            'evidencia_tipo','justificacion_rechazo',
            'rechazado_por_nombre' ,'latitud',
            'longitud'        
        ]
        read_only_fields = ['idreporte', 'fechainicio', 'estado', 'asignado', 'fechatermino', 'creado_por', 'asignado_a', 'evidencia_principal']
    
    def get_evidencia_principal(self, obj):
        # Buscamos en la tabla Evidence relacionada a este reporte.
        # Filtramos 'es_resolucion=False' para obtener la foto del problema, no la de la solución.
        evidence = obj.evidences.filter(es_resolucion=False).first()
        
        if evidence:
            return evidence.url  # Esto devuelve "/media/evidencias/foto.jpg"
        
        # Si no encuentra nada en la tabla Evidence, devolvemos lo que tenga el campo por defecto o None
        return obj.evidencia_principal
    def get_evidencia_resolucion(self, obj):
        # Buscamos evidencias marcadas como 'es_resolucion=True'
        evidence = obj.evidences.filter(es_resolucion=True).last()
        if evidence:
            return evidence.url
        return None
    def get_motivo_revision(self, obj):
        if obj.status == 'EN_REVISION':
            # Buscamos la última revisión asociada
            rev = obj.revisions.last()
            return rev.motivo if rev else None
        return None
        # 3. SOBRESCRIBIMOS EL MÉTODO CREATE
    def create(self, validated_data):
        # A. Extraemos la URL y la sacamos de los datos del reporte
        url_evidencia = validated_data.pop('evidencia_url')
        tipo_evidencia = validated_data.pop('evidencia_tipo')       
       

        # B. Creamos el Reporte primero
        report = Report.objects.create(**validated_data)

        # C. Creamos la Evidencia vinculada al Reporte
        nueva_evidencia = Evidence.objects.create(
            url=url_evidencia,
            report=report,
            tipo=tipo_evidencia, 
            es_resolucion=False
        )

        # D. Actualizamos el Reporte con el ID de la Evidencia
        # Como el modelo define 'evidencia_principal' como CharField, lo convertimos a string
        report.evidencia_principal = str(nueva_evidencia.idevidencia)
        report.save()

        return report
    
    def get_justificacion_rechazo(self, obj):
        """
        Busca el último registro en la tabla de rechazos para este reporte.
        """
        if obj.status == 'RECHAZADO':
            # Buscamos el rechazo asociado al reporte.
            # Usamos .last() por si ha sido rechazado varias veces, tomamos el más reciente.
            rechazo = Rejection.objects.filter(report=obj).last()
            if rechazo:
                return rechazo.justificacion
        return None

    def get_rechazado_por_nombre(self, obj):
        """
        Devuelve el nombre real del usuario que rechazó el reporte.
        """
        if obj.status == 'RECHAZADO':
            # Buscamos el último rechazo
            rechazo = Rejection.objects.filter(report=obj).last()
            
            # Verificamos si existe el rechazo Y si tiene un usuario asociado
            if rechazo and rechazo.usuario:
                # Retornamos "Nombre Apellido"
                return f"{rechazo.usuario.first_name} {rechazo.usuario.last_name}"
            
            # Fallback por si es un rechazo antiguo sin usuario guardado
            return "Administración"
            
        return None
    
    def get_latitud(self, obj):
        # En PostGIS, 'y' es la latitud
        return obj.coordenadas.y if obj.coordenadas else None

    def get_longitud(self, obj):
        # En PostGIS, 'x' es la longitud
        return obj.coordenadas.x if obj.coordenadas else None
# -----------------------------------------------------------------------------
# OTROS SERIALIZERS
# -----------------------------------------------------------------------------

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['idcomentario', 'text', 'report']
        read_only_fields = ['report']

class EvidenceSerializer(serializers.ModelSerializer):
    archivo = serializers.FileField(write_only=True, required=False)
    class Meta:
        model = Evidence
        fields = ['idevidencia', 'tipo', 'url', 'archivo', 'es_resolucion', 'fechasubida', 'report']
        read_only_fields = ['report', 'fechasubida']
    
    def create(self, validated_data):
        archivo = validated_data.pop('archivo', None)
        instance = super().create(validated_data)
        if archivo:
            instance.url = f"/media/evidencias/{archivo.name}" 
            instance.save()
        return instance

class RejectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rejection
        fields = ['justificacion']

class ReportStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ['status']

class RevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Revision
        fields = ['motivo']


class EvidenceUrlSerializer(serializers.ModelSerializer):
    # Validamos explícitamente las opciones
    tipo = serializers.ChoiceField(choices=['AUDIO', 'VIDEO', 'IMAGEN'], required=True)
    url = serializers.URLField(required=True)
    # Campo para marcar si esta evidencia resuelve el problema
    es_resolucion = serializers.BooleanField(default=True)

    class Meta:
        model = Evidence
        fields = ['idevidencia', 'tipo', 'url', 'es_resolucion', 'fechasubida']
        read_only_fields = ['fechasubida']