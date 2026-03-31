from rest_framework import serializers
from django.contrib.auth import password_validation
from django.db import transaction
from .models import CustomUser, ComunidadUniversitaria, Mantenimiento

class UserRegisterSerializer(serializers.ModelSerializer):
    """
    Serializer para el endpoint POST /api/users/register
    Ahora maneja la creación del usuario base Y su perfil asociado.
    """
    # Campo extra para recibir la matrícula o el no. económico
    identifier = serializers.CharField(write_only=True, required=True, help_text="Matrícula o Número Económico")
    area = serializers.CharField(write_only=True, required=False, allow_blank=True, default="General")

    class Meta:
        model = CustomUser
        # Agregamos 'tipo_usuario' y el campo extra 'identifier'
        fields = ('id', 'email', 'password', 'first_name', 'last_name', 'tipo_usuario', 'identifier','area')
        extra_kwargs = {
            'password': {'write_only': True},
            'tipo_usuario': {'required': True} # Hacemos obligatorio elegir el tipo
        }

    def validate_password(self, value):
        password_validation.validate_password(value, self.instance)
        return value

    def validate(self, data):
        """
        Validación personalizada para asegurar que el ID no exista ya en los perfiles.
        """
        identifier = data.get('identifier')
        tipo = data.get('tipo_usuario')

        if tipo == CustomUser.TipoUsuario.COMUNIDAD:
            if ComunidadUniversitaria.objects.filter(matricula_numeco=identifier).exists():
                raise serializers.ValidationError({"identifier": "Esta matrícula ya está registrada."})
        elif tipo == CustomUser.TipoUsuario.MANTENIMIENTO:
            if Mantenimiento.objects.filter(no_economico=identifier).exists():
                raise serializers.ValidationError({"identifier": "Este número económico ya está registrado."})
        
        return data

    def create(self, validated_data):
        # Extraemos el identificador y el tipo para usarlos aparte
        identifier = validated_data.pop('identifier')
        # 3. Extraer el área recibida. Si no viene, usa 'General' por defecto.
        area_input = validated_data.pop('area', 'General')
        tipo_usuario = validated_data.get('tipo_usuario')
        password = validated_data.pop('password')

        # Usamos transaction.atomic para que si falla el perfil, no se cree el usuario
        with transaction.atomic():
            # 1. Crear Usuario Base
            user = CustomUser.objects.create(**validated_data)
            user.set_password(password)
            user.save()

            # 2. Crear el Perfil correspondiente según el tipo
            if tipo_usuario == CustomUser.TipoUsuario.COMUNIDAD:
                ComunidadUniversitaria.objects.create(
                    user=user,
                    matricula_numeco=identifier,
                    estado='Activo'
                )
            elif tipo_usuario == CustomUser.TipoUsuario.MANTENIMIENTO:
                Mantenimiento.objects.create(
                    user=user,
                    no_economico=identifier,
                    # 4. Usar la variable area_input en lugar del texto fijo 'General'
                    area=area_input,
                    estado='Activo'
                )
            
            return user

class UserDetailSerializer(serializers.ModelSerializer):
    """
    Serializer para /api/users/me 
    Devuelve los datos del usuario y su ID específico (Matrícula o No. Económico).
    """
    profile_id = serializers.SerializerMethodField()
    profile_data = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'first_name', 'last_name', 'tipo_usuario', 'profile_id', 'profile_data')

    def get_profile_id(self, obj):
        # Retorna la matrícula o el no. económico según el tipo
        if obj.tipo_usuario == CustomUser.TipoUsuario.COMUNIDAD:
            if hasattr(obj, 'perfil_comunidad'):
                return obj.perfil_comunidad.matricula_numeco
        elif obj.tipo_usuario == CustomUser.TipoUsuario.MANTENIMIENTO:
            if hasattr(obj, 'perfil_mantenimiento'):
                return obj.perfil_mantenimiento.no_economico
        return None

    def get_profile_data(self, obj):
        # Retorna datos extra del perfil (como el área o tipo de comunidad)
        if obj.tipo_usuario == CustomUser.TipoUsuario.COMUNIDAD and hasattr(obj, 'perfil_comunidad'):
            return {
                'tipo': obj.perfil_comunidad.comunidad_tipo,
                'estado': obj.perfil_comunidad.estado
            }
        elif obj.tipo_usuario == CustomUser.TipoUsuario.MANTENIMIENTO and hasattr(obj, 'perfil_mantenimiento'):
            return {
                'area': obj.perfil_mantenimiento.area,
                'estado': obj.perfil_mantenimiento.estatus
            }
        return None

class LoginSerializer(serializers.Serializer):
    """
    Serializer para login. Se mantiene igual, ya que usamos email.
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

class ResetPasswordSerializer(serializers.Serializer):
    """
    Se mantiene igual.
    """
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        password_validation.validate_password(value)
        return value

class ForgotPasswordSerializer(serializers.Serializer):
    """
    Se mantiene igual.
    """
    email = serializers.EmailField()