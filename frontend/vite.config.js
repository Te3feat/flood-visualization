import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import cesium from 'vite-plugin-cesium'
import { resolve } from 'path'

export default defineConfig({
  plugins: [
    vue(),
    cesium({
      token: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiI2NzA0MDYzYy01YTVmLTQ2ZjktYWFjMS02MDJjMzk5NmNiZDkiLCJpZCI6MzU0MTQ1LCJpYXQiOjE3NzExNjYyOTN9.I-0RfnfEhsbZ9Zf6zCJ8JYstNgeKx7ruqWhCXUc0oWA'
    })
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
