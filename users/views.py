from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.core.mail import send_mail
from django.conf import settings
from django.utils.crypto import get_random_string

# Importar modelo y serializers
from .models import CustomUser
from .serializers import (
    UserRegisterSerializer, 
    UserDetailSerializer, 
    LoginSerializer, 
    ResetPasswordSerializer,
    ForgotPasswordSerializer
)

class RegisterView(APIView):
    """
    Endpoint: POST /api/users/register
    Crea un nuevo usuario y su perfil asociado (Comunidad o Mantenimiento).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            try:
                user = serializer.save()
                token, created = Token.objects.get_or_create(user=user)
                
                return Response({
                    'user': serializer.data, # Nota: esto devuelve los datos base sin el ID perfil (write_only)
                    'token': token.key,
                    'message': 'Usuario creado exitosamente'
                }, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response(
                    {'error': f'Error al crear el perfil: {str(e)}'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    """
    Endpoint: POST /api/auth/login
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        user = authenticate(request, username=email, password=password)
        
        if not user:
             user = authenticate(request, email=email, password=password)

        if not user:
            return Response({'error': 'Credenciales inválidas'}, status=status.HTTP_401_UNAUTHORIZED)

        token, created = Token.objects.get_or_create(user=user)
        
        # Devuelve datos básicos del usuario para el frontend, además del token
        return Response({
            'token': token.key,
            'email': user.email,
            'tipo_usuario': user.tipo_usuario
        }, status=status.HTTP_200_OK)

class LogoutView(APIView):
    """
    Endpoint: POST /api/auth/logout
    """
    def post(self, request):
        try:
            request.user.auth_token.delete()
        except (AttributeError, Token.DoesNotExist):
            pass
        return Response({'message': 'Sesión cerrada exitosamente'}, status=status.HTTP_200_OK)

class UserMeView(APIView):
    """
    Endpoint: GET, PUT, DELETE /api/users/me
    """
    permission_classes = [IsAuthenticated] 

    def get(self, request):
        """Devuelve los datos del usuario actual incluyendo su perfil"""
        serializer = UserDetailSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request):
        """Actualiza los datos BASE del usuario (nombre, apellido)"""
        serializer = UserDetailSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        """Elimina la cuenta del usuario actual"""
        request.user.delete()
        return Response({'message': 'Usuario eliminado exitosamente'}, status=status.HTTP_204_NO_CONTENT)

class ResetPasswordView(APIView):
    """
    Endpoint: PUT /api/users/reset-password
    """
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'error': 'La contraseña antigua es incorrecta'}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return Response({'message': 'Contraseña actualizada exitosamente'}, status=status.HTTP_200_OK)

class ForgotPasswordView(APIView):
    """
    Endpoint: POST /api/auth/forgot-password
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']

        try:
            user = CustomUser.objects.get(email=email)
            temp_password = get_random_string(length=10) 
            user.set_password(temp_password)
            user.save()

            send_mail(
                subject='Recuperación de contraseña',
                message=f'Hola {user.first_name},\n\nTu contraseña temporal es: {temp_password}\n\nPor favor cámbiala al entrar.',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=False,
            )

            return Response(
                {'message': 'Se ha enviado una contraseña temporal a tu correo.'}, 
                status=status.HTTP_200_OK
            )

        except CustomUser.DoesNotExist:
            return Response(
                {'error': 'No existe un usuario con este correo electrónico'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            print(f"ERROR DE MAIL: {e}")
            return Response(
                {'error': 'Error interno al enviar el correo.'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )