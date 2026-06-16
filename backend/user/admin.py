from django.contrib import admin
from .models import User, Song, UserListeningHistory


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'nickname', 'phone', 'email', 'is_active', 'created_at']
    search_fields = ['username', 'nickname', 'phone', 'email']
    list_filter = ['is_active', 'created_at']
    ordering = ['-created_at']


@admin.register(Song)
class SongAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'author', 'type', 'hits', 'createtime']
    search_fields = ['title', 'author', 'type']
    list_filter = ['type', 'state', 'createtime']
    ordering = ['-hits']


@admin.register(UserListeningHistory)
class UserListeningHistoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'song_name', 'artist', 'timestamp', 'duration']
    search_fields = ['user__username', 'song_name', 'artist']
    list_filter = ['timestamp', 'user']
    ordering = ['-timestamp']
    readonly_fields = ['timestamp']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
