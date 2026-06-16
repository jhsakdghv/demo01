<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span> 协同过滤推荐</span>
          <el-tag type="info">基于用户行为的推荐算法</el-tag>
        </div>
      </template>

      <div class="content">
        <el-alert title="协同过滤原理" type="info" :closable="false" style="margin-bottom: 20px;">
          <p>通过分析用户的历史听歌记录，找到相似用户或相似歌曲，从而推荐可能喜欢的音乐。</p>
          <ul>
            <li><strong>User-Based CF：</strong>找到与你品味相似的用户，推荐他们喜欢的歌曲</li>
            <li><strong>Item-Based CF：</strong>根据你听过的歌曲，推荐相似的歌曲</li>
          </ul>
        </el-alert>

        <el-row :gutter="20">
          <el-col :span="16">
            <el-card shadow="hover">
              <template #header>
                <span>📊 推荐结果</span>
              </template>
              <el-table :data="recommendList" v-loading="loading" stripe>
                <el-table-column prop="song_name" label="歌曲名" min-width="200" />
                <el-table-column prop="artist" label="歌手" width="150" />
                <el-table-column prop="score" label="推荐度" width="120">
                  <template #default="{ row }">
                    <el-progress :percentage="row.score * 100" :format="() => `${(row.score * 100).toFixed(0)}%`" />
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="120">
                  <template #default="{ row }">
                    <el-button size="small" type="primary">播放</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </el-col>

          <el-col :span="8">
            <el-card shadow="hover">
              <template #header>
                <span>⚙️ 算法参数</span>
              </template>
              <el-form label-width="100px">
                <el-form-item label="推荐数量">
                  <el-input-number v-model="params.count" :min="5" :max="50" />
                </el-form-item>
                <el-form-item label="相似度阈值">
                  <el-slider v-model="params.threshold" :max="1" :step="0.1" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="generateRecommendations" :loading="loading">
                    生成推荐
                  </el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-col>
        </el-row>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const recommendList = ref([])
const params = reactive({ count: 10, threshold: 0.5 })

const generateRecommendations = async () => {
  loading.value = true
  // TODO: 调用后端协同过滤API
  setTimeout(() => {
    recommendList.value = [
      { song_name: '示例歌曲1', artist: '歌手A', score: 0.95 },
      { song_name: '示例歌曲2', artist: '歌手B', score: 0.88 },
      { song_name: '示例歌曲3', artist: '歌手C', score: 0.82 }
    ]
    loading.value = false
    ElMessage.success('推荐生成成功')
  }, 1000)
}
</script>

<style scoped>
.page-container { max-width: 1400px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.content { padding: 10px 0; }
</style>
