import os
import csv
import django
import sys
import random
from datetime import datetime, timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from user.models import Song


def import_netease_songs(csv_path):
    """从 netease_songs_processed.csv 导入歌曲数据到 Song 模型"""
    print(f"\n开始从 {csv_path} 导入歌曲数据...")
    print("=" * 60)

    songs_imported = 0
    songs_skipped = 0
    errors = 0

    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)

        for row_num, row in enumerate(reader, start=2):
            try:
                song_id = int(row['song_id'].strip())

                # 检查是否已存在
                if Song.objects.filter(id=song_id).exists():
                    songs_skipped += 1
                    continue

                song_name = row['song_name'].strip()
                artist = row['artist'].strip()
                play_url = row['play_url'].strip()
                duration_sec = int(row['duration_sec'].strip()) if row['duration_sec'].strip() else 0
                duration_category = row['duration_category'].strip()

                # 格式化时长
                minutes = duration_sec // 60
                seconds = duration_sec % 60
                duration_str = f"{minutes}分{seconds}秒"

                # 生成随机播放量 (1万 ~ 500万)
                hits = random.randint(10000, 5000000)

                # 生成随机的过去一年内的创建时间
                days_ago = random.randint(1, 365)
                createtime = timezone.now() - timedelta(days=days_ago)

                # 使用默认封面图片(根据歌曲ID生成不同的颜色)
                picurl = f"https://picsum.photos/seed/{song_id}/300/300"

                # 创建歌曲记录
                Song.objects.create(
                    id=song_id,
                    title=song_name,
                    outline=play_url,
                    picurl=picurl,
                    type=duration_category,  # 时长类别作为类型标签
                    content='',
                    author=artist,
                    hits=hits,
                    state='正常',
                    intro=duration_str,  # 时长信息放入简介
                    createtime=createtime
                )

                songs_imported += 1

                if songs_imported % 100 == 0:
                    print(f"已导入 {songs_imported} 首歌曲...")

            except Exception as e:
                errors += 1
                if errors <= 10:
                    print(f"第 {row_num} 行导入出错: {e}")
                continue

    print("=" * 60)
    print(f"导入完成！")
    print(f"  成功导入: {songs_imported} 首")
    print(f"  跳过(已存在): {songs_skipped} 首")
    print(f"  错误: {errors} 条")
    print(f"  数据库总歌曲数: {Song.objects.count()}")
    print("=" * 60)
    return songs_imported


if __name__ == '__main__':
    csv_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'netease_songs_processed.csv')

    if not os.path.exists(csv_file):
        print(f"错误: 找不到CSV文件 {csv_file}")
        sys.exit(1)

    print(f"CSV文件路径: {csv_file}")
    import_netease_songs(csv_file)
