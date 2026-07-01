<template>
  <div class="index-container" :class="{ 'sidebar-closed': sidebarCollapse }">
    <!-- 侧边栏 -->
    <div class="sidebar">
      <div class="sidebar-brand">
        <span class="brand-icon">&#9670;</span>
        <span class="brand-text" v-show="!sidebarCollapse">AI 智能体育</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="sidebarCollapse"
        background-color="transparent"
        text-color="rgba(255,255,255,0.65)"
        active-text-color="#7cf7d4"
        router
      >
        <!-- 公共：数据总览 -->
        <el-menu-item index="/dashboard">
          <i class="el-icon-data-analysis" />
          <span slot="title">数据总览</span>
        </el-menu-item>

        <!-- 教师端菜单 -->
        <template v-if="isTeacher">
          <el-menu-item index="/students">
            <i class="el-icon-user" />
            <span slot="title">学生管理</span>
          </el-menu-item>
          <el-menu-item index="/videos">
            <i class="el-icon-video-camera" />
            <span slot="title">视频管理</span>
          </el-menu-item>
          <el-menu-item index="/teacher-history">
            <i class="el-icon-trophy" />
            <span slot="title">历史成绩</span>
          </el-menu-item>
          <el-menu-item index="/reports">
            <i class="el-icon-s-data" />
            <span slot="title">模型中心</span>
          </el-menu-item>
        </template>

        <!-- 学生端菜单 -->
        <template v-if="isStudent">
          <el-menu-item index="/my-videos">
            <i class="el-icon-upload" />
            <span slot="title">我的训练视频</span>
          </el-menu-item>
          <el-menu-item index="/my-history">
            <i class="el-icon-trophy" />
            <span slot="title">我的历史成绩</span>
          </el-menu-item>
        </template>
      </el-menu>

      <!-- 折叠按钮 -->
      <div class="sidebar-collapse-btn" @click="toggleSidebar">
        <i :class="sidebarCollapse ? 'el-icon-s-unfold' : 'el-icon-s-fold'" />
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-area">
      <header class="topbar">
        <div class="topbar-left">
          <span class="topbar-title">{{ currentTitle }}</span>
        </div>
        <div class="topbar-right">
          <el-dropdown trigger="click" @command="handleCommand">
            <span class="user-info">
              <el-avatar size="small" icon="el-icon-user-solid" />
              <span class="user-name">{{ userName }}</span>
              <i class="el-icon-arrow-down" />
            </span>
            <el-dropdown-menu slot="dropdown">
              <el-dropdown-item command="profile">
                <i class="el-icon-info" /> 个人中心
              </el-dropdown-item>
              <el-dropdown-item command="logout" divided>
                <i class="el-icon-switch-button" /> 退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </el-dropdown>
        </div>
      </header>
      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script>
import { mapGetters } from 'vuex'

export default {
  name: 'Index',
  computed: {
    ...mapGetters(['sidebarCollapse', 'isTeacher', 'isStudent', 'userInfo']),
    activeMenu () {
      return this.$route.path
    },
    currentTitle () {
      return this.$route.meta ? this.$route.meta.title : ''
    },
    userName () {
      return this.userInfo.name || this.userInfo.username || '用户'
    }
  },
  methods: {
    toggleSidebar () {
      this.$store.commit('TOGGLE_SIDEBAR')
    },
    handleCommand (cmd) {
      if (cmd === 'logout') {
        this.$confirm('确认退出登录？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }).then(() => {
          this.$store.dispatch('logout')
          this.$router.push('/login')
          this.$message.success('已退出登录')
        }).catch(() => {})
      } else if (cmd === 'profile') {
        this.$message.info('个人信息功能开发中')
      }
    }
  }
}
</script>

<style scoped>
.index-container {
  display: flex;
  height: 100vh;
  background: #0a1a17;
}

/* 侧边栏 */
.sidebar {
  width: 220px;
  background: rgba(12, 30, 25, 0.95);
  border-right: 1px solid rgba(124, 247, 212, 0.1);
  display: flex;
  flex-direction: column;
  transition: width 0.25s;
  overflow: hidden;
  flex-shrink: 0;
}
.sidebar-closed .sidebar {
  width: 64px;
}
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 16px;
  border-bottom: 1px solid rgba(124, 247, 212, 0.1);
}
.brand-icon {
  font-size: 22px;
  color: #7cf7d4;
  flex-shrink: 0;
}
.brand-text {
  font-size: 16px;
  font-weight: 600;
  color: #7cf7d4;
  white-space: nowrap;
}
.sidebar .el-menu {
  border-right: none;
  flex: 1;
  padding-top: 8px;
}
.sidebar .el-menu-item {
  margin: 2px 8px;
  border-radius: 8px;
}
.sidebar .el-menu-item.is-active {
  background: rgba(124, 247, 212, 0.12) !important;
}
.sidebar-collapse-btn {
  padding: 12px 0;
  text-align: center;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.4);
  border-top: 1px solid rgba(124, 247, 212, 0.1);
  font-size: 18px;
}
.sidebar-collapse-btn:hover {
  color: #7cf7d4;
}

/* 主区域 */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 顶部栏 */
.topbar {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: rgba(12, 30, 25, 0.95);
  border-bottom: 1px solid rgba(124, 247, 212, 0.08);
  flex-shrink: 0;
}
.topbar-title {
  font-size: 16px;
  font-weight: 500;
  color: #e0e0e0;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.7);
}
.user-name {
  font-size: 14px;
}
.user-info:hover {
  color: #7cf7d4;
}

/* 内容区 */
.content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}
</style>
