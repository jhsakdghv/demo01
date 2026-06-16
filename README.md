# 音乐推荐系统 - 实训 Demo

基于 Django + Vue3 的网易云音乐推荐系统。

## 软件架构

- **后端**: Django 5.0 + Django REST Framework + SQLite
- **前端**: Vue 3 + Element Plus + Pinia + Vite
- **认证**: JWT (Simple JWT)

```
├── backend/                 # Django 后端
│   ├── music_backend/       # Django 项目配置
│   │   ├── settings.py      # 项目设置
│   │   └── urls.py          # 根路由
│   ├── user/                # 用户与歌曲应用
│   │   ├── models.py        # 数据模型 (User/Song/History)
│   │   ├── views.py         # API 视图
│   │   ├── serializers.py   # 序列化器
│   │   └── urls.py          # API 路由
│   ├── init_data.py         # 初始化脚本(创建用户+导入歌曲)
│   ├── import_netease_songs.py  # CSV 歌曲导入脚本
│   └── requirements.txt     # Python 依赖
│
├── frontend/                # Vue3 前端
│   ├── src/
│   │   ├── router/          # 路由配置
│   │   ├── stores/          # Pinia 状态管理
│   │   ├── utils/           # 工具函数(axios 封装)
│   │   └── views/           # 页面组件
│   │       ├── LoginRegister.vue    # 登录/注册
│   │       ├── Dashboard.vue        # 首页(歌曲列表)
│   │       ├── MainLayout.vue       # 主布局
│   │       ├── CollaborativeFiltering.vue  # 协同过滤
│   │       ├── DeepLearning.vue     # 深度学习推荐
│   │       ├── FeatureExtraction.vue # 特征提取
│   │       ├── Prediction.vue       # 预测音乐
│   │       ├── Visualization.vue    # 结果可视化
│   │       ├── Profile.vue          # 个人中心
│   │       └── History.vue          # 听歌历史
│   └── vite.config.js       # Vite 配置(含 API 代理)
│
└── netease_songs_processed.csv  # 网易云歌曲数据(1050首)
```

## 安装教程

### 环境要求

- Python 3.10+
- Node.js 18+
- Git

### 1. 克隆仓库

```bash
git clone <仓库地址>
cd training-demo02
```

### 2. 后端配置

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量 (可选，开发环境有默认值)
cp .env.example .env
# 编辑 .env 填入你的密钥（不修改也可运行）

# 创建数据库表
python manage.py migrate

# 初始化数据（创建50个测试用户 + 导入歌曲）
python init_data.py

# 如果只需要导入网易云歌曲
python import_netease_songs.py

# 启动后端服务 (端口 8000)
python manage.py runserver 127.0.0.1:8000
```

### 3. 前端配置

```bash
# 新开终端，进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器 (端口 5173)
npm run dev
```

### 4. 访问

浏览器打开 `http://localhost:5173`

**测试账号：**

| 用户名 | 密码 |
|--------|------|
| user001 | 123456 |
| user002 | 123456 |
| ... | ... |
| user050 | 123456 |

## 使用说明

1. 访问首页即进入登录/注册页面
2. 使用测试账号登录后进入控制台
3. 首页展示热门推荐歌曲和最新歌曲
4. 顶部搜索栏可按歌曲名/歌手搜索
5. 点击"全部歌曲"查看所有 1050 首歌曲
6. 各侧边栏菜单对应不同的推荐算法模块

## 参与贡献

1. Fork 本仓库
2. 新建 `feat_xxx` 分支
3. 提交代码
4. 新建 Pull Request

### 开发注意事项

- **不要提交 `db.sqlite3`**：数据库已在 `.gitignore` 中排除，每个开发者本地运行 `python init_data.py` 初始化
- **不要提交 `.env`**：环境变量文件已在 `.gitignore` 中排除，使用 `.env.example` 作为模板
- **不要提交 `.venv/` 和 `node_modules/`**：依赖目录已在 `.gitignore` 中排除
- **新增 Python 依赖**：记得更新 `requirements.txt`
