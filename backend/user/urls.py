from django.urls import path
from . import views

urlpatterns = [
    # 认证
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('profile/', views.ProfileView.as_view(), name='profile'),

    # 歌曲
    path('songs/', views.SongListView.as_view(), name='songs'),
    path('songs/<int:pk>/', views.SongDetailView.as_view(), name='song_detail'),
    path('songs/<int:pk>/like/', views.LikeToggleView.as_view(), name='song_like'),
    path('songs/genres/', views.GenresView.as_view(), name='genres'),

    # 喜欢
    path('likes/', views.UserLikesView.as_view(), name='likes'),

    # 个性化推荐
    path('recommend/', views.RecommendView.as_view(), name='recommend'),

    # 听歌历史
    path('history/', views.HistoryView.as_view(), name='history'),
    path('history/add/', views.AddHistoryView.as_view(), name='history_add'),
    path('history/all/', views.AllHistoryView.as_view(), name='history_all'),

    # 管理员
    path('admin/users/', views.AdminUsersView.as_view(), name='admin_users'),
    path('admin/stats/', views.AdminStatsView.as_view(), name='admin_stats'),
]
