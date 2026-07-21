"""
============================================================
协同过滤推荐引擎
- User-Based CF: 找相似用户，推荐他们喜欢但目标用户没听过的歌
- Item-Based CF: 基于歌曲共现矩阵找相似歌曲
- 混合权重策略
============================================================
"""
import numpy as np
from collections import Counter, defaultdict
from django.db.models import Count, Q


class CollaborativeFilteringEngine:
    """协同过滤推荐引擎"""

    def __init__(self):
        self.user_song_matrix = {}       # user_id -> {song_id: play_count}
        self.song_user_matrix = {}       # song_id -> {user_id: play_count}
        self.user_similarity_cache = {}  # user_id -> [(other_user_id, sim), ...]
        self.item_similarity_cache = {}  # song_id -> [(song_id, sim), ...]
        self.fitted = False

    def fit(self, users_queryset, histories_queryset=None, likes_queryset=None):
        """
        构建用户-歌曲交互矩阵。
        权重：喜欢 = 3.0, 完整听完 = 2.0, 播放 = 1.0
        """
        from .models import UserListeningHistory, UserLike, Song
        from django.contrib.auth import get_user_model
        User = get_user_model()

        self.user_song_matrix = {}
        self.song_user_matrix = defaultdict(lambda: defaultdict(float))

        # 1. 听歌记录（权重 1.0）
        print("[CF] 加载听歌历史...")
        if histories_queryset is None:
            histories_queryset = UserListeningHistory.objects.all()

        for h in histories_queryset.iterator(chunk_size=5000):
            uid = h.user_id
            sid = h.song_id
            w = 2.0 if (h.duration and h.duration >= 180) else 1.0
            if uid not in self.user_song_matrix:
                self.user_song_matrix[uid] = defaultdict(float)
            self.user_song_matrix[uid][sid] += w
            self.song_user_matrix[sid][uid] += w

        # 2. 喜欢记录（权重 3.0）
        print("[CF]  加载喜欢记录...")
        if likes_queryset is None:
            likes_queryset = UserLike.objects.all()

        for lk in likes_queryset.iterator(chunk_size=5000):
            uid = lk.user_id
            sid = lk.song_id
            if uid not in self.user_song_matrix:
                self.user_song_matrix[uid] = defaultdict(float)
            self.user_song_matrix[uid][sid] += 3.0
            self.song_user_matrix[sid][uid] += 3.0

        self.fitted = True

        # 统计
        n_users = len(self.user_song_matrix)
        n_songs = len(self.song_user_matrix)
        n_interactions = sum(len(songs) for songs in self.user_song_matrix.values())
        print(f"[CF] 矩阵构建完成: {n_users} 用户, {n_songs} 歌曲, {n_interactions} 交互")

    def _cosine_similarity(self, vec1, vec2):
        """计算余弦相似度"""
        common_keys = set(vec1.keys()) & set(vec2.keys())
        if not common_keys:
            return 0.0

        dot = sum(vec1[k] * vec2[k] for k in common_keys)
        norm1 = np.sqrt(sum(v ** 2 for v in vec1.values()))
        norm2 = np.sqrt(sum(v ** 2 for v in vec2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    def find_similar_users(self, user_id, top_k=20):
        """查找与目标用户最相似的 K 个用户（User-Based CF）"""
        if user_id in self.user_similarity_cache:
            return self.user_similarity_cache[user_id][:top_k]

        target_vec = self.user_song_matrix.get(user_id, {})
        if not target_vec:
            return []

        similarities = []
        for other_id, other_vec in self.user_song_matrix.items():
            if other_id == user_id:
                continue
            # 快速过滤：没有共同歌曲的跳过
            if not (set(target_vec.keys()) & set(other_vec.keys())):
                continue
            sim = self._cosine_similarity(target_vec, other_vec)
            if sim > 0.05:  # 过滤极低相似度
                similarities.append((other_id, sim))

        similarities.sort(key=lambda x: -x[1])
        self.user_similarity_cache[user_id] = similarities
        return similarities[:top_k]

    def find_similar_songs(self, song_id, top_k=20):
        """查找与目标歌曲最相似的 K 首歌曲（Item-Based CF）"""
        if song_id in self.item_similarity_cache:
            return self.item_similarity_cache[song_id][:top_k]

        target_vec = self.song_user_matrix.get(song_id, {})
        if not target_vec:
            return []

        similarities = []
        for other_id, other_vec in self.song_user_matrix.items():
            if other_id == song_id:
                continue
            if not (set(target_vec.keys()) & set(other_vec.keys())):
                continue
            sim = self._cosine_similarity(target_vec, other_vec)
            if sim > 0.05:
                similarities.append((other_id, sim))

        similarities.sort(key=lambda x: -x[1])
        self.item_similarity_cache[song_id] = similarities
        return similarities[:top_k]

    def recommend_user_based(self, user_id, top_k=20, exclude_songs=None):
        """
        User-Based CF 推荐：
        1. 找到最相似的 K 个用户
        2. 聚合他们喜欢/听过但目标用户没听过的歌曲
        3. 按加权分数排序
        """
        if not self.fitted or user_id not in self.user_song_matrix:
            return []

        exclude_songs = exclude_songs or set()
        target_songs = set(self.user_song_matrix[user_id].keys())
        exclude_songs = exclude_songs | target_songs

        similar_users = self.find_similar_users(user_id, top_k=30)
        if not similar_users:
            return []

        song_scores = defaultdict(float)
        song_sim_sum = defaultdict(float)

        for other_id, sim in similar_users:
            other_songs = self.user_song_matrix.get(other_id, {})
            for sid, weight in other_songs.items():
                if sid in exclude_songs:
                    continue
                song_scores[sid] += sim * weight
                song_sim_sum[sid] += sim

        # 归一化
        results = []
        for sid, score in song_scores.items():
            normalized = score / (song_sim_sum[sid] + 1e-8) if song_sim_sum[sid] > 0 else score
            results.append((sid, round(normalized, 4), 'user_cf'))

        results.sort(key=lambda x: -x[1])
        return results[:top_k]

    def recommend_item_based(self, user_id, top_k=20, exclude_songs=None):
        """
        Item-Based CF 推荐：
        1. 找到用户最近收听的歌曲
        2. 对每首找到相似歌曲
        3. 聚合排序
        """
        if not self.fitted or user_id not in self.user_song_matrix:
            return []

        exclude_songs = exclude_songs or set()
        user_songs = self.user_song_matrix[user_id]

        # 取用户最近/最喜欢的歌曲（按权重排序）
        sorted_user_songs = sorted(user_songs.items(), key=lambda x: -x[1])[:30]

        song_scores = defaultdict(float)
        song_count = defaultdict(int)

        for sid, weight in sorted_user_songs:
            if sid not in self.item_similarity_cache:
                self.find_similar_songs(sid, top_k=30)
            similar = self.item_similarity_cache.get(sid, [])[:30]

            for sim_sid, sim_score in similar:
                if sim_sid in exclude_songs:
                    continue
                song_scores[sim_sid] += weight * sim_score
                song_count[sim_sid] += 1

        # 归一化
        results = []
        for sid, score in song_scores.items():
            normalized = score / (song_count[sid] + 1e-8) if song_count[sid] > 0 else score
            results.append((sid, round(normalized, 4), 'item_cf'))

        results.sort(key=lambda x: -x[1])
        return results[:top_k]

    def recommend_hybrid(self, user_id, top_k=20, exclude_songs=None):
        """
        混合推荐：融合 User-Based CF 和 Item-Based CF
        """
        u_results = self.recommend_user_based(user_id, top_k=top_k * 2, exclude_songs=exclude_songs)
        i_results = self.recommend_item_based(user_id, top_k=top_k * 2, exclude_songs=exclude_songs)

        # 归一化分数
        u_max = max(s for _, s, _ in u_results) if u_results else 1.0
        i_max = max(s for _, s, _ in i_results) if i_results else 1.0

        combined = defaultdict(float)
        sources = {}

        for sid, score, method in u_results:
            combined[sid] += score / (u_max + 1e-8) * 0.5
            sources[sid] = sources.get(sid, set()) | {'user_cf'}

        for sid, score, method in i_results:
            combined[sid] += score / (i_max + 1e-8) * 0.5
            sources[sid] = sources.get(sid, set()) | {'item_cf'}

        results = [(sid, round(score, 4), '+'.join(sorted(sources[sid])))
                   for sid, score in combined.items()]
        results.sort(key=lambda x: -x[1])
        return results[:top_k]


# ============================================================
# 全局引擎实例
# ============================================================

_cf_engine = None
_cf_loading = False


def get_cf_engine():
    """获取协同过滤引擎（懒加载 + 缓存 + 防并发）"""
    global _cf_engine, _cf_loading
    if _cf_engine is not None and _cf_engine.fitted:
        return _cf_engine

    # 正在初始化中，避免重复创建
    if _cf_loading:
        import time
        for _ in range(60):  # 最多等60秒
            if _cf_engine is not None and _cf_engine.fitted:
                return _cf_engine
            time.sleep(1)
        # 超时后重建
        _cf_loading = False

    _cf_loading = True
    try:
        from .models import User, UserListeningHistory, UserLike

        print("[CF] 初始化协同过滤引擎...")
        engine = CollaborativeFilteringEngine()
        engine.fit(
            users_queryset=User.objects.all(),
            histories_queryset=UserListeningHistory.objects.all(),
            likes_queryset=UserLike.objects.all(),
        )
        _cf_engine = engine
        return _cf_engine
    finally:
        _cf_loading = False


def get_cf_recommendations(user, top_k=20):
    """获取协同过滤推荐"""
    from .models import Song

    engine = get_cf_engine()
    history_ids = set(
        user.listening_history.values_list('song_id', flat=True).distinct()
    )

    results = engine.recommend_hybrid(user.id, top_k=top_k, exclude_songs=history_ids)

    songs = []
    song_map = {}
    if results:
        ids = [sid for sid, _, _ in results]
        for song in Song.objects.filter(id__in=ids):
            song_map[song.id] = song
        for sid, score, method in results:
            if sid in song_map:
                songs.append((song_map[sid], score, method))

    return songs


def get_similar_users_info(user, top_k=10):
    """获取相似用户信息"""
    from django.contrib.auth import get_user_model
    User = get_user_model()

    engine = get_cf_engine()
    similar = engine.find_similar_users(user.id, top_k=top_k)

    users_info = []
    for uid, sim in similar:
        try:
            u = User.objects.get(id=uid)
            common = len(
                set(engine.user_song_matrix.get(user.id, {}).keys()) &
                set(engine.user_song_matrix.get(uid, {}).keys())
            )
            users_info.append({
                'user_id': u.id,
                'username': u.username,
                'nickname': u.nickname or u.username,
                'similarity': round(sim, 4),
                'common_songs': common,
            })
        except User.DoesNotExist:
            pass

    return users_info


def get_similar_songs_info(song_id, top_k=10):
    """获取相似歌曲信息"""
    from .models import Song

    engine = get_cf_engine()
    similar = engine.find_similar_songs(song_id, top_k=top_k)

    songs_info = []
    for sid, sim in similar:
        try:
            s = Song.objects.get(id=sid)
            songs_info.append({
                'song_id': s.id,
                'title': s.title,
                'author': s.author,
                'similarity': round(sim, 4),
            })
        except Song.DoesNotExist:
            pass

    return songs_info
