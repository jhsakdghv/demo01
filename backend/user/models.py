from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    ROLE_CHOICES = (
        ('user', '普通用户'),
        ('admin', '管理员'),
    )
    role = models.CharField('角色', max_length=20, choices=ROLE_CHOICES, default='user')
    phone = models.CharField('手机号', max_length=11, unique=True)
    avatar = models.URLField('头像', blank=True, null=True)
    nickname = models.CharField('昵称', max_length=50, blank=True)
    bio = models.TextField('个人简介', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'users'

    @property
    def is_admin(self):
        return self.role == 'admin' or self.is_superuser

    def __str__(self):
        return self.username


class Song(models.Model):
    id = models.BigIntegerField('歌曲ID', primary_key=True)
    title = models.CharField('歌曲标题', max_length=500)
    outline = models.URLField('音频链接', max_length=500)
    picurl = models.URLField('封面图片', max_length=500)
    type = models.CharField('曲风标签', max_length=200)
    content = models.TextField('歌词/内容', blank=True)
    author = models.CharField('作者/歌手', max_length=100)
    hits = models.IntegerField('播放量', default=0)
    state = models.CharField('状态', max_length=20, default='正常')
    intro = models.CharField('简介', max_length=50, blank=True)
    createtime = models.DateTimeField('创建时间')

    class Meta:
        db_table = 'songs'
        ordering = ['-hits']

    @property
    def genres(self):
        """返回曲风标签列表"""
        if self.type:
            return [g.strip() for g in self.type.split('/') if g.strip()]
        return []

    def __str__(self):
        return f"{self.title} - {self.author}"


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


class UserLike(models.Model):
    """用户喜欢/收藏的歌曲"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes', verbose_name='用户')
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='liked_by', verbose_name='歌曲')
    created_at = models.DateTimeField('喜欢时间', auto_now_add=True)

    class Meta:
        db_table = 'user_likes'
        unique_together = ('user', 'song')  # 同一用户不能重复喜欢
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ❤ {self.song.title}"
