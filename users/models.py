from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

# 1. Define el Manager personalizado
class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('El Email es obligatorio')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('tipo_usuario', 'admin')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser debe tener is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser debe tener is_superuser=True.')

        return self.create_user(email, password, **extra_fields)

# 2. Modelo de Usuario Base
class CustomUser(AbstractUser):
    username = None  # Eliminamos username
    email = models.EmailField(unique=True)

    class TipoUsuario(models.TextChoices):
        COMUNIDAD = 'comunidad', 'Comunidad Universitaria'
        MANTENIMIENTO = 'mantenimiento', 'Mantenimiento'
        # AGREGAMOS ESTO: Un tipo para admins para evitar errores de perfil
        ADMINISTRADOR = 'admin', 'Administrador'

    tipo_usuario = models.CharField(
        max_length=15,
        choices=TipoUsuario.choices,
        blank=True,
        null=True
    )
    # -------------------------------

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = [] 

    objects = CustomUserManager()

    def __str__(self):
        return self.email

# 3. Modelos de Perfil

class ComunidadUniversitaria(models.Model):
    # 1. Matrícula sigue siendo la LLAVE PRIMARIA (El ID del registro)
    matricula_numeco = models.CharField(max_length=50, primary_key=True)
    
    user = models.OneToOneField(
        CustomUser, 
        on_delete=models.CASCADE, 
        related_name='perfil_comunidad',
        db_column='id_cuenta_usuario' 
    )
    
    estado = models.CharField(max_length=45, blank=True)

    class Meta:
        db_table = 'comunidaduniversitaria'

    def __str__(self):
        # Usamos user.first_name porque hereda de AbstractUser
        return f"{self.user.first_name} ({self.matricula_numeco})"

class Mantenimiento(models.Model):
    # PK manual basada en el DER
    no_economico = models.CharField(max_length=50, primary_key=True)
    
    # Enlace 1-a-1 al usuario base
    user = models.OneToOneField(
        CustomUser, 
        on_delete=models.CASCADE, 
        related_name='perfil_mantenimiento',
        db_column='id_cuenta_usuario'
    )
    
    estado = models.CharField(max_length=45, blank=True)
    area = models.CharField(max_length=45, blank=True)
    reportesresueltos = models.IntegerField(default=0) 
    reportesasignados = models.IntegerField(default=0)
    class Meta:
        db_table = 't_mantenimiento' 
    
    def __str__(self):
        return f"{self.user.first_name} (Manto: {self.no_economico})"