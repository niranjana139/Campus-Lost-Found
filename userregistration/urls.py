from django.urls import path
from . import views

urlpatterns = [
    path('',views.home,name='home'), 
   path('register/', views.user_register, name='user_register'),

    path('login/', views.user_login, name='user_login'),

    path(
        'verify-email/<uidb64>/<token>/',
        views.verify_email,
        name='verify_email'
    ),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('logout/', views.user_logout, name='user_logout'),

]