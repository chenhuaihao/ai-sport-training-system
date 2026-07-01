const { defineConfig } = require('@vue/cli-service')
module.exports = defineConfig({
  transpileDependencies: [],
  assetsDir: '',
  lintOnSave: false,
  devServer: {
    port: 8080,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      },
      '/uploads': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      },
      '/outputs': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      },
      '/assets': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      },
      '/media': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      }
    }
  }
})
