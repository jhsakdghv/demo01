import os
import csv
import django
import sys
import random
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from user.models import User, Song


def create_test_users(count=50):
    """创建测试用户"""
    print(f"开始创建 {count} 个测试用户...")

    users_created = 0
    for i in range(1, count + 1):
        username = f"user{i:03d}"
        phone = f"138{random.randint(10000000, 99999999)}"

        # 检查是否已存在
        if User.objects.filter(username=username).exists():
            continue

        try:
            user = User.objects.create(
                username=username,
                phone=phone,
                nickname=f"用户{i}",
                email=f"user{i}@test.com",
                is_active=True
            )
            user.set_password("123456")  # 统一密码
            user.save()
            users_created += 1

            if users_created % 10 == 0:
                print(f"已创建 {users_created} 个用户...")

        except Exception as e:
            print(f"创建用户 {username} 时出错: {e}")
            continue

    print(f"用户创建完成！共创建 {users_created} 个新用户")
    return users_created


def import_songs_from_csv(csv_path):
    """从CSV文件导入歌曲数据"""
    print(f"\n开始从 {csv_path} 导入歌曲数据...")

    songs_imported = 0
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)

        for row in reader:
            try:
                song_id = int(row['id'].strip('"'))

                # 如果歌曲已存在，跳过
                if Song.objects.filter(id=song_id).exists():
                    continue

                # 解析创建时间
                createtime_str = row.get('createtime', '').strip('"')
                if createtime_str:
                    createtime = datetime.strptime(createtime_str, '%Y-%m-%d %H:%M:%S')
                else:
                    createtime = datetime.now()

                # 创建歌曲
                song = Song.objects.create(
                    id=song_id,
                    title=row['title'].strip('"'),
                    outline=row['outline'].strip('"'),
                    picurl=row['picurl'].strip('"'),
                    type=row['type'].strip('"'),
                    content=row['content'].strip('"'),
                    author=row['author'].strip('"'),
                    hits=int(row['hits'].strip('"')) if row['hits'].strip('"') else 0,
                    state=row['state'].strip('"'),
                    intro=row['intro'].strip('"'),
                    createtime=createtime
                )

                songs_imported += 1

                if songs_imported % 100 == 0:
                    print(f"已导入 {songs_imported} 首歌曲...")

            except Exception as e:
                print(f"导入第 {row.get('id')} 行时出错: {e}")
                continue

    print(f"歌曲导入完成！共导入 {songs_imported} 首新歌")
    return songs_imported


if __name__ == '__main__':
    print("=" * 60)
    print("开始初始化数据库...")
    print("=" * 60)

    # 创建50个测试用户
    create_test_users(50)

    # 导入CSV歌曲数据
    csv_file = '../datainfo.csv'
    import_songs_from_csv(csv_file)

    print("\n" + "=" * 60)
    print("数据库初始化完成！")
    print("=" * 60)
    print(f"\n测试账号信息：")
    print(f"用户名格式: user001 ~ user050")
    print(f"统一密码: 123456")
    print(f"\n示例登录：")
    print(f"  用户名: user001")
    print(f"  密码: 123456")
    print("=" * 60)
