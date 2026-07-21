"""
============================================================
LSTM/GRU 音乐推荐引擎
- 基于用户听歌历史序列预测下一首可能收听的歌曲
- 使用 PyTorch LSTM/GRU 模型
- 回退方案：基于统计的协同推荐
============================================================
"""
import os
import json
import pickle
import time
import numpy as np
from collections import Counter, defaultdict
from django.db.models import Q
from django.utils import timezone

# 尝试导入 PyTorch，不可用时使用回退方案
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


# ============================================================
# 歌曲特征编码器
# ============================================================

class SongFeatureEncoder:
    """将歌曲编码为特征向量"""

    def __init__(self):
        self.genre_to_idx = {}
        self.artist_to_idx = {}
        self.song_to_idx = {}
        self.idx_to_song = {}
        self.song_features = {}  # song_id -> np.array
        self.fitted = False

    def fit(self, songs_queryset):
        """从歌曲 QuerySet 构建编码器"""
        from .models import Song

        all_songs = list(songs_queryset)
        genre_set = set()
        artist_set = set()

        for song in all_songs:
            for g in song.genres:
                if g:
                    genre_set.add(g)
            if song.author:
                artist_set.add(song.author)

        self.genre_to_idx = {g: i for i, g in enumerate(sorted(genre_set))}
        self.artist_to_idx = {a: i for i, a in enumerate(sorted(artist_set))}

        num_genres = len(self.genre_to_idx)
        num_artists = len(self.artist_to_idx)

        for i, song in enumerate(all_songs):
            self.song_to_idx[song.id] = i
            self.idx_to_song[i] = song.id

            # 特征向量：[genre multi-hot, artist one-hot]
            genre_vec = np.zeros(num_genres, dtype=np.float32)
            for g in song.genres:
                if g and g in self.genre_to_idx:
                    genre_vec[self.genre_to_idx[g]] = 1.0

            artist_vec = np.zeros(num_artists, dtype=np.float32)
            if song.author and song.author in self.artist_to_idx:
                artist_vec[self.artist_to_idx[song.author]] = 1.0

            self.song_features[song.id] = np.concatenate([genre_vec, artist_vec])

        self.feature_dim = num_genres + num_artists
        self.fitted = True
        return self

    def encode_song(self, song_id):
        """编码单个歌曲"""
        return self.song_features.get(song_id, np.zeros(self.feature_dim, dtype=np.float32))

    def encode_sequence(self, song_ids):
        """编码歌曲序列"""
        if not song_ids:
            return np.zeros((1, self.feature_dim), dtype=np.float32)
        return np.array([self.encode_song(sid) for sid in song_ids], dtype=np.float32)

    def find_closest_songs(self, feature_vector, top_k=20, exclude_ids=None):
        """找到最接近特征向量的歌曲"""
        exclude_ids = exclude_ids or set()
        scores = []
        target = np.asarray(feature_vector, dtype=np.float32)
        for song_id, feat in self.song_features.items():
            if song_id in exclude_ids:
                continue
            sim = np.dot(target, feat) / (np.linalg.norm(target) * np.linalg.norm(feat) + 1e-8)
            scores.append((song_id, float(sim)))
        scores.sort(key=lambda x: -x[1])
        return scores[:top_k]

    def save(self, path):
        with open(path, 'wb') as f:
            pickle.dump({
                'genre_to_idx': self.genre_to_idx,
                'artist_to_idx': self.artist_to_idx,
                'song_to_idx': self.song_to_idx,
                'idx_to_song': self.idx_to_song,
                'song_features': self.song_features,
                'feature_dim': self.feature_dim,
                'fitted': self.fitted,
            }, f)

    @classmethod
    def load(cls, path):
        encoder = cls()
        with open(path, 'rb') as f:
            data = pickle.load(f)
        encoder.genre_to_idx = data['genre_to_idx']
        encoder.artist_to_idx = data['artist_to_idx']
        encoder.song_to_idx = data['song_to_idx']
        encoder.idx_to_song = data['idx_to_song']
        encoder.song_features = data['song_features']
        encoder.feature_dim = data['feature_dim']
        encoder.fitted = data['fitted']
        return encoder


# ============================================================
# PyTorch LSTM/GRU 模型
# ============================================================

if TORCH_AVAILABLE:

    class NextSongPredictor(nn.Module):
        """LSTM/GRU 模型：输入歌曲特征序列，预测下一首歌的特征"""

        def __init__(self, input_dim, hidden_dim=128, num_layers=2, dropout=0.3, model_type='lstm'):
            super().__init__()
            self.input_dim = input_dim
            self.hidden_dim = hidden_dim
            self.num_layers = num_layers
            self.model_type = model_type

            if model_type == 'gru':
                self.rnn = nn.GRU(input_dim, hidden_dim, num_layers,
                                  batch_first=True, dropout=dropout if num_layers > 1 else 0)
            else:
                self.rnn = nn.LSTM(input_dim, hidden_dim, num_layers,
                                   batch_first=True, dropout=dropout if num_layers > 1 else 0)

            self.fc = nn.Sequential(
                nn.Linear(hidden_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.Linear(hidden_dim, input_dim),
            )

        def forward(self, x):
            # x: (batch, seq_len, input_dim)
            out, _ = self.rnn(x)
            # 取最后一个时间步的输出
            last_out = out[:, -1, :]  # (batch, hidden_dim)
            return self.fc(last_out)  # (batch, input_dim)


    class ListeningSequenceDataset(Dataset):
        """用户听歌序列数据集"""

        def __init__(self, sequences, encoder, seq_len=10):
            self.sequences = sequences
            self.encoder = encoder
            self.seq_len = seq_len
            self.samples = []

            for seq in sequences:
                if len(seq) >= seq_len + 1:
                    for i in range(len(seq) - seq_len):
                        input_seq = seq[i:i + seq_len]
                        target_song = seq[i + seq_len]
                        self.samples.append((input_seq, target_song))

        def __len__(self):
            return len(self.samples)

        def __getitem__(self, idx):
            input_seq, target_song = self.samples[idx]
            x = torch.tensor(self.encoder.encode_sequence(input_seq), dtype=torch.float32)
            y = torch.tensor(self.encoder.encode_song(target_song), dtype=torch.float32)
            return x, y


    class LSTMPredictionEngine:
        """LSTM/GRU 预测引擎"""

        def __init__(self, encoder, model_type='lstm', hidden_dim=128, num_layers=2,
                     seq_len=10, model_path=None):
            self.encoder = encoder
            self.model_type = model_type
            self.hidden_dim = hidden_dim
            self.num_layers = num_layers
            self.seq_len = seq_len
            self.model = None
            self.model_path = model_path
            self.training_history = {'epochs': [], 'loss': []}

            if encoder.fitted:
                self._init_model()

        def _init_model(self):
            self.model = NextSongPredictor(
                input_dim=self.encoder.feature_dim,
                hidden_dim=self.hidden_dim,
                num_layers=self.num_layers,
                model_type=self.model_type,
            )

        def train(self, user_sequences, epochs=30, batch_size=32, lr=0.001):
            """训练模型"""
            if not TORCH_AVAILABLE:
                print("[WARNING] PyTorch 不可用，跳过训练")
                return self

            if self.model is None:
                self._init_model()

            dataset = ListeningSequenceDataset(user_sequences, self.encoder, self.seq_len)
            if len(dataset) == 0:
                print("[WARNING] 训练数据为空")
                return self

            dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
            criterion = nn.MSELoss()
            optimizer = optim.Adam(self.model.parameters(), lr=lr)
            scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)

            self.model.train()
            for epoch in range(epochs):
                total_loss = 0
                for x_batch, y_batch in dataloader:
                    optimizer.zero_grad()
                    pred = self.model(x_batch)
                    loss = criterion(pred, y_batch)
                    loss.backward()
                    optimizer.step()
                    total_loss += loss.item()

                avg_loss = total_loss / len(dataloader)
                scheduler.step(avg_loss)
                self.training_history['epochs'].append(epoch + 1)
                self.training_history['loss'].append(avg_loss)

                if (epoch + 1) % 10 == 0:
                    print(f"  Epoch {epoch + 1}/{epochs}, Loss: {avg_loss:.6f}")

            if self.model_path:
                self.save(self.model_path)

            return self

        def predict(self, song_sequence, top_k=12):
            """预测下一首歌曲"""
            if self.model is None:
                return self._fallback_predict(song_sequence, top_k)

            self.model.eval()
            with torch.no_grad():
                x = torch.tensor(self.encoder.encode_sequence(song_sequence[-self.seq_len:]),
                                 dtype=torch.float32).unsqueeze(0)
                pred_features = self.model(x).squeeze(0).numpy()

            exclude_ids = set(song_sequence)
            return self.encoder.find_closest_songs(pred_features, top_k, exclude_ids)

        def _fallback_predict(self, song_sequence, top_k=12):
            """回退方案：统计推荐"""
            return statistical_predict(song_sequence, self.encoder, top_k)

        def save(self, path):
            if self.model:
                torch.save({
                    'model_state_dict': self.model.state_dict(),
                    'model_type': self.model_type,
                    'hidden_dim': self.hidden_dim,
                    'num_layers': self.num_layers,
                    'seq_len': self.seq_len,
                    'input_dim': self.encoder.feature_dim,
                    'training_history': self.training_history,
                }, path)

        @classmethod
        def load(cls, path, encoder):
            if not TORCH_AVAILABLE or not os.path.exists(path):
                return None
            checkpoint = torch.load(path, map_location='cpu')
            engine = cls(
                encoder=encoder,
                model_type=checkpoint['model_type'],
                hidden_dim=checkpoint['hidden_dim'],
                num_layers=checkpoint['num_layers'],
                seq_len=checkpoint['seq_len'],
                model_path=path,
            )
            engine._init_model()
            engine.model.load_state_dict(checkpoint['model_state_dict'])
            engine.training_history = checkpoint.get('training_history', {})
            engine.model.eval()
            return engine


# ============================================================
# 回退方案：统计推荐
# ============================================================

def statistical_predict(song_sequence, encoder, top_k=12):
    """
    基于统计的推荐（不需要 PyTorch）：
    - 根据最近收听的曲风和歌手偏好进行推荐
    """
    from .models import Song

    if not song_sequence:
        # 无历史：返回热门歌曲
        songs = Song.objects.order_by('-hits')[:top_k]
        return [(s.id, 1.0) for s in songs]

    # 分析最近听歌的曲风和歌手偏好
    recent_songs = list(Song.objects.filter(id__in=song_sequence[-50:]))
    genre_counter = Counter()
    artist_counter = Counter()

    for song in recent_songs:
        for g in song.genres:
            if g:
                genre_counter[g] += 1
        if song.author:
            artist_counter[song.author] += 1

    # 计算推荐分数
    exclude_ids = set(song_sequence)
    candidates = Song.objects.exclude(id__in=exclude_ids)
    scores = []

    for song in candidates[:500]:  # 限制候选数量
        score = 0.0
        for g in song.genres:
            if g:
                score += genre_counter.get(g, 0) * 2.0
        if song.author:
            score += artist_counter.get(song.author, 0) * 3.0
        score += song.hits / 1000000.0  # 热门加分
        if score > 0:
            scores.append((song.id, score))

    scores.sort(key=lambda x: -x[1])
    return scores[:top_k] if scores else [(s.id, 0.0) for s in Song.objects.order_by('-hits')[:top_k]]


# ============================================================
# 全局引擎管理
# ============================================================

_engine = None
_encoder = None


def get_encoder():
    global _encoder
    if _encoder is not None and _encoder.fitted:
        return _encoder
    from .models import Song
    _encoder = SongFeatureEncoder()
    _encoder.fit(Song.objects.all())
    return _encoder


def get_engine(model_type='lstm'):
    """获取预测引擎实例（从外部 models/ 目录加载，支持选择模型类型）"""
    global _engine, _encoder
    from django.conf import settings
    import json

    encoder = get_encoder()

    # 模型文件存放在项目根目录的 models/ 下
    project_root = os.path.dirname(settings.BASE_DIR)
    model_dir = os.path.join(project_root, 'models')
    os.makedirs(model_dir, exist_ok=True)

    encoder_path = os.path.join(model_dir, 'song_encoder.pkl')
    encoder.save(encoder_path)

    # 查找可用模型：优先指定类型 → lstm → gru → 第一个找到的
    model_path = None
    search_order = [model_type, 'lstm', 'gru']
    tried = set()
    for mt in search_order:
        if mt in tried: continue
        tried.add(mt)
        candidate = os.path.join(model_dir, f'{mt}_model.pt')
        if os.path.exists(candidate):
            model_path = candidate
            break

    # 如果指定类型不存在，扫描目录找其他模型
    if model_path is None:
        for f in sorted(os.listdir(model_dir)):
            if f.endswith('_model.pt'):
                model_path = os.path.join(model_dir, f)
                break

    if TORCH_AVAILABLE and model_path:
        print(f"[INFO] 加载模型: {model_path}")
        _engine = LSTMPredictionEngine.load(model_path, encoder)
        if _engine is not None:
            print(f"[INFO] 模型已就绪 ({_engine.model_type.upper()}, {_engine.hidden_dim}d, {len(_engine.training_history.get('epochs', []))}轮)")

    if _engine is None:
        if TORCH_AVAILABLE:
            print("[INFO] 未找到已训练模型，使用统计推荐方案")
            print("[INFO] 请运行: python train_model.py --model lstm --epochs 50")
        else:
            print("[INFO] PyTorch 不可用，使用统计推荐方案")
        _engine = LSTMPredictionEngine(
            encoder=encoder, model_type='lstm', hidden_dim=128,
            num_layers=2, seq_len=10, model_path=model_path or os.path.join(model_dir, 'lstm_model.pt'),
        )

    return _engine


def list_available_models():
    """列出 models/ 目录下所有已训练的模型"""
    from django.conf import settings
    project_root = os.path.dirname(settings.BASE_DIR)
    model_dir = os.path.join(project_root, 'models')

    models = []
    if os.path.isdir(model_dir):
        for f in sorted(os.listdir(model_dir)):
            if f.endswith('_model.pt'):
                name = f.replace('_model.pt', '')
                mtime = os.path.getmtime(os.path.join(model_dir, f))
                size = os.path.getsize(os.path.join(model_dir, f))
                # 读取对应的训练历史
                history_path = os.path.join(model_dir, f'training_history_{name}.json')
                epochs = 0
                final_loss = None
                if os.path.exists(history_path):
                    try:
                        with open(history_path, 'r') as hf:
                            h = json.load(hf)
                            epochs = len(h.get('epochs', []))
                            final_loss = h.get('train_loss', [None])[-1] or h.get('loss', [None])[-1]
                    except: pass
                models.append({
                    'name': name.upper(),
                    'file': f,
                    'size_mb': round(size / 1024 / 1024, 2),
                    'epochs': epochs,
                    'final_loss': final_loss,
                })
    return models


def get_all_user_sequences():
    """获取所有用户的听歌序列（按时间排序的歌曲ID）"""
    from .models import UserListeningHistory
    from django.contrib.auth import get_user_model

    User = get_user_model()
    sequences = []

    for user in User.objects.all():
        history = (UserListeningHistory.objects
                   .filter(user=user)
                   .order_by('timestamp')
                   .values_list('song_id', flat=True))
        seq = list(history)
        if len(seq) >= 5:
            sequences.append(seq)

    return sequences


def get_user_sequence(user):
    """获取指定用户的听歌序列"""
    from .models import UserListeningHistory
    history = (UserListeningHistory.objects
               .filter(user=user)
               .order_by('timestamp')
               .values_list('song_id', flat=True))
    return list(history)


def predict_next_songs(user, top_k=12):
    """预测用户下一首可能收听的歌曲"""
    from .models import Song

    song_sequence = get_user_sequence(user)

    if len(song_sequence) < 3:
        # 历史太少，返回热门推荐
        listened_ids = set(song_sequence)
        songs = Song.objects.exclude(id__in=listened_ids).order_by('-hits')[:top_k]
        return [(song, 1.0, '热⻔推荐') for song in songs]

    engine = get_engine()
    encoder = engine.encoder

    # 检查模型是否可用
    model_used = 'lstm_gru' if (TORCH_AVAILABLE and engine.model is not None) else 'statistical'

    predictions = engine.predict(song_sequence, top_k=top_k)

    results = []
    for song_id, score in predictions:
        try:
            song = Song.objects.get(id=song_id)
            results.append((song, score, model_used))
        except Song.DoesNotExist:
            pass

    return results
