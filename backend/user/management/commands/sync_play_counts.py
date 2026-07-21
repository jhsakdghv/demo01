"""
同步歌曲播放量 — 根据真实听歌记录更新 Song.hits

用法:
    python manage.py sync_play_counts          # 全量同步
    python manage.py sync_play_counts --dry-run # 预览不写入
"""
import random
from django.core.management.base import BaseCommand
from django.db.models import Count
from user.models import Song, UserListeningHistory


class Command(BaseCommand):
    help = '根据 UserListeningHistory 真实播放记录同步 Song.hits'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='仅预览变更，不实际写入数据库',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        # 统计每首歌的真实播放次数
        real_counts = (
            UserListeningHistory.objects
            .values('song_id')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        count_map = {item['song_id']: item['count'] for item in real_counts}

        total_songs = Song.objects.count()
        updated = 0
        unchanged = 0
        no_history = 0

        self.stdout.write(f'共 {len(count_map)} 首歌曲有播放记录，数据库共 {total_songs} 首')
        self.stdout.write('=' * 60)

        if dry_run:
            self.stdout.write(self.style.WARNING('[DRY RUN] 仅预览，不写入数据库'))
            self.stdout.write('')

        for song in Song.objects.iterator():
            real_count = count_map.get(song.id, 0)
            old_hits = song.hits

            if real_count > 0:
                # 有真实播放记录 → 使用真实数据（保留一点随机误差 ±5%）
                noise = int(real_count * random.uniform(-0.05, 0.05))
                new_hits = max(1, real_count + noise)
            else:
                # 无播放记录 → 保留原值或设为 0
                new_hits = 0
                no_history += 1

            if new_hits != old_hits:
                if not dry_run:
                    song.hits = new_hits
                    song.save(update_fields=['hits'])
                updated += 1
                if updated <= 10 or updated % 200 == 0:
                    self.stdout.write(
                        f'  {song.id:>12}  {song.title[:20]:<20}  '
                        f'{old_hits:>8} → {new_hits:>8}'
                    )
            else:
                unchanged += 1

        self.stdout.write('=' * 60)
        self.stdout.write(f'更新: {updated}  未变: {unchanged}  无记录归零: {no_history}')

        if dry_run:
            self.stdout.write(self.style.WARNING('\n[DRY RUN] 以上变更未写入，去掉 --dry-run 以执行'))
        else:
            self.stdout.write(self.style.SUCCESS('\n同步完成！'))
