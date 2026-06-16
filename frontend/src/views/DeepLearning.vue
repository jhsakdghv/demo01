<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>🧠 深度学习推荐</span>
          <el-tag type="success">CNN神经网络模型</el-tag>
        </div>
      </template>

      <div class="content">
        <el-alert title="深度学习原理" type="success" :closable="false" style="margin-bottom: 20px;">
          <p>使用卷积神经网络（CNN）对音乐音频进行特征提取和分类，实现智能推荐。</p>
          <ul>
            <li><strong>音频预处理：</strong>将音频转换为梅尔频谱图</li>
            <li><strong>特征提取：</strong>CNN网络自动学习音乐特征</li>
            <li><strong>流派分类：</strong>识别10种音乐流派（blues, classical, country等）</li>
            <li><strong>相似度计算：</strong>基于256维特征向量计算歌曲相似度</li>
          </ul>
        </el-alert>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-card shadow="hover">
              <template #header>
                <span>🎵 上传音频文件</span>
              </template>
              <el-upload drag action="#" :auto-upload="false" multiple>
                <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                <div class="el-upload__text">拖拽文件到此处或 <em>点击上传</em></div>
                <template #tip>
                  <div class="el-upload__tip">支持 mp3, wav 格式，单个文件不超过 10MB</div>
                </template>
              </el-upload>

              <div style="margin-top: 20px;">
                <el-button type="primary" @click="analyzeAudio" :loading="analyzing">
                  开始分析
                </el-button>
              </div>
            </el-card>
          </el-col>

          <el-col :span="12">
            <el-card shadow="hover">
              <template #header>
                <span>📈 分析结果</span>
              </template>
              <div v-if="analysisResult" class="result-box">
                <h4>预测流派：{{ analysisResult.genre }}</h4>
                <el-progress :percentage="analysisResult.confidence * 100" :status="analysisResult.confidence > 0.8 ? 'success' : 'warning'" />
                <p>置信度：{{ (analysisResult.confidence * 100).toFixed(2) }}%</p>

                <h4 style="margin-top: 20px;">特征向量（前10维）：</h4>
                <el-tag v-for="(val, idx) in analysisResult.features.slice(0, 10)" :key="idx" style="margin: 5px;">
                  {{ val.toFixed(4) }}
                </el-tag>
              </div>
              <el-empty v-else description="请上传音频文件进行分析" />
            </el-card>
          </el-col>
        </el-row>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'

const analyzing = ref(false)
const analysisResult = ref(null)

const analyzeAudio = () => {
  analyzing.value = true
  // TODO: 调用后端深度学习API
  setTimeout(() => {
    analysisResult.value = {
      genre: 'pop',
      confidence: 0.92,
      features: Array.from({ length: 256 }, () => Math.random())
    }
    analyzing.value = false
    ElMessage.success('分析完成')
  }, 2000)
}
</script>

<style scoped>
.page-container { max-width: 1400px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.content { padding: 10px 0; }
.result-box { padding: 10px; }
.result-box h4 { margin: 10px 0; color: #303133; }
.result-box p { color: #606266; }
</style>
