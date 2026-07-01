<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <h2>AI 智能体育训练系统</h2>
        <p>MediaPipe 运动姿态分析平台</p>
      </div>
      <el-form
        ref="loginForm"
        :model="form"
        :rules="rules"
        label-width="0"
        class="login-form"
        @keyup.enter.native="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            prefix-icon="el-icon-user"
            placeholder="请输入账号"
            size="large"
            clearable
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            prefix-icon="el-icon-lock"
            type="password"
            placeholder="请输入密码"
            size="large"
            show-password
          />
        </el-form-item>
        <el-form-item prop="role">
          <el-radio-group v-model="form.role" class="role-group">
            <el-radio label="teacher">教师端</el-radio>
            <el-radio label="student">学生端</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="remember">记住我</el-checkbox>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            class="login-btn"
            :loading="loading"
            @click="handleLogin"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form-item>
      </el-form>
      <div class="login-footer">
        <span>教师默认账号: admin / admin123</span>
        <span>学生默认账号: student / 123456</span>
      </div>
    </div>
  </div>
</template>

<script>
import { loginApi } from '@/request/api'

export default {
  name: 'Login',
  data () {
    return {
      form: {
        username: '',
        password: '',
        role: 'teacher'
      },
      rules: {
        username: [
          { required: true, message: '请输入账号', trigger: 'blur' },
          { min: 2, max: 32, message: '账号长度 2~32 位', trigger: 'blur' }
        ],
        password: [
          { required: true, message: '请输入密码', trigger: 'blur' },
          { min: 4, max: 32, message: '密码长度 4~32 位', trigger: 'blur' }
        ],
        role: [
          { required: true, message: '请选择身份', trigger: 'change' }
        ]
      },
      loading: false,
      remember: false
    }
  },
  created () {
    // 读取记住的账号
    const saved = localStorage.getItem('remembered_login')
    if (saved) {
      try {
        const parsed = JSON.parse(saved)
        this.form.username = parsed.username || ''
        this.form.password = parsed.password || ''
        this.form.role = parsed.role || 'teacher'
        this.remember = true
      } catch (e) { /* ignore */ }
    }
  },
  methods: {
    handleLogin () {
      this.$refs.loginForm.validate(async valid => {
        if (!valid) return
        this.loading = true
        try {
          const res = await loginApi({
            username: this.form.username,
            password: this.form.password,
            role: this.form.role
          })
          // 保存用户信息到 Vuex
          this.$store.dispatch('afterLogin', {
            token: res.data.token,
            userInfo: {
              username: this.form.username,
              role: this.form.role,
              name: res.data.name || this.form.username
            }
          })
          // 记住我
          if (this.remember) {
            localStorage.setItem('remembered_login', JSON.stringify({
              username: this.form.username,
              password: this.form.password,
              role: this.form.role
            }))
          } else {
            localStorage.removeItem('remembered_login')
          }
          this.$message.success('登录成功')
          this.$router.push('/dashboard')
        } catch (e) {
          // 错误已在拦截器中处理
        } finally {
          this.loading = false
        }
      })
    }
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #0a1a17 0%, #07110f 50%, #0d2420 100%);
}
.login-card {
  width: 420px;
  padding: 40px;
  background: rgba(18, 40, 33, 0.85);
  border: 1px solid rgba(124, 247, 212, 0.2);
  border-radius: 16px;
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.5);
}
.login-header {
  text-align: center;
  margin-bottom: 32px;
}
.login-header h2 {
  margin: 0 0 8px;
  color: #7cf7d4;
  font-size: 24px;
  font-weight: 600;
}
.login-header p {
  margin: 0;
  color: rgba(124, 247, 212, 0.6);
  font-size: 13px;
}
.login-form .el-input__inner {
  background: rgba(255, 255, 255, 0.06) !important;
  border: 1px solid rgba(124, 247, 212, 0.2) !important;
  color: #e0e0e0 !important;
  height: 44px !important;
}
.login-form .el-input__inner:focus {
  border-color: #7cf7d4 !important;
}
.role-group {
  display: flex;
  justify-content: center;
  gap: 32px;
  margin-top: 4px;
}
.role-group .el-radio__label {
  color: #ccc;
}
.role-group .el-radio.is-checked .el-radio__label {
  color: #7cf7d4;
}
.login-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  background: linear-gradient(135deg, #7cf7d4, #32d6ff) !important;
  border: none !important;
  color: #0a1a17 !important;
  font-weight: 600;
}
.login-btn:hover {
  opacity: 0.9;
}
.login-footer {
  margin-top: 16px;
  text-align: center;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.35);
  line-height: 1.8;
}
.login-footer span {
  display: block;
}
</style>
