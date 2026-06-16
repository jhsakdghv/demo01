"""
============================================================
数据导入脚本 v2 — 使用 music_with_genre.csv
- 导入歌曲（含真实曲风标签）
- 生成 2000 用户（含管理员角色）
- 生成 149K+ 听歌历史
- 生成喜欢数据
============================================================
"""

import os, csv, django, sys, random, time
from datetime import datetime, timedelta
from collections import defaultdict

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from user.models import User, Song, UserListeningHistory, UserLike
from django.utils import timezone

MUSIC_CSV = r"C:\Users\g1375\OneDrive\桌面\music_with_genre.csv"
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NUM_USERS = 2000
ADMIN_COUNT = 5
MIN_RECORDS = 30
MAX_RECORDS = 120


def import_songs():
    """从 music_with_genre.csv 导入歌曲"""
    print(f"\n[STEP 1] 导入歌曲: {MUSIC_CSV}")
    if not os.path.exists(MUSIC_CSV):
        print(f"  [ERROR] 文件不存在!")
        return []

    songs_info = []
    batch = []
    count = 0

    with open(MUSIC_CSV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                song_id = int(row['歌曲ID'].strip())
                song_name = row['歌名'].strip()
                artist = row['歌手'].strip()
                duration = int(row['时长(秒)'].strip()) if row['时长(秒)'].strip() else 0
                play_url = row['播放地址'].strip()
                picurl = row.get('封面图URL', '').strip()
                genre = row.get('曲风', '').strip()

                minutes = duration // 60
                seconds = duration % 60
                intro = f"{minutes}分{seconds}秒" if duration > 0 else "未知时长"

                days_ago = random.randint(1, 730)
                createtime = timezone.now() - timedelta(days=days_ago)

                song = Song(
                    id=song_id,
                    title=song_name,
                    outline=play_url,
                    picurl=picurl,
                    type=genre,  # 真实曲风标签
                    content='',
                    author=artist,
                    hits=random.randint(5000, 8000000),
                    state='正常',
                    intro=intro,
                    createtime=createtime,
                )
                batch.append(song)
                songs_info.append({
                    'song_id': song_id,
                    'song_name': song_name,
                    'artist': artist,
                    'duration_sec': duration,
                    'genre': genre,
                })

                if len(batch) >= 500:
                    Song.objects.bulk_create(batch, ignore_conflicts=True)
                    count += len(batch)
                    batch = []
                    print(f"    已导入 {count} 首...")

            except Exception as e:
                pass  # 静默跳过

    if batch:
        Song.objects.bulk_create(batch, ignore_conflicts=True)
        count += len(batch)

    print(f"  歌曲导入完成: {Song.objects.count()} 首")
    return songs_info


def import_users(songs_info):
    """生成 2000 用户"""
    print(f"\n[STEP 2] 生成 {NUM_USERS} 个用户...")

    PREFIXES = ['music','melody','rhythm','harmony','tempo','beat','tune',
                'song','sound','note','echo','wave','vibe','bass','chord',
                'lyric','solo','jazz','rock','pop','folk','soul','groove']
    ADJECTIVES = ['happy','cool','wild','calm','bright','dark','sweet','fast',
                  'slow','loud','soft','warm','cold','free','bold','kind',
                  'lucky','super','magic','star','gold','blue','red','sun']
    SUFFIXES = ['123','456','789','001','007','888','666','2025','2026',
                '11','22','33','55','77','99','520','1314']

    used_usernames = set()
    used_phones = set()
    users = []
    batch = []

    for i in range(1, NUM_USERS + 1):
        # 生成唯一用户名
        while True:
            c = random.randint(1, 5)
            if c == 1:
                name = f"{random.choice(PREFIXES)}{random.randint(100,9999)}"
            elif c == 2:
                name = f"{random.choice(ADJECTIVES)}_{random.choice(PREFIXES)}{random.choice(SUFFIXES)}"
            elif c == 3:
                name = f"{random.choice(PREFIXES)}_{random.choice(ADJECTIVES)}{random.randint(10,999)}"
            elif c == 4:
                name = f"{random.choice(ADJECTIVES)}{random.choice(PREFIXES)}{random.choice(SUFFIXES)}"
            else:
                name = f"user_{random.randint(100000,999999)}"
            if name not in used_usernames:
                used_usernames.add(name)
                break

        # 唯一手机号
        while True:
            phone = f"1{random.randint(3,9)}{random.randint(0,9)}{random.randint(10000000,99999999)}"
            if phone not in used_phones:
                used_phones.add(phone)
                break

        nicknames = ['音乐达人','摇滚青年','流行歌手','民谣爱好者','古典迷',
                     '爵士控','电子乐手','说唱王者','国风少年','二次元',
                     'KTV麦霸','耳机党','夜猫子','清晨鸟','午后阳光',
                     '星空下','雨中漫步','追梦人','旅行者','音乐精灵']
        nickname = random.choice(nicknames) + str(random.randint(1, 999))

        user = User(
            username=name,
            email=f'{name}@music.test',
            phone=phone,
            nickname=nickname,
            bio=f'我是{nickname}，热爱音乐！',
            role='user',
            is_active=True,
        )
        user.set_password('123456')
        batch.append(user)

        if len(batch) >= 500:
            User.objects.bulk_create(batch)
            users.extend(batch)
            batch = []
            print(f"    已创建 {len(users)} 个用户...")

    if batch:
        User.objects.bulk_create(batch)
        users.extend(batch)

    print(f"  用户创建完成: {len(users)} 个")

    # 设置管理员
    admin_indices = random.sample(range(NUM_USERS), ADMIN_COUNT)
    for idx in admin_indices:
        users[idx].role = 'admin'
        users[idx].save()
    print(f"  已设置 {ADMIN_COUNT} 个管理员: {[users[i].username for i in admin_indices]}")

    return users


def generate_history(users, songs_info):
    """为每个用户生成听歌历史"""
    print(f"\n[STEP 3] 生成听歌历史...")

    ALL_SONG_IDS = [s['song_id'] for s in songs_info]
    song_index = {s['song_id']: s for s in songs_info}

    total = 0
    batch = []

    for i, user in enumerate(users):
        num_records = random.randint(MIN_RECORDS, MAX_RECORDS)

        # 用户偏好歌手种子
        user_rng = random.Random(hash(user.username) % (2**31))
        all_artists = list(set(s['artist'] for s in songs_info))
        num_fav = user_rng.randint(2, 8)
        fav_artists = user_rng.sample(all_artists, min(num_fav, len(all_artists)))

        # 构建加权歌曲池
        weighted = []
        for s in songs_info:
            w = 10 if s['artist'] in fav_artists else 1
            weighted.extend([s['song_id']] * w)

        # 选择记录池
        user_rng.shuffle(weighted)
        record_pool = list(dict.fromkeys(weighted))  # 去重保留顺序

        # 确保覆盖所有歌曲（用剩余歌曲补充）
        remaining = [sid for sid in ALL_SONG_IDS if sid not in set(record_pool)]
        user_rng.shuffle(remaining)
        record_pool.extend(remaining)

        # 截断到目标
        record_pool = record_pool[:num_records]

        # 不够则允许重复
        while len(record_pool) < num_records:
            record_pool.append(user_rng.choice(ALL_SONG_IDS))

        # 生成时间戳
        start_time = timezone.now() - timedelta(days=365)
        timestamps = sorted(
            start_time + timedelta(
                days=user_rng.randint(0, 365),
                hours=user_rng.randint(0, 23),
                minutes=user_rng.randint(0, 59),
                seconds=user_rng.randint(0, 59)
            )
            for _ in range(num_records)
        )

        for j, song_id in enumerate(record_pool):
            s = song_index[song_id]
            dur = s['duration_sec'] if s['duration_sec'] > 0 else 240
            max_dur = max(30, min(dur, 300))
            duration = random.randint(30, max_dur)

            batch.append(UserListeningHistory(
                user=user,
                song_id=song_id,
                song_name=s['song_name'],
                artist=s['artist'],
                timestamp=timestamps[j],
                duration=duration,
            ))

            if len(batch) >= 2000:
                UserListeningHistory.objects.bulk_create(batch)
                total += len(batch)
                batch = []

        if (i + 1) % 500 == 0:
            print(f"    已处理 {i+1}/{NUM_USERS} 用户, 累计 {total} 条...")

    if batch:
        UserListeningHistory.objects.bulk_create(batch)
        total += len(batch)

    print(f"  听歌历史完成: {total} 条")


def generate_likes(users, songs_info):
    """为部分用户生成喜欢数据"""
    print(f"\n[STEP 4] 生成喜欢数据...")

    ALL_SONG_IDS = [s['song_id'] for s in songs_info]
    total = 0
    batch = []

    for user in users:
        # 60%的用户有喜欢记录
        if random.random() > 0.6:
            continue

        num_likes = random.randint(5, 50)
        liked_songs = set()

        # 从该用户听歌历史中选一些来喜欢
        user_songs = list(UserListeningHistory.objects
                         .filter(user=user)
                         .values_list('song_id', flat=True)
                         .distinct()[:100])

        if len(user_songs) < num_likes:
            # 补充随机歌曲
            remaining = [sid for sid in ALL_SONG_IDS if sid not in user_songs]
            user_songs.extend(random.sample(remaining, min(num_likes - len(user_songs), len(remaining))))

        for song_id in user_songs[:num_likes]:
            if song_id in liked_songs:
                continue
            liked_songs.add(song_id)
            try:
                song = Song.objects.get(id=song_id)
                batch.append(UserLike(user=user, song=song))
            except Song.DoesNotExist:
                pass

            if len(batch) >= 1000:
                UserLike.objects.bulk_create(batch, ignore_conflicts=True)
                total += len(batch)
                batch = []

    if batch:
        UserLike.objects.bulk_create(batch, ignore_conflicts=True)
        total += len(batch)

    print(f"  喜欢数据完成: {UserLike.objects.count()} 条")


def print_stats():
    """打印统计"""
    print(f"\n{'='*60}")
    print(f"  数据库统计")
    print(f"{'='*60}")
    print(f"  用户:       {User.objects.count()}")
    print(f"  管理员:     {User.objects.filter(role='admin').count()}")
    print(f"  歌曲:       {Song.objects.count()}")
    print(f"  听歌记录:   {UserListeningHistory.objects.count()}")
    print(f"  喜欢记录:   {UserLike.objects.count()}")

    from django.db.models import Count
    # 曲风分布
    genres = Counter()
    for s in Song.objects.all():
        for g in s.genres:
            genres[g] += 1
    print(f"  曲风标签数: {len(genres)}")
    print(f"  Top 10 曲风:")
    for genre, cnt in genres.most_common(10):
        print(f"    {genre}: {cnt}")

    # 管理员账号
    admins = User.objects.filter(role='admin')
    print(f"\n  管理员账号:")
    for a in admins:
        print(f"    {a.username} / 123456")

    # 随机普通用户
    normal = list(User.objects.filter(role='user')[:3])
    print(f"  普通用户示例:")
    for u in normal:
        print(f"    {u.username} / 123456")

    print(f"{'='*60}")


if __name__ == '__main__':
    from collections import Counter

    print("=" * 60)
    print("  数据导入 v2 — music_with_genre.csv")
    print("=" * 60)
    start = time.time()

    songs_info = import_songs()
    users = import_users(songs_info)
    generate_history(users, songs_info)
    generate_likes(users, songs_info)

    elapsed = time.time() - start
    print(f"\n[INFO] 导入耗时: {elapsed:.1f} 秒")
    print_stats()
    print(f"\n[INFO] 完成！")
