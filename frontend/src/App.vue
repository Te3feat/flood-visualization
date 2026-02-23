<template>
  <div id="app">
    <div class="main-container">
      <aside class="sidebar">
        <ControlPanel
          ref="controlPanelRef"
          :min-elevation="minElevation"
          :max-elevation="maxElevation"
          :results="results"
          :dem-loaded="demLoaded"
          @calculate="handleCalculate"
          @animate="handleAnimate"
          @upload-dem="handleUploadDEM"
          @base-layer-change="handleBaseLayerChange"
        />
      </aside>
      <main class="content">
        <div id="cesiumContainer"></div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import ControlPanel from './components/ControlPanel.vue'
import { useCesium } from './composables/useCesium'

const { viewer, initViewer, addFloodPolygon, clearFloodData, flyToRegion, setBaseLayer } = useCesium()

// 数据
const minElevation = ref(0)
const maxElevation = ref(1000)
const results = ref([])
const demLoaded = ref(false)
const controlPanelRef = ref(null)

// 初始化
onMounted(() => {
  initViewer('cesiumContainer')

  // 设置默认视角（建始县业州镇）
  flyToRegion({
    west: 109.8,
    south: 30.3,
    east: 110.2,
    north: 30.7
  })
})

// 处理计算
const handleCalculate = async (params) => {
  try {
    console.log('Calculating with params:', params)
    const response = await axios.post('/api/flood/' + params.method, {
      water_level: params.waterLevel,
      entry_points: params.entryPoints
    })

    const data = response.data

    // 添加淹没多边形
    clearFloodData()
    addFloodPolygon(data.result_geojson, params.waterLevel)

    // 保存结果
    results.value = [{
      method: params.method,
      flooded_area: data.flooded_area,
      flooded_cells: data.flooded_cells,
      computation_time: data.computation_time
    }]
  } catch (error) {
    console.error('计算失败:', error)
    const detail = error.response?.data?.detail || error.message
    alert('计算失败: ' + detail)
  }
}

// 处理动画
const handleAnimate = async (params) => {
  const { waterLevel, method, entryPoints } = params

  const levels = []
  // 增加帧数，让动画更细腻
  const step = Math.ceil((maxElevation.value - minElevation.value) / 100)
  for (let i = minElevation.value; i <= waterLevel; i += step) {
    levels.push(i)
  }
  // 确保最后一个水位是目标水位
  if (levels[levels.length - 1] !== waterLevel) {
    levels.push(waterLevel)
  }

  console.log(`动画帧数: ${levels.length}, 方法: ${method}`)

  // 每帧延迟800ms
  const frameDelay = 800

  for (const level of levels) {
    try {
      const response = await axios.post('/api/flood/' + method, {
        water_level: level,
        entry_points: entryPoints
      })

      clearFloodData()
      addFloodPolygon(response.data.result_geojson, level)

      await new Promise(resolve => setTimeout(resolve, frameDelay))
    } catch (error) {
      console.error('动画播放失败:', error)
    }
  }
}

// 上传DEM
const handleUploadDEM = async () => {
  // 创建文件输入元素
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.tif,.tiff'

  input.onchange = async (e) => {
    const file = e.target.files[0]
    if (!file) return

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await axios.post('/api/terrain/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })

      const data = response.data
      if (data.status === 'success') {
        // 更新高程范围
        minElevation.value = Math.floor(data.min_elevation)
        maxElevation.value = Math.ceil(data.max_elevation)

        // 更新文件名显示
        if (controlPanelRef.value) {
          controlPanelRef.value.setDemFileName(file.name)
        }

        demLoaded.value = true

        alert('DEM加载成功！')
      }
    } catch (error) {
      console.error('上传失败:', error)
      alert('上传失败: ' + (error.response?.data?.detail || error.message))
    }
  }

  input.click()
}

// 底图切换
const handleBaseLayerChange = (layerType) => {
  setBaseLayer(layerType)
}
</script>

<style>
.main-container {
  display: flex;
  height: 100vh;
}

.sidebar {
  width: 350px;
  background: #f5f5f5;
  overflow-y: auto;
}

.content {
  flex: 1;
  position: relative;
}

#cesiumContainer {
  width: 100%;
  height: 100%;
}
</style>
