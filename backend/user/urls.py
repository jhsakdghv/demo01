from django.urls import path
from . import views

urlpatterns = [
    # 认证
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('token/refresh/', views.TokenRefreshView.as_view(), name='token_refresh'),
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
    path('recommend/hybrid/', views.HybridRecommendView.as_view(), name='hybrid_recommend'),

    # 协同过滤
    path('collaborative/', views.CollaborativeView.as_view(), name='collaborative'),
    path('collaborative/similar/<int:song_id>/', views.SimilarSongsView.as_view(), name='similar_songs'),
    path('collaborative/settings/', views.CFSettingsView.as_view(), name='cf_settings'),

    # 听歌历史
    path('history/', views.HistoryView.as_view(), name='history'),
    path('history/add/', views.AddHistoryView.as_view(), name='history_add'),
    path('history/all/', views.AllHistoryView.as_view(), name='history_all'),

    # 深度学习预测
    path('predict-next/', views.PredictNextView.as_view(), name='predict_next'),
    path('model-info/', views.ModelInfoView.as_view(), name='model_info'),
    path('train-model/', views.TrainModelView.as_view(), name='train_model'),

    # 结果可视化
    path('visualization/', views.VisualizationView.as_view(), name='visualization'),
    path('model-visualization/', views.ModelVisualizationView.as_view(), name='model_visualization'),

    # 管理员
    path('admin/users/', views.AdminUsersView.as_view(), name='admin_users'),
    path('admin/stats/', views.AdminStatsView.as_view(), name='admin_stats'),
]
