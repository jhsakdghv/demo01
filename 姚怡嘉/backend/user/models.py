from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    phone = models.CharField('手机号', max_length=11, unique=True)
    avatar = models.URLField('头像', blank=True, null=True)
    nickname = models.CharField('昵称', max_length=50, blank=True)
    bio = models.TextField('个人简介', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.username


class UserListeningHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='listening_history', verbose_name='用户')
    song_id = models.IntegerField('歌曲ID')
    song_name = models.CharField('歌曲名', max_length=200)
    artist = models.CharField('歌手', max_length=100)
    timestamp = models.DateTimeField('播放时间', auto_now_add=True)
    duration = models.IntegerField('播放时长(秒)', default=0)

    class Meta:
        db_table = 'user_listening_history'
        ordering = ['-timestamp']
