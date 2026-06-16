from django.urls import path
from .views import RegisterView, LoginView, ProfileView, HistoryView, AddHistoryView, AllHistoryView, SongListView, SongDetailView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('history/', HistoryView.as_view(), name='history'),
    path('history/add/', AddHistoryView.as_view(), name='add-history'),
    path('history/all/', AllHistoryView.as_view(), name='all-history'),
    path('songs/', SongListView.as_view(), name='song-list'),
    path('songs/<int:pk>/', SongDetailView.as_view(), name='song-detail'),
]
