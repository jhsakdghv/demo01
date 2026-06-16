from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import User, UserListeningHistory
from .serializers import UserSerializer, RegisterSerializer, HistorySerializer


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        if ser.is_valid():
            user = ser.save()
            return Response({'code': 200, 'message': '注册成功', 'data': {'user_id': user.id}})
        return Response({'code': 400, 'message': '注册失败', 'errors': ser.errors})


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
