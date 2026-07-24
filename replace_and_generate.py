"""
============================================================
数据替换与用户生成脚本
1. 将 music.csv 转换为 datainfo.csv (Song模型格式)
2. 更新 netease_songs_processed.csv
3. 生成 2000 用户 + 听歌历史
4. 导出 CSV 文件
============================================================
"""

import csv
import os
import random
import sys
from datetime import datetime, timedelta
from collections import defaultdict

# ==================== 路径配置 ====================
MUSIC_CSV = r"C:\Users\g1375\OneDrive\桌面\music.csv"
PROJECT_DIR = r"D:\xiangmu\training-demo02"

DATAINFO_CSV = os.path.join(PROJECT_DIR, "datainfo.csv")
NETEASE_CSV = os.path.join(PROJECT_DIR, "netease_songs_processed.csv")
USERS_CSV = os.path.join(PROJECT_DIR, "generated_users.csv")
HISTORY_CSV = os.path.join(PROJECT_DIR, "generated_listening_history.csv")

# ==================== 配置参数 ====================
NUM_USERS = 2000
MIN_RECORDS_PER_USER = 30

MAX_RECORDS_PER_USER = 120

# 时长分类
def duration_category(sec):
    if sec <= 180:
        return "short"
    elif sec <= 300:
        return "medium"
    else:
        return "long"

# ==================== 步骤1: 读取 music.csv ====================
print("=" * 70)
print("[步骤1] 读取 music.csv")
print("=" * 70)

songs = []
with open(MUSIC_CSV, 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        song_id = int(row['歌曲ID'].strip())
        song_name = row['歌名'].strip()
        artist = row['歌手'].strip()
        duration = int(row['时长(秒)'].strip()) if row['时长(秒)'].strip() else 0
        play_url = row['播放地址'].strip()
        picurl = row.get('封面图URL', '').strip()
        songs.append({
            'song_id': song_id,
            'song_name': song_name,
            'artist': artist,
            'duration_sec': duration,
            'play_url': play_url,
            'picurl': picurl,
        })

print(f"  读取歌曲: {len(songs)} 首")

# 去重
seen_ids = set()
unique_songs = []
for s in songs:
    if s['song_id'] not in seen_ids:
        seen_ids.add(s['song_id'])
        unique_songs.append(s)
songs = unique_songs
print(f"  去重后: {len(songs)} 首")

# 统计
artists = set(s['artist'] for s in songs)
durations = [s['duration_sec'] for s in songs]
print(f"  独立歌手: {len(artists)}")
print(f"  时长范围: {min(durations)}~{max(durations)}秒")
print(f"  有时长: {sum(1 for d in durations if d > 0)} 首")
print(f"  有封面: {sum(1 for s in songs if s['picurl'])} 首")

# ==================== 步骤2: 生成 datainfo.csv ====================
print(f"\n{'='*70}")
print("[步骤2] 生成 datainfo.csv (Song模型格式)")
print("=" * 70)

# 音乐风格标签池
GENRE_TAGS = [
    "流行", "摇滚", "民谣", "电子", "嘻哈", "爵士", "古典", "R&B",
    "乡村", "抒情", "轻音乐", "说唱", "古风", "二次元", "影视原声",
    "独立音乐", "另类", "拉丁", "雷鬼", "蓝调", "灵魂乐", "新世纪",
]

now = datetime.now()

with open(DATAINFO_CSV, 'w', newline='', encoding='utf-8-sig') as f:
    fieldnames = ['id', 'title', 'outline', 'picurl', 'type', 'content',
                  'author', 'hits', 'state', 'intro', 'createtime']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()

    for i, s in enumerate(songs):
        # 基于艺术家哈希分配风格标签（有规律的）
        genre_idx = hash(s['artist']) % len(GENRE_TAGS)
        music_type = GENRE_TAGS[genre_idx]

        # 随机播放量 (5千 ~ 800万)
        hits = random.randint(5000, 8000000)

        # 随机创建时间 (过去2年内)
        days_ago = random.randint(1, 730)
        createtime = now - timedelta(days=days_ago)

        # 时长格式化
        minutes = s['duration_sec'] // 60
        seconds = s['duration_sec'] % 60
        intro = f"{minutes}分{seconds}秒" if s['duration_sec'] > 0 else "未知时长"

        # 封面图（如果有就用原图，否则生成随机图）
        picurl = s['picurl'] if s['picurl'] else f"https://picsum.photos/seed/{s['song_id']}/300/300"

        writer.writerow({
            'id': s['song_id'],
            'title': s['song_name'],
            'outline': s['play_url'],
            'picurl': picurl,
            'type': music_type,
            'content': '',
            'author': s['artist'],
            'hits': hits,
            'state': '正常',
            'intro': intro,
            'createtime': createtime.strftime('%Y-%m-%d %H:%M:%S'),
        })

print(f"  已生成: {DATAINFO_CSV}")
print(f"  歌曲数: {len(songs)}")
print(f"  风格标签: {len(GENRE_TAGS)} 种")

# ==================== 步骤3: 更新 netease_songs_processed.csv ====================
print(f"\n{'='*70}")
print("[步骤3] 更新 netease_songs_processed.csv")
print("=" * 70)

with open(NETEASE_CSV, 'w', newline='', encoding='utf-8-sig') as f:
    fieldnames = ['song_id', 'song_name', 'artist', 'duration_sec', 'play_url', 'duration_category']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()

    for s in songs:
        writer.writerow({
            'song_id': s['song_id'],
            'song_name': s['song_name'],
            'artist': s['artist'],
            'duration_sec': s['duration_sec'],
            'play_url': s['play_url'],
            'duration_category': duration_category(s['duration_sec']),
        })

print(f"  已更新: {NETEASE_CSV}")
print(f"  歌曲数: {len(songs)}")

# ==================== 步骤4: 生成2000用户 ====================
print(f"\n{'='*70}")
print(f"[步骤4] 生成 {NUM_USERS} 个用户")
print("=" * 70)

# 用户名生成词库
PREFIXES = ['music', 'melody', 'rhythm', 'harmony', 'tempo', 'beat', 'tune',
            'song', 'sound', 'note', 'echo', 'wave', 'vibe', 'bass', 'chord',
            'lyric', 'solo', 'jazz', 'rock', 'pop', 'folk', 'soul', 'groove']
ADJECTIVES = ['happy', 'cool', 'wild', 'calm', 'bright', 'dark', 'sweet', 'fast',
              'slow', 'loud', 'soft', 'warm', 'cold', 'free', 'bold', 'kind',
              'lucky', 'super', 'magic', 'star', 'gold', 'blue', 'red', 'sun']
SUFFIXES = ['123', '456', '789', '001', '007', '888', '666', '2024', '2025', '2026',
            '11', '22', '33', '55', '77', '99', '000', '520', '1314', '999']

def generate_username(existing):
    while True:
        choice = random.randint(1, 5)
        if choice == 1:
            name = f"{random.choice(PREFIXES)}{random.randint(100, 9999)}"
        elif choice == 2:
            name = f"{random.choice(ADJECTIVES)}_{random.choice(PREFIXES)}{random.choice(SUFFIXES)}"
        elif choice == 3:
            name = f"{random.choice(PREFIXES)}_{random.choice(ADJECTIVES)}{random.randint(10, 999)}"
        elif choice == 4:
            name = f"{random.choice(ADJECTIVES)}{random.choice(PREFIXES)}{random.choice(SUFFIXES)}"
        else:
            name = f"user_{random.randint(100000, 999999)}"
        if name not in existing:
            return name

def generate_nickname():
    patterns = [
        lambda: f"音乐{random.choice(['达人','爱好者','发烧友','精灵','使者'])}",
        lambda: f"{random.choice(['摇滚','流行','民谣','爵士','电子'])}{random.choice(['青年','少年','女孩','王子','公主'])}",
        lambda: f"{random.choice(['夜猫子','清晨鸟','追梦人','旅行者','星空下'])}",
        lambda: f"爱{random.choice(['听歌','音乐','旋律','节奏'])}的{random.choice(['人','小可爱','家伙'])}",
        lambda: f"{random.choice(['快乐','忧伤','自由','勇敢','幸运'])}{random.choice(['音符','旋律','节拍','和声'])}",
    ]
    return random.choice(patterns)() + str(random.randint(1, 999))

USED_USERNAMES = set()
USED_PHONES = set()

users = []
for i in range(1, NUM_USERS + 1):
    username = generate_username(USED_USERNAMES)
    USED_USERNAMES.add(username)

    # 唯一手机号
    while True:
        phone = f"1{random.randint(3,9)}{random.randint(0,9)}{random.randint(10000000,99999999)}"
        if phone not in USED_PHONES:
            USED_PHONES.add(phone)
            break

    nickname = generate_nickname()
    email = f"{username}@music.test"

    users.append({
        'id': i,
        'username': username,
        'password': '123456',
        'email': email,
        'phone': phone,
        'nickname': nickname,
        'bio': f'我是{nickname}，热爱音乐！',
        'created_at': (now - timedelta(days=random.randint(1, 730))).strftime('%Y-%m-%d %H:%M:%S'),
    })

    if i % 500 == 0:
        print(f"  已生成 {i}/{NUM_USERS} 个用户...")

print(f"  用户生成完成: {len(users)} 个")

# ==================== 步骤5: 生成听歌历史 ====================
print(f"\n{'='*70}")
print(f"[步骤5] 生成听歌历史 (每用户 {MIN_RECORDS_PER_USER}~{MAX_RECORDS_PER_USER} 条)")
print("=" * 70)

# 构建歌曲索引（用于快速查找）
song_index = {s['song_id']: s for s in songs}
ALL_SONG_IDS = [s['song_id'] for s in songs]

# 使用所有歌曲ID
print(f"  可用歌曲: {len(ALL_SONG_IDS)} 首")

# 生成听歌历史
all_histories = []
total_records = 0
start_time = datetime.now() - timedelta(days=365)

# 为每个用户分配歌曲偏好（基于用户hash，让某些用户偏好某些风格/歌手）
for user_idx, user in enumerate(users):
    user_id = user['id']
    num_records = random.randint(MIN_RECORDS_PER_USER, MAX_RECORDS_PER_USER)

    # 用户偏好：基于用户ID的hash确定偏好种子
    user_seed = hash(user['username']) % (2**31)
    user_rng = random.Random(user_seed)

    # 该用户偏好的歌手（选择2-8个歌手）
    all_artists = list(set(s['artist'] for s in songs))
    num_fav_artists = user_rng.randint(2, 8)
    fav_artists = user_rng.sample(all_artists, min(num_fav_artists, len(all_artists)))

    # 构建加权歌曲列表（偏好歌手的歌曲权重更高）
    weighted_songs = []
    for s in songs:
        weight = 10 if s['artist'] in fav_artists else 1
        weighted_songs.extend([s['song_id']] * weight)

    # 为该用户生成记录（确保不重复太多）
    user_records = []
    user_song_set = set()  # 追踪此用户已听的歌曲

    # 先用偏好歌曲
    fav_songs = [sid for sid in weighted_songs
                 if song_index[sid]['artist'] in fav_artists]
    user_rng.shuffle(fav_songs)

    # 确保涵盖多样化的歌曲（不只是偏好）
    remaining_songs = list(ALL_SONG_IDS)
    user_rng.shuffle(remaining_songs)

    # 生成记录
    record_pool = []
    # 偏好歌曲占60%
    for sid in fav_songs:
        if len(record_pool) >= int(num_records * 0.6):
            break
        if sid not in user_song_set:
            record_pool.append(sid)
            user_song_set.add(sid)

    # 其余歌曲占40%
    for sid in remaining_songs:
        if len(record_pool) >= num_records:
            break
        if sid not in user_song_set:
            record_pool.append(sid)
            user_song_set.add(sid)

    # 如果还不够（歌曲数少于需要的记录数），允许重复
    while len(record_pool) < num_records:
        record_pool.append(user_rng.choice(ALL_SONG_IDS))

    # 截断到目标数量
    record_pool = record_pool[:num_records]

    # 生成时间戳（最近一年内，分散分布）
    timestamps = []
    for _ in range(num_records):
        days_offset = user_rng.randint(0, 365)
        hours_offset = user_rng.randint(0, 23)
        minutes_offset = user_rng.randint(0, 59)
        seconds_offset = user_rng.randint(0, 59)
        ts = start_time + timedelta(
            days=days_offset, hours=hours_offset,
            minutes=minutes_offset, seconds=seconds_offset
        )
        timestamps.append(ts)

    # 按时间排序（模拟真实听歌时间线）
    timestamps.sort()

    # 构建记录
    for j, song_id in enumerate(record_pool):
        s = song_index[song_id]
        dur = s['duration_sec'] if s['duration_sec'] > 0 else 240
        max_dur = max(30, min(dur, 300))
        duration = random.randint(30, max_dur)

        all_histories.append({
            'user_id': user_id,
            'username': user['username'],
            'song_id': song_id,
            'song_name': s['song_name'],
            'artist': s['artist'],
            'play_time': timestamps[j].strftime('%Y-%m-%d %H:%M:%S'),
            'duration': duration,
        })

    total_records += num_records

    if (user_idx + 1) % 500 == 0:
        print(f"  已处理 {user_idx + 1}/{NUM_USERS} 个用户, "
              f"累计 {total_records} 条记录...")

print(f"\n  听歌历史生成完成!")
print(f"  总记录数: {total_records}")
print(f"  平均每用户: {total_records / NUM_USERS:.1f} 条")

# ==================== 步骤6: 导出CSV ====================
print(f"\n{'='*70}")
print(f"[步骤6] 导出CSV文件")
print("=" * 70)

# 导出用户数据
with open(USERS_CSV, 'w', newline='', encoding='utf-8-sig') as f:
    fieldnames = ['id', 'username', 'password', 'email', 'phone',
                  'nickname', 'bio', 'created_at']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for u in users:
        writer.writerow(u)

print(f"  用户数据: {USERS_CSV}")
print(f"    用户数: {len(users)}")

# 导出听歌历史
with open(HISTORY_CSV, 'w', newline='', encoding='utf-8-sig') as f:
    fieldnames = ['user_id', 'username', 'song_id', 'song_name',
                  'artist', 'play_time', 'duration']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for h in all_histories:
        writer.writerow(h)

print(f"  听歌历史: {HISTORY_CSV}")
print(f"    记录数: {len(all_histories)}")

# ==================== 步骤7: 统计报告 ====================
print(f"\n{'='*70}")
print(f"  数据生成完成 — 统计报告")
print(f"{'='*70}")

# 歌曲覆盖统计
song_usage = defaultdict(int)
for h in all_histories:
    song_usage[h['song_id']] += 1

covered_songs = len(song_usage)
print(f"\n  📊 歌曲覆盖:")
print(f"     总歌曲数:     {len(songs)}")
print(f"     被收听的歌曲: {covered_songs} ({covered_songs/len(songs)*100:.1f}%)")
print(f"     未被收听:     {len(songs) - covered_songs}")

if covered_songs < len(songs):
    uncovered = [sid for sid in ALL_SONG_IDS if sid not in song_usage]
    print(f"     未覆盖歌曲ID(前10): {uncovered[:10]}")

# 用户统计
record_counts = defaultdict(int)
for h in all_histories:
    record_counts[h['user_id']] += 1

print(f"\n  📊 用户统计:")
print(f"     总用户数:     {len(users)}")
print(f"     总记录数:     {total_records}")
print(f"     最少记录/人:  {min(record_counts.values())}")
print(f"     最多记录/人:  {max(record_counts.values())}")
print(f"     平均记录/人:  {total_records / len(users):.1f}")

# 歌曲被听次数分布
play_counts = list(song_usage.values())
play_counts.sort()
print(f"\n  📊 歌曲播放频次分布:")
print(f"     最少: {play_counts[0]} 次")
print(f"     最多: {play_counts[-1]} 次")
print(f"     中位: {play_counts[len(play_counts)//2]} 次")
print(f"     平均: {sum(play_counts)/len(play_counts):.1f} 次")

# 时间段分布
hour_dist = defaultdict(int)
for h in all_histories:
    hour = int(h['play_time'].split(' ')[1].split(':')[0])
    hour_dist[hour] += 1
peak_hour = max(hour_dist, key=hour_dist.get)
print(f"\n  📊 听歌时段:")
print(f"     高峰时段: {peak_hour}:00 ({hour_dist[peak_hour]} 条记录)")

# 文件大小
for path in [DATAINFO_CSV, NETEASE_CSV, USERS_CSV, HISTORY_CSV]:
    size_mb = os.path.getsize(path) / (1024 * 1024)
    print(f"\n  📁 {os.path.basename(path)}")
    print(f"     路径: {path}")
    print(f"     大小: {size_mb:.2f} MB")

print(f"\n{'='*70}")
print(f"  所有文件已生成完毕！")
print(f"{'='*70}")
print(f"\n  输出文件列表:")
print(f"    1. {DATAINFO_CSV}")
print(f"    2. {NETEASE_CSV}")
print(f"    3. {USERS_CSV}")
print(f"    4. {HISTORY_CSV}")
print(f"\n  测试账号示例:")
for u in users[:3]:
    print(f"    用户名: {u['username']}, 密码: 123456")
print(f"    ...共 {NUM_USERS} 个用户")
print(f"\n  ⚠️ 未进行 git 提交/推送")
print(f"{'='*70}")
