# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.contrib.gis.db import models


class Categoria(models.Model):
    idcategoria = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=45)

    class Meta:
        managed = False
        db_table = 'categoria'


class Comentario(models.Model):
    idcomentario = models.AutoField(primary_key=True)
    texto = models.CharField(max_length=45)
    reporte_idreporte = models.ForeignKey('Reporte', models.DO_NOTHING, db_column='reporte_idreporte')

    class Meta:
        managed = False
        db_table = 'comentario'


class Comunidaduniversitaria(models.Model):
    matricula_numeco = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=45)
    apellidos = models.CharField(max_length=45)
    correo_electronico = models.CharField(unique=True, max_length=45)
    contrasena = models.CharField(max_length=45)
    estado = models.CharField(max_length=45, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'comunidaduniversitaria'


class Estadistica(models.Model):
    idestadistica = models.AutoField(primary_key=True)
    totalreportes = models.IntegerField(blank=True, null=True)
    reportespendientes = models.IntegerField(blank=True, null=True)
    reportesproceso = models.IntegerField(blank=True, null=True)
    reportesresueltos = models.IntegerField(blank=True, null=True)
    reportesrechazados = models.IntegerField(blank=True, null=True)
    fecharegistro = models.DateField()

    class Meta:
        managed = False
        db_table = 'estadistica'


class EstadisticaHasReporte(models.Model):
    pk = models.CompositePrimaryKey('idestadistica', 'reporte_idreporte')
    idestadistica = models.ForeignKey(Estadistica, models.DO_NOTHING, db_column='idestadistica')
    reporte_idreporte = models.ForeignKey('Reporte', models.DO_NOTHING, db_column='reporte_idreporte')

    class Meta:
        managed = False
        db_table = 'estadistica_has_reporte'


class Evidencia(models.Model):
    idevidencia = models.AutoField(primary_key=True)
    tipo = models.CharField(max_length=45, blank=True, null=True)
    url = models.CharField(max_length=45)
    es_resolucion = models.BooleanField(blank=True, null=True)
    fechasubida = models.DateField()
    reporte_idreporte = models.ForeignKey('Reporte', models.DO_NOTHING, db_column='reporte_idreporte')

    class Meta:
        managed = False
        db_table = 'evidencia'


class Rechazoasignacion(models.Model):
    idrechazoasignacion = models.AutoField(primary_key=True)
    fecharechazo = models.DateField()
    justificacion = models.CharField(max_length=45, blank=True, null=True)
    reporte_idreporte = models.ForeignKey('Reporte', models.DO_NOTHING, db_column='reporte_idreporte')

    class Meta:
        managed = False
        db_table = 'rechazoasignacion'


class Reporte(models.Model):
    idreporte = models.AutoField(primary_key=True)
    asignado = models.BooleanField(blank=True, null=True)
    titulo = models.CharField(max_length=45)
    fechainicio = models.DateField()
    ubicacion = models.CharField(max_length=45)
    descripcion = models.CharField(max_length=45, blank=True, null=True)
    evidencia = models.CharField(max_length=45, blank=True, null=True)
    coordenadas = models.GeometryField(srid=0, blank=True, null=True)
    estado = models.CharField(max_length=45, blank=True, null=True)
    fechatermino = models.DateField(blank=True, null=True)
    categoria_idcategoria = models.ForeignKey(Categoria, models.DO_NOTHING, db_column='categoria_idcategoria')
    mantenimiento_no_economico = models.ForeignKey('TMantenimiento', models.DO_NOTHING, db_column='mantenimiento_no_economico', blank=True, null=True)
    comunidaduniversitaria_matricula = models.ForeignKey(Comunidaduniversitaria, models.DO_NOTHING, db_column='comunidaduniversitaria_matricula', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'reporte'


class Revisionreporte(models.Model):
    idrevisionreporte = models.AutoField(primary_key=True)
    fechasolicitud = models.DateField()
    motivo = models.CharField(max_length=45, blank=True, null=True)
    estadorevision = models.CharField(max_length=45)
    reporte_idreporte = models.ForeignKey(Reporte, models.DO_NOTHING, db_column='reporte_idreporte')

    class Meta:
        managed = False
        db_table = 'revisionreporte'


class TMantenimiento(models.Model):
    no_economico = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=45)
    apellidos = models.CharField(max_length=45)
    contrasena = models.CharField(max_length=45)
    estado = models.CharField(max_length=45, blank=True, null=True)
    area = models.CharField(max_length=45, blank=True, null=True)
    reportesasignados = models.IntegerField(blank=True, null=True)
    reportesresueltos = models.IntegerField(blank=True, null=True)
    reputacion = models.FloatField(blank=True, null=True)
    calificacionacum = models.BigIntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 't_mantenimiento'
