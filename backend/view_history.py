#!/usr/bin/env python
"""
听歌记录数据查看脚本 - 用于在PyCharm中实时查看和监控听歌记录
运行方式: 
  - 从backend目录: python view_history.py
  - 从项目根目录: python backend/view_history.py
"""
import os
import sys
import django

# 获取当前脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# 判断脚本是在backend目录还是项目根目录
if os.path.basename(SCRIPT_DIR) == 'backend':
    # 脚本在backend目录下
    BASE_DIR = SCRIPT_DIR
else:
    # 脚本在项目根目录下
    BASE_DIR = os.path.join(SCRIPT_DIR, '')

# 将backend目录添加到Python路径
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')

try:
    django.setup()
except Exception as e:
    print(f"❌ Django setup failed: {e}")
    print(f"\n💡 提示: 请确保在正确的目录运行此脚本")
    print(f"   方法1: cd backend && python view_history.py")
    print(f"   方法2: python backend/view_history.py")
    sys.exit(1)

from user.models import User, UserListeningHistory, Song
from datetime import datetime


def print_separator(char='=', length=80):
    """打印分隔线"""
    print(char * length)


def display_all_history():
    """显示所有用户的听歌记录"""
    print_separator()
    print("📊 听歌记录实时监控")
    print_separator()
    
    histories = UserListeningHistory.objects.all().select_related('user').order_by('-timestamp')
    
    if not histories.exists():
        print("\n⚠️ 暂无听歌记录\n")
        return
    
    print(f"\n 总记录数: {histories.count()}\n")
    print_separator('-')
    print(f"{'ID':<6} {'用户':<15} {'歌曲名':<30} {'歌手':<20} {'播放时间':<20} {'时长(秒)':<10}")
    print_separator('-')
    
    for history in histories[:50]:  # 只显示最近50条
        username = history.user.username
        nickname = history.user.nickname or username
        song_name = history.song_name[:28] + '..' if len(history.song_name) > 30 else history.song_name
        artist = history.artist[:18] + '..' if len(history.artist) > 20 else history.artist
        timestamp = history.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"{history.id:<6} {nickname:<15} {song_name:<30} {artist:<20} {timestamp:<20} {history.duration:<10}")
    
    print_separator('-')
    print(f"\n💡 提示: 此列表会实时更新，重新运行脚本可查看最新数据\n")


def display_user_stats():
    """显示用户统计信息"""
    print_separator()
    print("👥 用户听歌统计")
    print_separator()
    
    users = User.objects.all()
    
    if not users.exists():
        print("\n⚠️ 暂无用户\n")
        return
    
    print(f"\n{'用户名':<15} {'昵称':<15} {'听歌次数':<10} {'最后播放时间':<20}")
    print_separator('-')
    
    for user in users:
        history_count = UserListeningHistory.objects.filter(user=user).count()
        last_play = UserListeningHistory.objects.filter(user=user).order_by('-timestamp').first()
        
        nickname = user.nickname or '-'
        last_time = last_play.timestamp.strftime('%Y-%m-%d %H:%M:%S') if last_play else '-'
        
        print(f"{user.username:<15} {nickname:<15} {history_count:<10} {last_time:<20}")
    
    print_separator('-')
    print()


def display_songs_stats():
    """显示歌曲播放统计"""
    print_separator()
    print("🎵 热门歌曲排行")
    print_separator()
    
    from django.db.models import Count
    
    songs = UserListeningHistory.objects.values('song_id', 'song_name', 'artist') \
        .annotate(play_count=Count('id')) \
        .order_by('-play_count')[:10]
    
    if not songs:
        print("\n️ 暂无播放数据\n")
        return
    
    print(f"\n{'排名':<6} {'歌曲名':<30} {'歌手':<20} {'播放次数':<10}")
    print_separator('-')
    
    for idx, song in enumerate(songs, 1):
        song_name = song['song_name'][:28] + '..' if len(song['song_name']) > 30 else song['song_name']
        artist = song['artist'][:18] + '..' if len(song['artist']) > 20 else song['artist']
        
        print(f"{idx:<6} {song_name:<30} {artist:<20} {song['play_count']:<10}")
    
    print_separator('-')
    print()


def main():
    """主函数"""
    while True:
        print("\n" + "="*80)
        print("🎶 音乐推荐系统 - 听歌记录管理工具")
        print("="*80)
        print("1. 查看所有听歌记录")
        print("2. 查看用户统计")
        print("3. 查看热门歌曲排行")
        print("4. 刷新所有数据")
        print("5. 退出")
        print("="*80)
        
        choice = input("\n请选择操作 (1-5): ").strip()
        
        if choice == '1':
            display_all_history()
        elif choice == '2':
            display_user_stats()
        elif choice == '3':
            display_songs_stats()
        elif choice == '4':
            print("\n🔄 正在刷新数据...")
            display_all_history()
            display_user_stats()
            display_songs_stats()
        elif choice == '5':
            print("\n👋 再见！\n")
            break
        else:
            print("\n❌ 无效选择，请重新输入\n")
        
        input("\n按 Enter 键继续...")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 程序已退出\n")

