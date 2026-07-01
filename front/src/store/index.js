import Vue from 'vue'
import Vuex from 'vuex'
import { getUserInfoApi } from '@/request/api'

Vue.use(Vuex)

export default new Vuex.Store({
  state: {
    token: localStorage.getItem('token') || '',
    userInfo: JSON.parse(localStorage.getItem('userInfo') || '{}'),
    sidebarCollapse: false
  },
  mutations: {
    SET_TOKEN (state, token) {
      state.token = token
      localStorage.setItem('token', token)
    },
    SET_USERINFO (state, info) {
      state.userInfo = info
      localStorage.setItem('userInfo', JSON.stringify(info))
    },
    TOGGLE_SIDEBAR (state) {
      state.sidebarCollapse = !state.sidebarCollapse
    },
    LOGOUT (state) {
      state.token = ''
      state.userInfo = {}
      localStorage.removeItem('token')
      localStorage.removeItem('userInfo')
    }
  },
  actions: {
    // 登录成功后提交 token 并获取用户信息
    afterLogin ({ commit }, { token, userInfo }) {
      commit('SET_TOKEN', token)
      commit('SET_USERINFO', userInfo)
    },
    // 从后端刷新 userInfo
    async fetchUserInfo ({ commit }) {
      const res = await getUserInfoApi()
      if (res.data) {
        commit('SET_USERINFO', res.data)
      }
      return res
    },
    logout ({ commit }) {
      commit('LOGOUT')
    }
  },
  getters: {
    token: state => state.token,
    userInfo: state => state.userInfo,
    isLoggedIn: state => !!state.token,
    isTeacher: state => state.userInfo.role === 'teacher',
    isStudent: state => state.userInfo.role === 'student',
    sidebarCollapse: state => state.sidebarCollapse
  }
})
