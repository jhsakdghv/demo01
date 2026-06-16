<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>🤝 协同过滤推荐</span>
        <el-tag type="info">基于用户行为的推荐算法</el-tag>
      </div>
    </template>
    <el-empty description="此模块开发中">
      <template #image><div style="font-size:80px">🚧</div></template>
      <div style="color:#909399;max-width:500px">
        <p><b>负责组员：</b>___________</p>
        <p><b>开发指引：</b></p>
        <ul style="text-align:left">
          <li>前端页面：<code>frontend/src/views/CollaborativeFiltering.vue</code></li>
          <li>后端 API：在 <code>backend/user/views.py</code> 新建 <code>CollaborativeView</code></li>
          <li>在 <code>backend/user/urls.py</code> 注册路由</li>
          <li>API 格式：<code>{code:200, data:{...}}</code></li>
          <li>前端调用：<code>request.get('/user/collaborative/')</code></li>
        </ul>
      </div>
    </el-empty>
  </el-card>
</template>
