<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>📊 结果可视化</span>
          <el-tag type="danger">数据洞察</el-tag>
        </div>
      </template>

      <div class="content">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="用户画像" name="user">
            <el-row :gutter="20">
              <el-col :span="8">
                <el-card>
                  <template #header>
                    <span> 用户分布</span>
                  </template>
                  <div class="chart-box">
                    <el-statistic title="总用户数" :value="50" />
                    <el-divider />
                    <p>活跃用户：45</p>
                    <p>新用户（本周）：8</p>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="8">
                <el-card>
                  <template #header>
                    <span>🎵 听歌统计</span>
                  </template>
                  <div class="chart-box">
                    <el-statistic title="总播放次数" :value="12580" />
                    <el-divider />
                    <p>人均播放：251次</p>
                    <p>日均播放：1800次</p>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="8">
                <el-card>
                  <template #header>
                    <span>⭐ 热门歌曲TOP5</span>
                  </template>
                  <el-table :data="topSongs" size="small">
                    <el-table-column prop="rank" label="#" width="50" />
                    <el-table-column prop="title" label="歌曲名" />
                    <el-table-column prop="hits" label="播放量" width="100" />
                  </el-table>
                </el-card>
              </el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="歌曲分析" name="song">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-card>
                  <template #header>
                    <span>🎼 流派分布</span>
                  </template>
                  <div class="chart-box-large">
                    <el-empty description="流派分布图表（待实现）" />
                  </div>
                </el-card>
              </el-col>
              <el-col :span="12">
                <el-card>
                  <template #header>
                    <span> 播放趋势</span>
                  </template>
                  <div class="chart-box-large">
                    <el-empty description="播放趋势图表（待实现）" />
                  </div>
                </el-card>
              </el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="推荐效果" name="recommend">
            <el-card>
              <template #header>
                <span>🎯 推荐算法性能</span>
              </template>
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-statistic title="协同过滤准确率" :value="85.6" suffix="%" />
                </el-col>
                <el-col :span="8">
                  <el-statistic title="深度学习准确率" :value="92.3" suffix="%" />
                </el-col>
                <el-col :span="8">
                  <el-statistic title="用户满意度" :value="4.5" suffix="/5" />
                </el-col>
              </el-row>
              <el-divider />
              <el-table :data="algorithmComparison" stripe>
                <el-table-column prop="algorithm" label="算法名称" />
                <el-table-column prop="precision" label="精确率" />
                <el-table-column prop="recall" label="召回率" />
                <el-table-column prop="f1" label="F1分数" />
                <el-table-column prop="time" label="耗时(ms)" />
              </el-table>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const activeTab = ref('user')

const topSongs = ref([
  { rank: 1, title: '歌曲A', hits: '1.2万' },
  { rank: 2, title: '歌曲B', hits: '9800' },
  { rank: 3, title: '歌曲C', hits: '8500' },
  { rank: 4, title: '歌曲D', hits: '7200' },
  { rank: 5, title: '歌曲E', hits: '6800' }
])

const algorithmComparison = ref([
  { algorithm: 'User-Based CF', precision: '82.5%', recall: '78.3%', f1: '80.3%', time: '150' },
  { algorithm: 'Item-Based CF', precision: '85.1%', recall: '80.2%', f1: '82.6%', time: '120' },
  { algorithm: 'CNN Deep Learning', precision: '92.3%', recall: '88.7%', f1: '90.5%', time: '450' },
  { algorithm: 'Hybrid Model', precision: '94.1%', recall: '91.2%', f1: '92.6%', time: '600' }
])
</script>

<style scoped>
.page-container { max-width: 1400px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.content { padding: 10px 0; }
.chart-box { padding: 20px; text-align: center; }
.chart-box p { margin: 5px 0; color: #606266; }
.chart-box-large { height: 300px; display: flex; align-items: center; justify-content: center; background: #f5f7fa; border-radius: 4px; }
</style>
