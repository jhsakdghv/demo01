from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view()),
    path('login/', views.LoginView.as_view()),
    path('profile/', views.ProfileView.as_view()),
    path('history/', views.HistoryView.as_view()),
    path('history/add/', views.AddHistoryView.as_view()),
]
