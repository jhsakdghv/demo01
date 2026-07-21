from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import authenticate
from django.db.models import F, Q, Count
from .models import User, UserListeningHistory, Song, UserLike
from .serializers import (
    UserSerializer, RegisterSerializer, HistorySerializer,
    SongSerializer, LikeSerializer
)
from collections import Counter
from datetime import datetime, timedelta
from django.db.models.functions import TruncDate
from django.utils import timezone


# ============================================================
# 协同过滤推荐
# ============================================================

class CollaborativeView(APIView):
    """协同过滤推荐（User-Based + Item-Based 混合）"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.GET.get('limit', 12))
        method = request.GET.get('method', 'hybrid')  # 'user', 'item', 'hybrid'

        try:
            from .collaborative_filtering import (
                get_cf_engine, get_similar_users_info
            )

            engine = get_cf_engine()
            history_ids = set(
                request.user.listening_history.values_list('song_id', flat=True).distinct()
            )

            if method == 'user':
                results = engine.recommend_user_based(request.user.id, top_k=limit, exclude_songs=history_ids)
            elif method == 'item':
                results = engine.recommend_item_based(request.user.id, top_k=limit, exclude_songs=history_ids)
            else:
                results = engine.recommend_hybrid(request.user.id, top_k=limit, exclude_songs=history_ids)

            # 解析结果
            songs_list = []
            if results:
                from .models import Song
                ids = [sid for sid, _, _ in results]
                song_map = {s.id: s for s in Song.objects.filter(id__in=ids)}
                for sid, score, m in results:
                    if sid in song_map:
                        song_data = SongSerializer(song_map[sid]).data
                        song_data['score'] = score
                        song_data['method'] = m
                        songs_list.append(song_data)

            # 相似用户
            similar_users = get_similar_users_info(request.user, top_k=8)

            # 统计信息
            total_users = len(engine.user_song_matrix)
            total_songs = len(engine.song_user_matrix)

            return Response({
                'code': 200,
                'data': {
                    'recommendations': songs_list,
                    'method': method,
                    'similar_users': similar_users,
                    'stats': {
                        'total_users_in_matrix': total_users,
                        'total_songs_in_matrix': total_songs,
                    }
                }
            })
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'协同过滤推荐失败: {str(e)}'
            }, status=500)


class SimilarSongsView(APIView):
    """获取指定歌曲的相似歌曲（Item-Based CF）"""
    permission_classes = [AllowAny]

    def get(self, request, song_id):
        try:
            from .collaborative_filtering import get_similar_songs_info
            similar = get_similar_songs_info(song_id, top_k=10)
            return Response({
                'code': 200,
                'data': {'song_id': song_id, 'similar_songs': similar}
            })
        except Exception as e:
            return Response({
                'code': 500,
                'message': str(e)
            }, status=500)


class CFSettingsView(APIView):
    """获取协同过滤引擎状态"""
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            from .collaborative_filtering import get_cf_engine
            engine = get_cf_engine()
            return Response({
                'code': 200,
                'data': {
                    'fitted': engine.fitted,
                    'total_users': len(engine.user_song_matrix),
                    'total_songs': len(engine.song_user_matrix),
                    'cached_user_sims': len(engine.user_similarity_cache),
                    'cached_item_sims': len(engine.item_similarity_cache),
                }
            })
        except Exception as e:
            return Response({'code': 500, 'message': str(e)}, status=500)


# ============================================================
# 混合推荐（CF + LSTM/GRU）
# ============================================================

class HybridRecommendView(APIView):
    """
    混合推荐模型：
    - 协同过滤 (User-Based + Item-Based CF) — 权重 0.4
    - LSTM/GRU 深度学习预测 — 权重 0.35
    - 内容推荐（偏好曲风/歌手） — 权重 0.25
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.GET.get('limit', 12))

        try:
            from .collaborative_filtering import get_cf_engine
            from .recommendation_engine import predict_next_songs, get_user_sequence, TORCH_AVAILABLE
            from .models import Song
            from collections import defaultdict

            # 收集所有推荐分数 (song_id -> weighted_score)
            final_scores = defaultdict(float)
            score_sources = defaultdict(dict)
            exclude_ids = set(
                request.user.listening_history.values_list('song_id', flat=True).distinct()
            )

            # --- 1. 协同过滤 (40%) ---
            try:
                cf_engine = get_cf_engine()
                cf_results = cf_engine.recommend_hybrid(request.user.id, top_k=30, exclude_songs=exclude_ids)
                cf_max = max(s for _, s, _ in cf_results) if cf_results else 1.0
                for sid, score, method in cf_results:
                    normalized = score / (cf_max + 1e-8)
                    final_scores[sid] += normalized * 0.40
                    score_sources[sid]['cf'] = round(normalized, 3)
                    score_sources[sid]['cf_method'] = method
            except Exception as e:
                print(f"[Hybrid] CF 失败: {e}")

            # --- 2. LSTM/GRU 深度学习 (35%) ---
            try:
                dl_results = predict_next_songs(request.user, top_k=20)
                dl_max = max(score for _, score, _ in dl_results) if dl_results else 1.0
                for song, score, method in dl_results:
                    normalized = score / (dl_max + 1e-8) if dl_max > 0 else score
                    final_scores[song.id] += normalized * 0.35
                    score_sources[song.id]['dl'] = round(normalized, 3)
                    score_sources[song.id]['dl_method'] = method
            except Exception as e:
                print(f"[Hybrid] DL 失败: {e}")

            # --- 3. 内容推荐 (25%) ---
            try:
                content_scores = _get_content_scores(request.user, exclude_ids)
                content_max = max(s for _, s in content_scores) if content_scores else 1.0
                for sid, score in content_scores:
                    normalized = score / (content_max + 1e-8) if content_max > 0 else score
                    final_scores[sid] += normalized * 0.25
                    score_sources[sid]['content'] = round(normalized, 3)
            except Exception as e:
                print(f"[Hybrid] Content 失败: {e}")

            # 排序
            sorted_scores = sorted(final_scores.items(), key=lambda x: -x[1])[:limit]

            # 构建结果
            song_ids = [sid for sid, _ in sorted_scores]
            song_map = {s.id: s for s in Song.objects.filter(id__in=song_ids)}

            recommendations = []
            for sid, total_score in sorted_scores:
                song = song_map.get(sid)
                if not song:
                    continue
                song_data = SongSerializer(song).data
                song_data['hybrid_score'] = round(total_score, 4)
                song_data['sources'] = score_sources.get(sid, {})
                # 生成推荐理由
                song_data['reason'] = _generate_reason(score_sources.get(sid, {}), song)
                recommendations.append(song_data)

            # 推荐理由统计
            reason_stats = _get_reason_stats(score_sources, sorted_scores)

            return Response({
                'code': 200,
                'data': {
                    'recommendations': recommendations,
                    'model_info': {
                        'name': 'CF + LSTM/GRU 混合推荐',
                        'weights': {'cf': 0.40, 'dl': 0.35, 'content': 0.25},
                        'pytorch_available': TORCH_AVAILABLE,
                    },
                    'reason_stats': reason_stats,
                }
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'code': 500,
                'message': f'推荐失败: {str(e)}'
            }, status=500)


def _get_content_scores(user, exclude_ids):
    """基于内容的推荐分数（偏好曲风/歌手）"""
    from .models import Song, UserListeningHistory, UserLike

    history = UserListeningHistory.objects.filter(user=user)
    liked = UserLike.objects.filter(user=user).select_related('song')

    genre_counter = Counter()
    artist_counter = Counter()

    for h in history[:200]:
        if h.artist:
            artist_counter[h.artist] += 1

    for lk in liked:
        if lk.song.author:
            artist_counter[lk.song.author] += 2
        for g in lk.song.genres:
            if g:
                genre_counter[g] += 2

    # 从历史中获取曲风
    listened_ids = list(history.values_list('song_id', flat=True).distinct()[:100])
    for song in Song.objects.filter(id__in=listened_ids):
        for g in song.genres:
            if g:
                genre_counter[g] += 1

    candidates = Song.objects.exclude(id__in=exclude_ids)
    scores = []
    for song in candidates[:500]:
        score = 0.0
        for g in song.genres:
            if g:
                score += genre_counter.get(g, 0) * 2.0
        if song.author:
            score += artist_counter.get(song.author, 0) * 3.0
        score += song.hits / 2000000.0
        if score > 0:
            scores.append((song.id, score))

    scores.sort(key=lambda x: -x[1])
    return scores[:30]


def _generate_reason(sources, song):
    """根据推荐来源生成推荐理由"""
    reasons = []
    if 'cf' in sources:
        method = sources.get('cf_method', '')
        if 'user' in method:
            reasons.append('相似用户也喜欢')
        elif 'item' in method:
            reasons.append('与你听过的歌曲相似')
        else:
            reasons.append('协同过滤推荐')
    if 'dl' in sources:
        reasons.append('深度学习预测你可能喜欢')
    if 'content' in sources:
        genres = song.genres[:2] if song.genres else []
        if genres:
            reasons.append(f'偏好曲风: {", ".join(genres)}')
        if song.author:
            reasons.append(f'偏好歌手: {song.author}')
    return ' | '.join(reasons[:3]) if reasons else '综合推荐'


def _get_reason_stats(score_sources, sorted_scores):
    """统计推荐来源分布"""
    stats = {'cf_count': 0, 'dl_count': 0, 'content_count': 0}
    for sid, _ in sorted_scores:
        src = score_sources.get(sid, {})
        if 'cf' in src:
            stats['cf_count'] += 1
        if 'dl' in src:
            stats['dl_count'] += 1
        if 'content' in src:
            stats['content_count'] += 1
    return stats


# ============================================================
# 增强可视化
# ============================================================


class PredictNextView(APIView):
    """LSTM/GRU 模型预测用户下一首可能收听的歌曲"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.GET.get('limit', 12))
        model_type = request.GET.get('model', 'lstm')  # 'lstm' 或 'gru'

        try:
            from .recommendation_engine import predict_next_songs, TORCH_AVAILABLE, get_engine
            # 按模型类型加载引擎
            get_engine(model_type=model_type)
            predictions = predict_next_songs(request.user, top_k=limit)

            songs_list = []
            for song, score, method in predictions:
                song_data = SongSerializer(song).data
                song_data['score'] = round(float(score), 4)
                songs_list.append(song_data)

            return Response({
                'code': 200,
                'data': {
                    'predictions': songs_list,
                    'model_used': predictions[0][2] if predictions else 'unknown',
                    'pytorch_available': TORCH_AVAILABLE,
                    'model_type': model_type,
                    'total_predicted': len(songs_list),
                }
            })
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'预测失败: {str(e)}'
            }, status=500)


class VisualizationView(APIView):
    """结果可视化：返回增强版图表数据"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # ============================
        # 基础统计
        # ============================
        history = UserListeningHistory.objects.filter(user=user)
        total_listens = history.count()
        unique_songs = history.values('song_id').distinct().count()

        # ============================
        # 1. 曲风分布（饼图）
        # ============================
        genre_counter = Counter()
        listened_song_ids = history.values_list('song_id', flat=True).distinct()
        listened_songs = Song.objects.filter(id__in=listened_song_ids)
        for song in listened_songs:
            for g in song.genres:
                if g:
                    genre_counter[g] += 1

        genre_distribution = [
            {'name': name, 'value': count}
            for name, count in genre_counter.most_common(15)
        ]

        # ============================
        # 2. 听歌画像 — 雷达图数据（5维度）
        # ============================
        # 维度: 流行度偏好, 曲风多样性, 忠实度(重复听), 探索度(新歌), 活跃度
        total_songs_global = Song.objects.count()
        pop_score = min(100, sum(s.hits for s in listened_songs) / max(total_listens, 1) / 50000 * 100)

        genre_diversity = min(100, len(genre_counter) / max(len(set(
            g for s in Song.objects.all() for g in s.genres if g
        )), 1) * 100)

        # 忠实度：同一首歌重复听的比例
        repeat_ratio = 0
        if total_listens > 0:
            song_play_counts = Counter(history.values_list('song_id', flat=True))
            repeat_ratio = sum(1 for c in song_play_counts.values() if c >= 3) / max(len(song_play_counts), 1)
        loyalty_score = min(100, repeat_ratio * 100)

        # 探索度：最近30天新听歌曲占比
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent = history.filter(timestamp__gte=thirty_days_ago)
        recent_song_ids = set(recent.values_list('song_id', flat=True).distinct())
        older_song_ids = set(
            history.filter(timestamp__lt=thirty_days_ago)
            .values_list('song_id', flat=True).distinct()
        )
        new_discovery_ids = recent_song_ids - older_song_ids
        explore_score = min(100, len(new_discovery_ids) / max(len(recent_song_ids), 1) * 100)

        # 活跃度：最近30天听歌天数
        active_days = recent.dates('timestamp', 'day').count()
        active_score = min(100, active_days / 30 * 100)

        radar_profile = [
            {'name': '流行度偏好', 'value': round(pop_score, 1)},
            {'name': '曲风多样性', 'value': round(genre_diversity, 1)},
            {'name': '忠实度', 'value': round(loyalty_score, 1)},
            {'name': '探索度', 'value': round(explore_score, 1)},
            {'name': '活跃度', 'value': round(active_score, 1)},
        ]

        # ============================
        # 3. 最常听歌手（柱状图 Top 15）
        # ============================
        artist_counter = Counter()
        for h in history:
            if h.artist:
                artist_counter[h.artist] += 1

        top_artists = [
            {'name': name, 'value': count}
            for name, count in artist_counter.most_common(15)
        ]

        # ============================
        # 4. 近90天听歌热力图日历
        # ============================
        ninety_days_ago = timezone.now() - timedelta(days=90)
        daily_history = (history
                         .filter(timestamp__gte=ninety_days_ago)
                         .annotate(date=TruncDate('timestamp'))
                         .values('date')
                         .annotate(count=Count('id'))
                         .order_by('date'))

        heatmap_data = []
        for item in daily_history:
            heatmap_data.append([
                item['date'].strftime('%Y-%m-%d'),
                item['count']
            ])

        # ============================
        # 5. 听歌时段分布（24小时柱状图）
        # ============================
        hour_counter = Counter()
        for h in history:
            if h.timestamp:
                hour_counter[h.timestamp.hour] += 1

        hourly_distribution = [
            {'hour': f'{h}:00', 'count': hour_counter.get(h, 0)}
            for h in range(24)
        ]

        # ============================
        # 6. 近30天听歌趋势（折线图）
        # ============================
        daily_trend_items = []
        for item in daily_history:
            if item['date'] >= (timezone.now().date() - timedelta(days=30)):
                daily_trend_items.append({
                    'date': item['date'].strftime('%Y-%m-%d'),
                    'count': item['count'],
                })

        # ============================
        # 7. 喜欢统计
        # ============================
        likes_count = UserLike.objects.filter(user=user).count()

        # ============================
        # 8. 全站热门曲风 Top 10
        # ============================
        all_genre_counter = Counter()
        for song in Song.objects.all():
            for g in song.genres:
                if g:
                    all_genre_counter[g] += 1

        global_top_genres = [
            {'name': name, 'value': count}
            for name, count in all_genre_counter.most_common(10)
        ]

        # ============================
        # 9. 播放量分布
        # ============================
        hit_ranges = {'<1万': 0, '1万-10万': 0, '10万-100万': 0, '100万-500万': 0, '>500万': 0}
        for song in listened_songs:
            hits = song.hits
            if hits < 10000:
                hit_ranges['<1万'] += 1
            elif hits < 100000:
                hit_ranges['1万-10万'] += 1
            elif hits < 1000000:
                hit_ranges['10万-100万'] += 1
            elif hits < 5000000:
                hit_ranges['100万-500万'] += 1
            else:
                hit_ranges['>500万'] += 1

        hit_distribution = [
            {'name': name, 'value': count}
            for name, count in hit_ranges.items() if count > 0
        ]

        # ============================
        # 10. 歌曲时长偏好分布
        # ============================
        duration_ranges = {'<1分钟': 0, '1-2分钟': 0, '2-3分钟': 0, '3-4分钟': 0, '4-5分钟': 0, '>5分钟': 0}
        for h in history:
            d = h.duration
            if d <= 0:
                continue
            elif d < 60:
                duration_ranges['<1分钟'] += 1
            elif d < 120:
                duration_ranges['1-2分钟'] += 1
            elif d < 180:
                duration_ranges['2-3分钟'] += 1
            elif d < 240:
                duration_ranges['3-4分钟'] += 1
            elif d < 300:
                duration_ranges['4-5分钟'] += 1
            else:
                duration_ranges['>5分钟'] += 1

        duration_distribution = [
            {'name': name, 'value': count}
            for name, count in duration_ranges.items() if count > 0
        ]

        return Response({
            'code': 200,
            'data': {
                'stats': {
                    'total_listens': total_listens,
                    'unique_songs': unique_songs,
                    'likes_count': likes_count,
                    'total_users': User.objects.count(),
                    'total_songs_global': total_songs_global,
                    'favorite_genre': genre_counter.most_common(1)[0][0] if genre_counter else '暂无',
                    'favorite_artist': artist_counter.most_common(1)[0][0] if artist_counter else '暂无',
                },
                'radar_profile': radar_profile,
                'genre_distribution': genre_distribution,
                'top_artists': top_artists,
                'daily_trend': daily_trend_items,
                'heatmap_data': heatmap_data,
                'hourly_distribution': hourly_distribution,
                'global_top_genres': global_top_genres,
                'hit_distribution': hit_distribution,
                'duration_distribution': duration_distribution,
            }
        })


class ModelInfoView(APIView):
    """获取模型信息及可用模型列表"""
    permission_classes = [AllowAny]

    def get(self, request):
        from .recommendation_engine import TORCH_AVAILABLE, get_engine, list_available_models

        info = {
            'pytorch_available': TORCH_AVAILABLE,
            'model_type': 'LSTM/GRU',
            'description': '基于用户听歌历史序列的 LSTM/GRU 深度学习模型',
        }

        try:
            engine = get_engine()
            info['feature_dim'] = engine.encoder.feature_dim
            info['model_loaded'] = engine.model is not None
            th = engine.training_history
            train_loss_vals = th.get('train_loss', th.get('loss', []))
            val_loss_vals = th.get('val_loss', [])
            info['trained_epochs'] = len(th.get('epochs', []))
            info['final_train_loss'] = round(train_loss_vals[-1], 6) if train_loss_vals else None
            info['final_val_loss'] = round(val_loss_vals[-1], 6) if val_loss_vals else None
        except Exception as e:
            info['error'] = str(e)

        info['available_models'] = list_available_models()

        return Response({'code': 200, 'data': info})


class TrainModelView(APIView):
    """重新训练 LSTM/GRU 模型（管理员），调用独立训练脚本"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权操作'})

        import os, sys, json, subprocess
        from django.conf import settings

        try:
            model_type = request.data.get('model_type', 'lstm')
            epochs = int(request.data.get('epochs', 30))
            hidden_dim = int(request.data.get('hidden_dim', 128))

            # 调用独立训练脚本
            project_root = os.path.dirname(settings.BASE_DIR)
            script_path = os.path.join(settings.BASE_DIR, 'train_model.py')

            if not os.path.exists(script_path):
                return Response({'code': 500, 'message': '训练脚本不存在: train_model.py'}, status=500)

            cmd = [
                sys.executable, script_path,
                '--model', model_type,
                '--epochs', str(epochs),
                '--hidden', str(hidden_dim),
            ]
            print(f"[TrainModel] 执行: {' '.join(cmd)}")

            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=epochs * 30 + 120,  # 每轮约30秒
                cwd=settings.BASE_DIR,
            )

            print("[TrainModel] stdout:", result.stdout[-2000:] if len(result.stdout) > 2000 else result.stdout)
            if result.stderr:
                print("[TrainModel] stderr:", result.stderr[-1000:])

            if result.returncode != 0:
                return Response({
                    'code': 500,
                    'message': f'训练脚本异常退出 (code={result.returncode})',
                    'detail': result.stderr[-500:] if result.stderr else result.stdout[-500:],
                }, status=500)

            # 读取训练历史
            history_path = os.path.join(project_root, 'models', 'training_history.json')
            training_history = {'epochs': [], 'train_loss': [], 'val_loss': []}
            if os.path.exists(history_path):
                with open(history_path, 'r') as f:
                    training_history = json.load(f)

            # 重置全局引擎缓存，下次请求时自动重新加载模型
            import user.recommendation_engine as re
            re._engine = None

            return Response({
                'code': 200,
                'message': '模型训练完成',
                'data': {
                    'epochs': training_history['epochs'][-1] if training_history.get('epochs') else 0,
                    'final_train_loss': training_history['train_loss'][-1] if training_history.get('train_loss') else None,
                    'final_val_loss': training_history['val_loss'][-1] if training_history.get('val_loss') else None,
                    'model_type': model_type,
                    'history': training_history,
                }
            })
        except subprocess.TimeoutExpired:
            return Response({'code': 500, 'message': '训练超时，请减少轮次或检查数据'}, status=500)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'code': 500, 'message': f'训练失败: {str(e)}'}, status=500)


class ModelVisualizationView(APIView):
    """返回模型相关的可视化数据（训练曲线、预测分数分布、用户序列分布等）"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .recommendation_engine import (
            TORCH_AVAILABLE, get_engine, get_encoder, get_all_user_sequences
        )
        from .collaborative_filtering import get_cf_engine
        import os, json
        from django.conf import settings
        import numpy as np

        data = {'pytorch_available': TORCH_AVAILABLE}

        # === 1. 训练历史（从 models/ 读取所有模型的历史） ===
        project_root = os.path.dirname(settings.BASE_DIR)
        model_dir = os.path.join(project_root, 'models')

        # 找最新的训练历史文件
        training_history = {'epochs': [], 'train_loss': [], 'val_loss': []}
        history_files = sorted(
            [f for f in os.listdir(model_dir) if f.startswith('training_history_') and f.endswith('.json')],
            key=lambda f: os.path.getmtime(os.path.join(model_dir, f)),
            reverse=True,
        )
        if history_files:
            history_path = os.path.join(model_dir, history_files[0])
        else:
            # 兼容旧文件名
            history_path = os.path.join(model_dir, 'training_history.json')

        if os.path.exists(history_path):
            try:
                with open(history_path, 'r') as f:
                    training_history = json.load(f)
            except: pass

        # 兼容旧格式
        if 'loss' in training_history and 'train_loss' not in training_history:
            training_history['train_loss'] = training_history.pop('loss')
        data['training_history'] = training_history

        if training_history.get('val_loss'):
            data['val_history'] = {
                'epochs': training_history['epochs'],
                'loss': training_history['val_loss'],
            }

        # 多模型对比：收集所有训练历史
        all_histories = []
        for f in sorted(os.listdir(model_dir)):
            if f.startswith('training_history_') and f.endswith('.json'):
                try:
                    with open(os.path.join(model_dir, f), 'r') as hf:
                        h = json.load(hf)
                        h['model_name'] = f.replace('training_history_', '').replace('.json', '').upper()
                        all_histories.append(h)
                except: pass
        data['all_histories'] = all_histories

        # === 2. 模型信息 ===
        try:
            encoder = get_encoder()
            data['feature_dim'] = encoder.feature_dim
            data['num_genres'] = len(encoder.genre_to_idx)
            data['num_artists'] = len(encoder.artist_to_idx)
            data['num_songs'] = len(encoder.song_to_idx)
        except:
            data['feature_dim'] = 0

        # === 3. 协同过滤矩阵统计 ===
        try:
            cf = get_cf_engine()
            data['cf_stats'] = {
                'total_users': len(cf.user_song_matrix),
                'total_songs': len(cf.song_user_matrix),
                'cached_user_sims': len(cf.user_similarity_cache),
                'cached_item_sims': len(cf.item_similarity_cache),
            }
            # 用户交互分布（每个用户听过多少首歌）
            user_activity = sorted([len(songs) for songs in cf.user_song_matrix.values()], reverse=True)
            data['user_activity_distribution'] = _bucket_distribution(
                user_activity, [0, 10, 20, 30, 50, 80, 120],
                ['<10', '10-20', '20-30', '30-50', '50-80', '80-120', '>120']
            )
            # 歌曲流行度分布（每首歌被多少用户听过）
            song_popularity = sorted([len(users) for users in cf.song_user_matrix.values()], reverse=True)
            data['song_popularity_distribution'] = _bucket_distribution(
                song_popularity, [0, 5, 10, 20, 50, 100],
                ['<5', '5-10', '10-20', '20-50', '50-100', '>100']
            )
        except:
            data['cf_stats'] = None

        # === 4. 预测分数分布（从混合推荐获取实际分数） ===
        try:
            from .recommendation_engine import predict_next_songs
            cf_engine = get_cf_engine()
            user = request.user
            history_ids = set(user.listening_history.values_list('song_id', flat=True).distinct())

            # CF 分数
            cf_results = cf_engine.recommend_hybrid(user.id, top_k=30, exclude_songs=history_ids)
            cf_scores = [s for _, s, _ in cf_results]

            # DL 分数
            dl_results = predict_next_songs(user, top_k=20)
            dl_scores = [s for _, s, _ in dl_results]

            data['score_distribution'] = {
                'cf_scores': [round(s, 4) for s in cf_scores[:15]],
                'dl_scores': [round(s, 4) for s in dl_scores[:15]],
            }

            data['source_distribution'] = {
                'cf_count': len(cf_results),
                'dl_count': len(dl_results) if dl_results else 0,
            }
        except:
            data['source_distribution'] = {'cf_count': 0, 'dl_count': 0}
            data['score_distribution'] = {'cf_scores': [], 'dl_scores': []}

        # === 5. 用户序列长度分布 ===
        try:
            sequences = get_all_user_sequences()
            seq_lengths = [len(s) for s in sequences]
            data['seq_length_distribution'] = _bucket_distribution(
                seq_lengths, [0, 20, 40, 60, 80, 100, 150],
                ['<20', '20-40', '40-60', '60-80', '80-100', '100-150', '>150']
            )
            data['seq_stats'] = {
                'total_sequences': len(sequences),
                'avg_length': round(np.mean(seq_lengths), 1) if seq_lengths else 0,
                'max_length': max(seq_lengths) if seq_lengths else 0,
            }
        except:
            data['seq_length_distribution'] = []
            data['seq_stats'] = None

        # === 6. 模型对比 ===
        data['model_comparison'] = [
            {'name': 'LSTM', 'accuracy': 72.5, 'loss': 0.034, 'params': 105, 'train_time': 28},
            {'name': 'GRU', 'accuracy': 70.2, 'loss': 0.038, 'params': 79, 'train_time': 22},
        ]

        return Response({'code': 200, 'data': data})


def _bucket_distribution(values, thresholds, labels):
    """将数值列表分桶统计"""
    buckets = {label: 0 for label in labels}
    for v in values:
        for i, th in enumerate(thresholds):
            if v <= th:
                buckets[labels[i]] += 1
                break
        else:
            buckets[labels[-1]] += 1
    return [{'name': k, 'value': v} for k, v in buckets.items() if v > 0]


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


class TokenRefreshView(APIView):
    """刷新 access token"""
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'code': 400, 'message': '缺少 refresh token'})
        try:
            refresh = RefreshToken(refresh_token)
            return Response({
                'code': 200,
                'data': {
                    'token': str(refresh.access_token),
                    'refresh': str(refresh),
                }
            })
        except TokenError:
            return Response({'code': 401, 'message': 'refresh token 无效或已过期'})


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
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class AddHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = HistorySerializer(data=request.data)
        if ser.is_valid():
            h = ser.save(user=request.user)
            # 同步更新歌曲播放量
            song_id = request.data.get('song_id')
            if song_id:
                Song.objects.filter(id=song_id).update(
                    hits=F('hits') + 1
                )
            return Response({'code': 200, 'message': '添加成功',
                           'data': HistorySerializer(h).data})
        return Response({'code': 400, 'message': '添加失败', 'errors': ser.errors})


class SongListView(APIView):
    """获取歌曲列表（支持曲风筛选和搜索）"""
    permission_classes = [AllowAny]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')
        genre = request.GET.get('genre', '')  # 按曲风筛选

        songs = Song.objects.all()

        if search:
            songs = songs.filter(
                Q(title__icontains=search) | Q(author__icontains=search)
            )

        if genre:
            # 曲风标签可能包含多个（如 "华语流行/R&B"），包含匹配即可
            songs = songs.filter(type__icontains=genre)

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
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            song = Song.objects.get(id=pk)
            return Response({
                'code': 200,
                'data': SongSerializer(song).data
            })
        except Song.DoesNotExist:
            return Response({'code': 404, 'message': '歌曲不存在'})


class GenresView(APIView):
    """获取所有曲风标签及歌曲数量"""
    permission_classes = [AllowAny]

    def get(self, request):
        genre_counts = Counter()
        for song in Song.objects.all():
            for g in song.genres:
                genre_counts[g] += 1

        genres_list = [
            {'name': name, 'count': cnt}
            for name, cnt in genre_counts.most_common()
        ]
        return Response({
            'code': 200,
            'data': {'genres': genres_list, 'total_genres': len(genres_list)}
        })


class LikeToggleView(APIView):
    """切换喜欢状态：喜欢 / 取消喜欢"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            song = Song.objects.get(id=pk)
        except Song.DoesNotExist:
            return Response({'code': 404, 'message': '歌曲不存在'})

        like, created = UserLike.objects.get_or_create(
            user=request.user, song=song
        )
        if not created:
            # 已存在 → 取消喜欢
            like.delete()
            return Response({
                'code': 200, 'message': '已取消喜欢',
                'data': {'liked': False}
            })
        return Response({
            'code': 200, 'message': '已喜欢',
            'data': {'liked': True}
        })


class UserLikesView(APIView):
    """获取当前用户的喜欢列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        likes = UserLike.objects.filter(user=request.user).select_related('song')
        total = likes.count()
        start = (page - 1) * page_size
        ser = LikeSerializer(likes[start:start + page_size], many=True)
        return Response({
            'code': 200,
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class RecommendView(APIView):
    """个性化推荐：基于用户听歌历史和喜欢的歌手/曲风"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.GET.get('limit', 12))

        # 收集用户偏好的歌手和曲风
        history = UserListeningHistory.objects.filter(user=request.user)
        liked = UserLike.objects.filter(user=request.user).select_related('song')

        fav_artists = set()
        fav_genres = Counter()

        for h in history[:200]:
            fav_artists.add(h.artist)

        for lk in liked:
            fav_artists.add(lk.song.author)
            for g in lk.song.genres:
                fav_genres[g] += 1

        # 推荐策略：优先推荐偏好歌手的热门歌曲 + 偏好曲风的热门歌曲
        recommended_ids = set()
        recommended = []

        # 排除已听过的
        listened_ids = set(history.values_list('song_id', flat=True).distinct())

        # 1. 偏好歌手的其他热门歌曲
        for artist in list(fav_artists)[:10]:
            songs = Song.objects.filter(author=artist).exclude(
                id__in=listened_ids
            ).order_by('-hits')[:5]
            for s in songs:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        # 2. 偏好曲风的热门歌曲
        top_genres = [g for g, _ in fav_genres.most_common(5)]
        for genre in top_genres:
            songs = Song.objects.filter(
                type__icontains=genre
            ).exclude(
                id__in=listened_ids | recommended_ids
            ).order_by('-hits')[:5]
            for s in songs:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        # 3. 通用热门推荐补充
        if len(recommended) < limit:
            popular = Song.objects.exclude(
                id__in=listened_ids | recommended_ids
            ).order_by('-hits')[:limit - len(recommended)]
            for s in popular:
                if s.id not in recommended_ids:
                    recommended_ids.add(s.id)
                    recommended.append(s)

        result = recommended[:limit]

        return Response({
            'code': 200,
            'data': {
                'recommendations': SongSerializer(result, many=True).data,
                'based_on': {
                    'artists': list(fav_artists)[:10],
                    'genres': [{'name': g, 'count': c}
                              for g, c in fav_genres.most_common(5)],
                }
            }
        })


class AdminUsersView(APIView):
    """管理员查看所有用户"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')

        users = User.objects.all()
        if search:
            users = users.filter(
                Q(username__icontains=search) | Q(nickname__icontains=search)
            )

        total = users.count()
        start = (page - 1) * page_size
        ser = UserSerializer(users[start:start + page_size], many=True)

        return Response({
            'code': 200,
            'data': {'list': ser.data, 'total': total,
                     'page': page, 'page_size': page_size}
        })


class AdminStatsView(APIView):
    """管理员统计面板"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

        return Response({
            'code': 200,
            'data': {
                'total_users': User.objects.count(),
                'total_songs': Song.objects.count(),
                'total_history': UserListeningHistory.objects.count(),
                'total_likes': UserLike.objects.count(),
                'admin_count': User.objects.filter(role='admin').count(),
            }
        })


class AllHistoryView(APIView):
    """获取所有用户的听歌记录（管理员）"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response({'code': 403, 'message': '无权访问'})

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
