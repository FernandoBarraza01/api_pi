from django.db import models
from django.contrib.gis.db import models as gis_models
from users.models import ComunidadUniversitaria, Mantenimiento
from django.conf import settings

# 1. Categoria
class Category(models.Model):
    idcategoria = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=45)

    class Meta:
        db_table = 'categoria'
        managed = True

    def __str__(self):
        return self.nombre

# 2. Report 
class Report(models.Model):
    STATUS_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('ASIGNADO', 'Asignado'),   # Cuando el admin se lo asigna a un técnico (mantenimiento)
        ('ACEPTADO', 'Aceptado'),   # Cuando el técnico acepta
        ('EN_PROCESO', 'En Proceso'), 
        ('EN_REVISION', 'En Revisión'),
        ('RECHAZADO', 'Rechazado'),
        ('APROBADO', 'Aprobado'),
        ('RESUELTO', 'Resuelto'),
    ]

    idreporte = models.AutoField(primary_key=True)
    titulo = models.CharField(max_length=255)
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    # Mapeamos los campos a como se llaman en SQL
    created_at = models.DateField(auto_now_add=True, db_column='fechainicio') 
    fechatermino = models.DateField(blank=True, null=True)
    ubicacion = models.CharField(max_length=145)
    coordenadas = gis_models.PointField(srid=4326)
    
    status = models.CharField(max_length=45, choices=STATUS_CHOICES, default='PENDIENTE', db_column='estado')
    asignado = models.BooleanField(default=False)

    # Relaciones
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        db_column='categoria_idcategoria'
    )

    owner = models.ForeignKey(
        ComunidadUniversitaria, 
        on_delete=models.CASCADE, 
        db_column='comunidaduniversitaria_matricula',
        related_name='reports_owned'
    )

    assigned_to = models.ForeignKey(
        Mantenimiento, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        db_column='mantenimiento_no_economico',
        related_name='reports_assigned'
    )

    evidencia_principal = models.CharField(max_length=500, blank=True, null=True, db_column='evidencia')

    class Meta:
        db_table = 'reporte'
        #db_table = 'reporte' # Conecta con tabla SQL 'reporte'
        managed = True

    def __str__(self):
        return f"{self.titulo} ({self.status})"

# 3. Evidence
class Evidence(models.Model):
    TIPO_CHOICES = [
        ('AUDIO', 'Audio'),
        ('VIDEO', 'Video'),
        ('IMAGEN', 'Imagen'),
    ]
    
    idevidencia = models.AutoField(primary_key=True)
    tipo = models.CharField(max_length=45, choices=TIPO_CHOICES, blank=True, null=True) 
    url = models.CharField(max_length=500) 
    es_resolucion = models.BooleanField(default=False)
    fechasubida = models.DateField(auto_now_add=True)
    
    report = models.ForeignKey(
        Report, 
        on_delete=models.CASCADE, 
        db_column='reporte_idreporte',
        related_name='evidences'
    )

    class Meta:
        db_table = 'evidencia'
        managed = True

# 4. Comment
class Comment(models.Model):
    idcomentario = models.AutoField(primary_key=True)
    text = models.CharField(max_length=45, db_column='texto')
    
    report = models.ForeignKey(
        Report, 
        on_delete=models.CASCADE, 
        db_column='reporte_idreporte',
        related_name='comments'
    )

    class Meta:
        db_table = 'comentario'
        managed = True

# 5. RechazoAsignacion
class Rejection(models.Model):
    idrechazoasignacion = models.AutoField(primary_key=True)
    fecharechazo = models.DateField(auto_now_add=True)
    justificacion = models.CharField(max_length=45, blank=True, null=True)
    
    report = models.ForeignKey(
        Report, 
        on_delete=models.CASCADE, 
        db_column='reporte_idreporte'
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, # Apunta a la tabla de usuarios (CustomUser)
        on_delete=models.SET_NULL, # Si borran al admin, el historial queda (sin nombre, pero queda)
        null=True,
        blank=True,
        db_column='usuario_id'
    )
    class Meta:
        db_table = 'rechazoasignacion'
        managed = True

# 6. RevisionReporte
class Revision(models.Model):
    idrevisionreporte = models.AutoField(primary_key=True)
    fechasolicitud = models.DateField(auto_now_add=True)
    motivo = models.CharField(max_length=255, blank=True, null=True)
    estadorevision = models.CharField(max_length=45)
    
    report = models.ForeignKey(
        Report, 
        on_delete=models.CASCADE, 
        db_column='reporte_idreporte',
        related_name='revisions'
    )

    class Meta:
        db_table = 'revisionreporte'
        managed = True