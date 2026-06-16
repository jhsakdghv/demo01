from rest_framework import serializers
from .models import User, UserListeningHistory, Song


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'phone', 'nickname', 'avatar', 'bio', 'created_at']
        read_only_fields = ['id', 'created_at']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['username', 'phone', 'password', 'confirm_password', 'nickname']
        extra_kwargs = {
            'username': {'required': True},
            'phone': {'required': True},
            'password': {'required': True},
            'confirm_password': {'required': True},
        }

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('该用户名已被使用')
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError('该手机号已被注册')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': '两次密码不一致'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        return user



class HistorySerializer(serializers.ModelSerializer):
    timestamp_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = UserListeningHistory
        fields = ['id', 'song_id', 'song_name', 'artist', 'timestamp', 'timestamp_formatted', 'duration']
    
    def get_timestamp_formatted(self, obj):
        """格式化时间戳为 YYYY-MM-DD HH:mm:ss"""
        if obj.timestamp:
            return obj.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        return ''


class SongSerializer(serializers.ModelSerializer):
    class Meta:
        model = Song
        fields = '__all__'
