import os
import csv
import django
import sys
import random
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from user.models import User, Song, UserListeningHistory


def load_song_ids_from_csv(csv_path):
    """从datainfo.csv加载所有有效的歌曲ID"""
    print(f"\n正在从 {csv_path} 加载歌曲ID...")
    song_ids = []

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                song_id = int(row['id'])
                song_ids.append(song_id)
            except (ValueError, KeyError) as e:
                continue

    print(f"✅ 成功加载 {len(song_ids)} 首歌曲的ID")
    return song_ids


def generate_username():
    """生成随机用户名"""
    prefixes = ['user', 'music', 'fan', 'listener', 'lover', 'melody', 'sound', 'beat']
    suffixes = ['123', '456', '789', '001', '007', '888', '666', '2024', '2025', '2026']
    adjectives = ['happy', 'cool', 'sweet', 'smart', 'brave', 'lucky', 'super', 'ultra', 'magic', 'star']

    prefix = random.choice(prefixes)
    adjective = random.choice(adjectives)
    suffix = random.choice(suffixes)
    number = str(random.randint(100, 9999))

    patterns = [
        f"{prefix}{number}",
        f"{adjective}_{prefix}{suffix}",
        f"{prefix}_{adjective}{number}",
        f"{adjective}{number}",
        f"{prefix}{adjective}{suffix}",
    ]

    return random.choice(patterns)


def generate_nickname():
    """生成随机昵称"""
    nicknames = [
        '音乐达人', '摇滚青年', '流行歌手', '民谣爱好者', '古典迷',
        '爵士控', '电子乐手', '说唱王者', '国风少年', '二次元',
        'KTV麦霸', '耳机党', '夜猫子', '清晨鸟', '午后阳光',
        '星空下', '雨中漫步', '风中少年', '追梦人', '旅行者',
        '音乐精灵', '节奏大师', '旋律诗人', '音符猎人', '声波探险家'
    ]
    return random.choice(nicknames) + str(random.randint(1, 999))


def generate_phone(existing_phones):
    """生成唯一的随机手机号"""
    while True:
        phone = f"1{random.randint(3, 9)}{random.randint(0, 9)}{random.randint(10000000, 99999999)}"
        if phone not in existing_phones:
            return phone


def create_users_and_history(num_users=100, min_records=20, max_records=100):
    """创建用户并生成听歌记录"""
    print(f"\n{'='*60}")
    print(f"开始生成 {num_users} 个用户及其听歌记录")
    print(f"{'='*60}")
    
    # 加载歌曲ID - datainfo.csv在项目根目录，即backend的上一级
    datainfo_csv = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'datainfo.csv')
    song_ids = load_song_ids_from_csv(datainfo_csv)
    
    if not song_ids:
        print("❌ 错误：未能加载任何歌曲ID！")
        return

    # 获取数据库中已存在的用户名和手机号
    existing_usernames = set(User.objects.values_list('username', flat=True))
    existing_phones = set(User.objects.values_list('phone', flat=True))

    users_created = []
    total_records = 0

    for i in range(1, num_users + 1):
        # 生成唯一用户名
        username = generate_username()
        while username in existing_usernames:
            username = generate_username()
        existing_usernames.add(username)

        # 生成唯一手机号
        phone = generate_phone(existing_phones)
        existing_phones.add(phone)

        # 生成昵称
        nickname = generate_nickname()

        # 创建用户
        try:
            user = User.objects.create(
                username=username,
                phone=phone,
                nickname=nickname,
                email=f'{username}@example.com',
                bio=f'我是{nickname}，热爱音乐！',
                is_active=True
            )
            user.set_password("123456")
            user.save()
            users_created.append(user)

            # 为该用户生成听歌记录
            num_records = random.randint(min_records, max_records)
            records_for_user = generate_listening_history(user.id, song_ids, num_records)
            total_records += len(records_for_user)

            if i % 10 == 0:
                print(f"已创建 {i}/{num_users} 个用户，累计 {total_records} 条听歌记录...")

        except Exception as e:
            print(f"❌ 创建用户 {username} 时出错: {e}")
            continue

    print(f"\n✅ 用户创建完成！共创建 {len(users_created)} 个新用户")
    print(f"📊 总听歌记录数：{total_records}")

    return users_created, total_records


def generate_listening_history(user_id, song_ids, num_records):
    """为单个用户生成听歌记录"""
    history = []
    start_time = datetime.now() - timedelta(days=365)

    for _ in range(num_records):
        # 随机选择一首歌（确保歌曲ID存在）
        song_id = random.choice(song_ids)

        # 随机播放时间（在过去一年内）
        days_offset = random.randint(0, 365)
        hours_offset = random.randint(0, 23)
        minutes_offset = random.randint(0, 59)
        seconds_offset = random.randint(0, 59)

        play_time = start_time + timedelta(
            days=days_offset,
            hours=hours_offset,
            minutes=minutes_offset,
            seconds=seconds_offset
        )

        # 随机播放时长（30秒到300秒）
        duration = random.randint(30, 300)

        # 尝试获取歌曲信息
        try:
            song = Song.objects.get(id=song_id)
            song_name = song.title
            artist = song.author
        except Song.DoesNotExist:
            song_name = f"未知歌曲_{song_id}"
            artist = "未知歌手"

        # 创建听歌记录
        record = UserListeningHistory.objects.create(
            user_id=user_id,
            song_id=song_id,
            song_name=song_name,
            artist=artist,
            timestamp=play_time,
            duration=duration
        )
        history.append(record)

    return history


def export_to_csv(output_dir=None):
    """将数据库中的用户和听歌记录导出为CSV文件"""
    if output_dir is None:
        output_dir = os.path.dirname(os.path.dirname(__file__))

    print(f"\n{'=' * 60}")
    print("开始导出数据到CSV文件...")
    print(f"{'=' * 60}")

    # 导出用户数据
    users_csv = os.path.join(output_dir, 'generated_users.csv')
    users = User.objects.all().order_by('id')

    with open(users_csv, 'w', newline='', encoding='utf-8-sig') as f:
        fieldnames = ['id', 'username', 'email', 'phone', 'nickname', 'bio', 'created_at']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for user in users:
            writer.writerow({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'phone': user.phone,
                'nickname': user.nickname,
                'bio': user.bio,
                'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S') if user.created_at else ''
            })

    print(f"✅ 用户数据已导出到: {users_csv}")
    print(f"   用户数量: {users.count()}")

    # 导出听歌记录
    history_csv = os.path.join(output_dir, 'generated_listening_history.csv')
    histories = UserListeningHistory.objects.all().order_by('timestamp')

    with open(history_csv, 'w', newline='', encoding='utf-8-sig') as f:
        fieldnames = ['user_id', 'song_id', 'song_name', 'artist', 'play_time', 'duration']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for history in histories:
            writer.writerow({
                'user_id': history.user_id,
                'song_id': history.song_id,
                'song_name': history.song_name,
                'artist': history.artist,
                'play_time': history.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'duration': history.duration
            })

    print(f"✅ 听歌记录已导出到: {history_csv}")
    print(f"   记录总数: {histories.count()}")

    return users_csv, history_csv


if __name__ == '__main__':
    print("=" * 60)
    print("用户和听歌记录数据生成工具")
    print("=" * 60)

    # 配置参数
    NUM_USERS = 100  # 生成用户数量
    MIN_RECORDS_PER_USER = 20  # 每个用户最少听歌记录数
    MAX_RECORDS_PER_USER = 100  # 每个用户最多听歌记录数

    # 创建用户和听歌记录
    users_created, total_records = create_users_and_history(
        num_users=NUM_USERS,
        min_records=MIN_RECORDS_PER_USER,
        max_records=MAX_RECORDS_PER_USER
    )

    # 导出到CSV
    users_csv, history_csv = export_to_csv()

    print("\n" + "=" * 60)
    print("✅ 数据生成和导出完成！")
    print("=" * 60)
    print(f"\n📊 统计信息：")
    print(f"   - 新增用户数量：{len(users_created)}")
    print(f"   - 总听歌记录数：{total_records}")
    print(f"   - 平均每用户记录数：{total_records / len(users_created):.1f}")

    print(f"\n📁 输出文件：")
    print(f"   - 用户数据：{users_csv}")
    print(f"   - 听歌记录：{history_csv}")

    print(f"\n🔑 登录信息：")
    print(f"   - 统一密码：123456")
    print(f"   - 示例账号：{users_created[0].username if users_created else '无'}")
    print("=" * 60)
