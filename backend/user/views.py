from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import User, UserListeningHistory, Song
from .serializers import UserSerializer, RegisterSerializer, HistorySerializer, SongSerializer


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
            'data': {'list': ser.data, 'total': total, 'page': page, 'page_size': page_size}
        })


class AddHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = HistorySerializer(data=request.data)
        if ser.is_valid():
            h = ser.save(user=request.user)
            return Response({'code': 200, 'message': '添加成功', 'data': HistorySerializer(h).data})
        return Response({'code': 400, 'message': '添加失败', 'errors': ser.errors})


class AllHistoryView(APIView):
    """获取所有用户的听歌记录（仅管理员可用）"""
    permission_classes = [IsAdminUser]

    def get(self, request):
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


class SongListView(APIView):
    """获取所有歌曲列表"""
    permission_classes = [AllowAny]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')

        songs = Song.objects.all()

        if search:
            songs = songs.filter(title__icontains=search) | songs.filter(author__icontains=search)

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
    """获取歌曲详情"""
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            song = Song.objects.get(id=pk)
            return Response({
                'code': 200,
                'data': SongSerializer(song).data
            })
        except Song.DoesNotExist:
            return Response({
                'code': 404,
                'message': '歌曲不存在'
            })

