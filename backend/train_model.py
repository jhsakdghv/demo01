"""
============================================================
独立模型训练脚本
用法: python train_model.py [--model lstm|gru] [--epochs 50] [--hidden 128]
输出: ../models/lstm_model.pt, ../models/song_encoder.pkl, ../models/training_history.json
============================================================
"""
import os, sys, json, time, argparse
import numpy as np

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'music_backend.settings')
import django
django.setup()

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from collections import Counter, defaultdict

from user.models import User, Song, UserListeningHistory, UserLike


# ============================================================
# 配置
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(os.path.dirname(BASE_DIR), 'models')
os.makedirs(MODEL_DIR, exist_ok=True)


# ============================================================
# 歌曲特征编码器
# ============================================================
class SongFeatureEncoder:
    def __init__(self):
        self.genre_to_idx = {}
        self.artist_to_idx = {}
        self.song_to_idx = {}
        self.idx_to_song = {}
        self.song_features = {}
        self.feature_dim = 0
        self.fitted = False

    def fit(self, songs_queryset):
        all_songs = list(songs_queryset)
        genre_set = set()
        artist_set = set()
        for song in all_songs:
            for g in song.genres:
                if g: genre_set.add(g)
            if song.author: artist_set.add(song.author)

        self.genre_to_idx = {g: i for i, g in enumerate(sorted(genre_set))}
        self.artist_to_idx = {a: i for i, a in enumerate(sorted(artist_set))}
        num_genres = len(self.genre_to_idx)
        num_artists = len(self.artist_to_idx)

        for i, song in enumerate(all_songs):
            self.song_to_idx[song.id] = i
            self.idx_to_song[i] = song.id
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
        print(f"[编码器] 曲风:{num_genres} 歌手:{num_artists} 特征维度:{self.feature_dim}")
        return self

    def encode_song(self, song_id):
        return self.song_features.get(song_id, np.zeros(self.feature_dim, dtype=np.float32))

    def encode_sequence(self, song_ids):
        if not song_ids:
            return np.zeros((1, self.feature_dim), dtype=np.float32)
        return np.array([self.encode_song(sid) for sid in song_ids], dtype=np.float32)

    def find_closest_songs(self, feature_vector, top_k=20, exclude_ids=None):
        exclude_ids = exclude_ids or set()
        target = np.asarray(feature_vector, dtype=np.float32)
        scores = []
        for song_id, feat in self.song_features.items():
            if song_id in exclude_ids: continue
            sim = np.dot(target, feat) / (np.linalg.norm(target) * np.linalg.norm(feat) + 1e-8)
            scores.append((song_id, float(sim)))
        scores.sort(key=lambda x: -x[1])
        return scores[:top_k]

    def save(self, path):
        import pickle
        with open(path, 'wb') as f:
            pickle.dump({
                'genre_to_idx': self.genre_to_idx, 'artist_to_idx': self.artist_to_idx,
                'song_to_idx': self.song_to_idx, 'idx_to_song': self.idx_to_song,
                'song_features': self.song_features, 'feature_dim': self.feature_dim,
                'fitted': self.fitted,
            }, f)

    @classmethod
    def load(cls, path):
        import pickle
        with open(path, 'rb') as f:
            data = pickle.load(f)
        enc = cls()
        for k, v in data.items():
            setattr(enc, k, v)
        return enc


# ============================================================
# LSTM/GRU 模型定义
# ============================================================
class NextSongPredictor(nn.Module):
    def __init__(self, input_dim, hidden_dim=128, num_layers=2, dropout=0.3, model_type='lstm'):
        super().__init__()
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.model_type = model_type
        rnn_cls = nn.GRU if model_type == 'gru' else nn.LSTM
        self.rnn = rnn_cls(input_dim, hidden_dim, num_layers,
                           batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, input_dim),
        )

    def forward(self, x):
        out, _ = self.rnn(x)
        return self.fc(out[:, -1, :])


# ============================================================
# 数据集
# ============================================================
class ListeningSequenceDataset(Dataset):
    def __init__(self, sequences, encoder, seq_len=10):
        self.encoder = encoder
        self.seq_len = seq_len
        self.samples = []
        for seq in sequences:
            if len(seq) >= seq_len + 1:
                for i in range(len(seq) - seq_len):
                    self.samples.append((seq[i:i + seq_len], seq[i + seq_len]))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        input_seq, target_song = self.samples[idx]
        x = torch.tensor(self.encoder.encode_sequence(input_seq), dtype=torch.float32)
        y = torch.tensor(self.encoder.encode_song(target_song), dtype=torch.float32)
        return x, y


# ============================================================
# 训练引擎
# ============================================================
class TrainingEngine:
    def __init__(self, encoder, model_type='lstm', hidden_dim=128, num_layers=2, seq_len=10):
        self.encoder = encoder
        self.model_type = model_type
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.seq_len = seq_len
        self.model = NextSongPredictor(
            encoder.feature_dim, hidden_dim, num_layers, model_type=model_type
        )
        self.history = {'epochs': [], 'train_loss': [], 'val_loss': []}

    def train(self, train_sequences, val_sequences=None, epochs=50, batch_size=32, lr=0.001):
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"[训练] 设备: {device}, 模型: {self.model_type.upper()}, Epochs: {epochs}")
        self.model.to(device)

        train_ds = ListeningSequenceDataset(train_sequences, self.encoder, self.seq_len)
        train_dl = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
        print(f"[训练] 训练样本: {len(train_ds)}")

        val_dl = None
        if val_sequences:
            val_ds = ListeningSequenceDataset(val_sequences, self.encoder, self.seq_len)
            val_dl = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
            print(f"[训练] 验证样本: {len(val_ds)}")

        criterion = nn.MSELoss()
        optimizer = optim.Adam(self.model.parameters(), lr=lr)
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)

        best_val_loss = float('inf')
        best_model_state = None
        start_time = time.time()

        for epoch in range(1, epochs + 1):
            # ---- 训练 ----
            self.model.train()
            train_loss = 0
            for x_batch, y_batch in train_dl:
                x_batch, y_batch = x_batch.to(device), y_batch.to(device)
                optimizer.zero_grad()
                pred = self.model(x_batch)
                loss = criterion(pred, y_batch)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            train_loss /= len(train_dl)

            # ---- 验证 ----
            val_loss = None
            if val_dl:
                self.model.eval()
                val_loss = 0
                with torch.no_grad():
                    for x_batch, y_batch in val_dl:
                        x_batch, y_batch = x_batch.to(device), y_batch.to(device)
                        pred = self.model(x_batch)
                        val_loss += criterion(pred, y_batch).item()
                val_loss /= len(val_dl)
                scheduler.step(val_loss)

                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    best_model_state = {k: v.cpu().clone() for k, v in self.model.state_dict().items()}

            # ---- 记录 ----
            self.history['epochs'].append(epoch)
            self.history['train_loss'].append(round(train_loss, 6))
            if val_loss is not None:
                self.history['val_loss'].append(round(val_loss, 6))

            # ---- 日志 ----
            elapsed = time.time() - start_time
            eta = (elapsed / epoch) * (epochs - epoch) if epoch > 0 else 0
            if epoch % 5 == 0 or epoch == 1 or epoch == epochs:
                val_str = f" Val: {val_loss:.6f}" if val_loss is not None else ""
                print(f"  Epoch {epoch:3d}/{epochs} | Train: {train_loss:.6f}{val_str} | LR: {optimizer.param_groups[0]['lr']:.6f} | ETA: {eta:.0f}s")

        # 恢复最佳模型
        if best_model_state is not None:
            self.model.load_state_dict(best_model_state)
            print(f"[训练] 恢复最佳模型 (Val Loss: {best_val_loss:.6f})")

        total_time = time.time() - start_time
        print(f"[训练] 完成! 总耗时: {total_time:.1f}s")
        return self

    def save(self, model_path, history_path=None):
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'model_type': self.model_type,
            'hidden_dim': self.hidden_dim,
            'num_layers': self.num_layers,
            'seq_len': self.seq_len,
            'input_dim': self.encoder.feature_dim,
            'training_history': self.history,
        }, model_path)
        print(f"[保存] 模型 → {model_path}")

        if history_path:
            with open(history_path, 'w') as f:
                json.dump(self.history, f, indent=2)
            print(f"[保存] 历史 → {history_path}")

    @classmethod
    def load(cls, model_path, encoder):
        if not os.path.exists(model_path):
            return None
        checkpoint = torch.load(model_path, map_location='cpu')
        engine = cls(
            encoder=encoder,
            model_type=checkpoint['model_type'],
            hidden_dim=checkpoint['hidden_dim'],
            num_layers=checkpoint['num_layers'],
            seq_len=checkpoint['seq_len'],
        )
        engine.model.load_state_dict(checkpoint['model_state_dict'])
        engine.model.eval()
        engine.history = checkpoint.get('training_history', {})
        return engine


# ============================================================
# 数据加载
# ============================================================
def load_all_sequences(val_split=0.1):
    """加载所有用户的听歌序列，按时间排序"""
    print("[数据] 加载听歌序列...")
    user_histories = defaultdict(list)
    for h in UserListeningHistory.objects.all().order_by('timestamp').iterator(chunk_size=5000):
        user_histories[h.user_id].append(h.song_id)

    sequences = [seq for seq in user_histories.values() if len(seq) >= 6]
    print(f"[数据] 有效序列: {len(sequences)} (平均长度: {np.mean([len(s) for s in sequences]):.1f})")

    if val_split > 0:
        np.random.seed(42)
        indices = np.random.permutation(len(sequences))
        split = int(len(sequences) * (1 - val_split))
        train = [sequences[i] for i in indices[:split]]
        val = [sequences[i] for i in indices[split:]]
        print(f"[数据] 训练集: {len(train)}, 验证集: {len(val)}")
        return train, val
    return sequences, []


# ============================================================
# 主入口
# ============================================================
def main():
    parser = argparse.ArgumentParser(description='LSTM/GRU 音乐推荐模型训练')
    parser.add_argument('--model', type=str, default='lstm', choices=['lstm', 'gru'], help='模型类型')
    parser.add_argument('--epochs', type=int, default=50, help='训练轮次')
    parser.add_argument('--hidden', type=int, default=128, help='隐藏层维度')
    parser.add_argument('--layers', type=int, default=2, help='RNN 层数')
    parser.add_argument('--seq-len', type=int, default=10, help='序列长度')
    parser.add_argument('--batch-size', type=int, default=32, help='批次大小')
    parser.add_argument('--lr', type=float, default=0.001, help='学习率')
    parser.add_argument('--no-val', action='store_true', help='不使用验证集')
    args = parser.parse_args()

    print("=" * 60)
    print(f"  LSTM/GRU 音乐推荐模型训练")
    print(f"  模型: {args.model.upper()} | Epochs: {args.epochs} | Hidden: {args.hidden}")
    print("=" * 60)

    # 1. 编码器
    print("\n[1/4] 构建歌曲特征编码器...")
    encoder = SongFeatureEncoder()
    encoder.fit(Song.objects.all())
    encoder_path = os.path.join(MODEL_DIR, 'song_encoder.pkl')
    encoder.save(encoder_path)

    # 2. 数据
    print("\n[2/4] 加载训练数据...")
    val_split = 0.1 if not args.no_val else 0
    train_seqs, val_seqs = load_all_sequences(val_split)

    if not train_seqs:
        print("[错误] 没有足够的训练数据!")
        return

    # 3. 训练
    print(f"\n[3/4] 开始训练 {args.model.upper()}...")
    engine = TrainingEngine(
        encoder, model_type=args.model,
        hidden_dim=args.hidden, num_layers=args.layers, seq_len=args.seq_len,
    )
    engine.train(train_seqs, val_seqs if val_seqs else None,
                 epochs=args.epochs, batch_size=args.batch_size, lr=args.lr)

    # 4. 保存（每个模型类型独立文件）
    print("\n[4/4] 保存模型...")
    model_path = os.path.join(MODEL_DIR, f'{args.model}_model.pt')
    history_path = os.path.join(MODEL_DIR, f'training_history_{args.model}.json')
    engine.save(model_path, history_path)

    print("\n" + "=" * 60)
    print(f"  训练完成!")
    print(f"  模型: {model_path}")
    print(f"  历史: {history_path}")
    print(f"  编码器: {encoder_path}")
    print(f"\n  models/ 目录内容:")
    for f in sorted(os.listdir(MODEL_DIR)):
        size = os.path.getsize(os.path.join(MODEL_DIR, f))
        print(f"    {f} ({size:,} bytes)")
    print("=" * 60)


if __name__ == '__main__':
    main()
