from django.urls import path
from . import views

urlpatterns = [
    #Endpoints de /api/users/
    path('register/', views.RegisterView.as_view(), name='register'),
    path('me/', views.UserMeView.as_view(), name='user-me'),
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset-password'),
    
    #Endpoints de /api/auth/
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('forgot-password/', views.ForgotPasswordView.as_view(), name='forgot-password'),

]