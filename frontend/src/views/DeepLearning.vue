<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>🧠 深度学习推荐</span>
        <el-tag type="success">CNN神经网络模型</el-tag>
      </div>
    </template>
    <el-empty description="此模块开发中">
      <template #image><div style="font-size:80px">🚧</div></template>
      <div style="color:#909399;max-width:500px">
        <p><b>负责组员：</b>___________</p>
        <p><b>开发指引：</b></p>
        <ul style="text-align:left">
          <li>前端页面：<code>frontend/src/views/DeepLearning.vue</code></li>
          <li>后端 API：在 <code>backend/user/views.py</code> 新建 <code>DeepLearningView</code></li>
          <li>在 <code>backend/user/urls.py</code> 注册路由</li>
          <li>API 格式：<code>{code:200, data:{...}}</code></li>
          <li>前端调用：<code>request.post('/user/deeplearning/', data)</code></li>
          <li>可集成 CNN 项目的 <code>cnn_model.py</code> 进行音频特征提取</li>
        </ul>
      </div>
    </el-empty>
  </el-card>
</template>
