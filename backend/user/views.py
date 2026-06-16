from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db.models import Q, Count
from .models import User, UserListeningHistory, Song, UserLike
from .serializers import (
    UserSerializer, RegisterSerializer, HistorySerializer,
    SongSerializer, LikeSerializer
)
from collections import Counter


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        if ser.is_valid():
            user = ser.save()
            return Response({
                'code': 200,
                'message': '注册成功',
                'data': {
                    'user_id': user.id,
                    'username': user.username
                }
            })

        errors = ser.errors
        error_messages = []
        for field, messages in errors.items():
            if isinstance(messages, list):
                error_messages.extend([f"{field}: {msg}" for msg in messages])
            else:
                error_messages.append(f"{field}: {messages}")

        return Response({
            'code': 400,
            'message': '注册失败',
            'errors': errors,
            'detail': ', '.join(error_messages)
        }, status=400)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            return Response({
                'code': 200, 'message': '登录成功',
                'data': {
                    'token': str(refresh.access_token),
                    'refresh': str(refresh),
                    'user': UserSerializer(user).data
                }
            })
        return Response({'code': 401, 'message': '用户名或密码错误'})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({'code': 200, 'data': UserSerializer(request.user).data})

    def put(self, request):
        ser = UserSerializer(request.user, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response({'code': 200, 'message': '更新成功', 'data': ser.data})
        return Response({'code': 400, 'message': '更新失败', 'errors': ser.errors})


class HistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))
        histories = UserListeningHistory.objects.filter(user=request.user)
        total = histories.count()
        start = (page - 1) * page_size
        ser = HistorySerializer(histories[start:start + page_size], many=True)
        return Response({
            'code': 200,
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class AddHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = HistorySerializer(data=request.data)
        if ser.is_valid():
            h = ser.save(user=request.user)
            return Response({'code': 200, 'message': '添加成功',
                           'data': HistorySerializer(h).data})
        return Response({'code': 400, 'message': '添加失败', 'errors': ser.errors})


class SongListView(APIView):
    """获取歌曲列表（支持曲风筛选和搜索）"""
    permission_classes = [AllowAny]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')
        genre = request.GET.get('genre', '')  # 按曲风筛选

        songs = Song.objects.all()

        if search:
            songs = songs.filter(
                Q(title__icontains=search) | Q(author__icontains=search)
            )

        if genre:
            # 曲风标签可能包含多个（如 "华语流行/R&B"），包含匹配即可
            songs = songs.filter(type__icontains=genre)

        total = songs.count()
        start = (page - 1) * page_size
        end = start + page_size

        ser = SongSerializer(songs[start:end], many=True)
        return Response({
            'code': 200,
            'data': {
                'list': ser.data,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })


class SongDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            song = Song.objects.get(id=pk)
            return Response({
                'code': 200,
                'data': SongSerializer(song).data
            })
        except Song.DoesNotExist:
            return Response({'code': 404, 'message': '歌曲不存在'})


class GenresView(APIView):
    """获取所有曲风标签及歌曲数量"""
    permission_classes = [AllowAny]

    def get(self, request):
        genre_counts = Counter()
        for song in Song.objects.all():
            for g in song.genres:
                genre_counts[g] += 1

        genres_list = [
            {'name': name, 'count': cnt}
            for name, cnt in genre_counts.most_common()
        ]
        return Response({
            'code': 200,
            'data': {'genres': genres_list, 'total_genres': len(genres_list)}
        })


class LikeToggleView(APIView):
    """切换喜欢状态：喜欢 / 取消喜欢"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            song = Song.objects.get(id=pk)
        except Song.DoesNotExist:
            return Response({'code': 404, 'message': '歌曲不存在'})

        like, created = UserLike.objects.get_or_create(
            user=request.user, song=song
        )
        if not created:
            # 已存在 → 取消喜欢
            like.delete()
            return Response({
                'code': 200, 'message': '已取消喜欢',
                'data': {'liked': False}
            })
        return Response({
            'code': 200, 'message': '已喜欢',
            'data': {'liked': True}
        })


class UserLikesView(APIView):
    """获取当前用户的喜欢列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        likes = UserLike.objects.filter(user=request.user).select_related('song')
        total = likes.count()
        start = (page - 1) * page_size
        ser = LikeSerializer(likes[start:start + page_size], many=True)
        return Response({
            'code': 200,
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class RecommendView(APIView):
    """个性化推荐：基于用户听歌历史和喜欢的歌手/曲风"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.GET.get('limit', 12))

        # 收集用户偏好的歌手和曲风
        history = UserListeningHistory.objects.filter(user=request.user)
        liked = UserLike.objects.filter(user=request.user).select_related('song')

        fav_artists = set()
        fav_genres = Counter()

        for h in history[:200]:
            fav_artists.add(h.artist)

        for lk in liked:
            fav_artists.add(lk.song.author)
            for g in lk.song.genres:
                fav_genres[g] += 1

        # 推荐策略：优先推荐偏好歌手的热门歌曲 + 偏好曲风的热门歌曲
        recommended_ids = set()
        recommended = []

        # 排除已听过的
        listened_ids = set(history.values_list('song_id', flat=True).distinct())

        # 1. 偏好歌手的其他热门歌曲
        for artist in list(fav_artists)[:10]:
            songs = Song.objects.filter(author=artist).exclude(
                id__in=listened_ids
            ).order_by('-hits')[:5]
            for s in songs:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        # 2. 偏好曲风的热门歌曲
        top_genres = [g for g, _ in fav_genres.most_common(5)]
        for genre in top_genres:
            songs = Song.objects.filter(
                type__icontains=genre
            ).exclude(
                id__in=listened_ids | recommended_ids
            ).order_by('-hits')[:5]
            for s in songs:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        # 3. 通用热门推荐补充
        if len(recommended) < limit:
            popular = Song.objects.exclude(
                id__in=listened_ids | recommended_ids
            ).order_by('-hits')[:limit - len(recommended)]
            for s in popular:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        result = recommended[:limit]

        return Response({
            'code': 200,
            'data': {
                'recommendations': SongSerializer(result, many=True).data,
                'based_on': {
                    'artists': list(fav_artists)[:10],
                    'genres': [{'name': g, 'count': c}
                              for g, c in fav_genres.most_common(5)],
                }
            }
        })


class AdminUsersView(APIView):
    """管理员查看所有用户"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')

        users = User.objects.all()
        if search:
            users = users.filter(
                Q(username__icontains=search) | Q(nickname__icontains=search)
            )

        total = users.count()
        start = (page - 1) * page_size
        ser = UserSerializer(users[start:start + page_size], many=True)

        return Response({
            'code': 200,
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class AdminStatsView(APIView):
    """管理员统计面板"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

        return Response({
            'code': 200,
            'data': {
                'total_users': User.objects.count(),
                'total_songs': Song.objects.count(),
                'total_history': UserListeningHistory.objects.count(),
                'total_likes': UserLike.objects.count(),
                'admin_count': User.objects.filter(role='admin').count(),
            }
        })


class AllHistoryView(APIView):
    """获取所有用户的听歌记录（管理员）"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 50))
        user_id = request.GET.get('user_id', None)

        histories = UserListeningHistory.objects.all().select_related('user')

        if user_id:
            histories = histories.filter(user_id=user_id)

        total = histories.count()
        start = (page - 1) * page_size
        end = start + page_size

        records = []
        for history in histories[start:end]:
            records.append({
                'id': history.id,
                'user_id': history.user.id,
                'username': history.user.username,
                'nickname': history.user.nickname or history.user.username,
                'song_id': history.song_id,
                'song_name': history.song_name,
                'artist': history.artist,
                'timestamp': history.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'duration': history.duration
            })

        return Response({
            'code': 200,
            'data': {
                'list': records,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
