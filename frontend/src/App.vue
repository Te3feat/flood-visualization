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
          @start-click-entry="handleStartClickEntry"
          @stop-click-entry="handleStopClickEntry"
          @start-measure="handleStartMeasure"
          @stop-measure="handleStopMeasure"
        />
      </aside>
      <main class="content">
        <div id="cesiumContainer"></div>
        <Legend ref="legendRef" />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import ControlPanel from './components/ControlPanel.vue'
import Legend from './components/Legend.vue'
import { useCesium } from './composables/useCesium'
import StorageService from './services/storageService'

const { viewer, initViewer, addFloodPolygon, clearFloodData, flyToRegion, setBaseLayer, enableClickToAddEntryPoint, disableClickToAddEntryPoint, loadStudyAreaBoundary } = useCesium()

// 数据
const minElevation = ref(0)
const maxElevation = ref(1000)
const results = ref([])
const demLoaded = ref(false)
const controlPanelRef = ref(null)
const legendRef = ref(null)
const entryPoints = ref([])

// 加载入口点列表
const loadEntryPoints = () => {
  const points = StorageService.getEntryPoints()
  entryPoints.value = points.map(p => ({
    id: p.id,
    x: p.longitude,
    y: p.latitude,
    name: p.name
  }))
}

// 保存计算结果到历史记录
const saveToHistory = (result) => {
  StorageService.saveFloodResult({
    water_level: result.water_level,
    method: result.method,
    flooded_area: result.flooded_area,
    flooded_cells: result.flooded_cells,
    computation_time: result.computation_time,
    result_geojson: result.result_geojson
  })
}

// 保存视图状态
const saveViewState = (name) => {
  StorageService.saveViewState({
    name: name,
    camera_position: viewer.value ? JSON.stringify({
      destination: viewer.value.camera.position,
      heading: viewer.value.camera.heading,
      pitch: viewer.value.camera.pitch,
      roll: viewer.value.camera.roll
    }) : null,
    water_level: waterLevel,
    method: selectedMethod,
    entry_point_ids: entryPoints.value.map(ep => ep.id),
    base_layer: baseLayer
  })
}

// 加载视图状态
const loadViewState = (name) => {
  const state = StorageService.loadViewState(name)
  if (state && viewer.value) {
    const cameraPos = JSON.parse(state.camera_position)
    viewer.value.camera.setView({
      destination: cameraPos.destination,
      orientation: {
        heading: cameraPos.heading,
        pitch: cameraPos.pitch,
        roll: cameraPos.roll
      }
    })
  }
}

// 临时变量（从controlPanel获取）
const waterLevel = ref(0)
const selectedMethod = ref('source')
const baseLayer = ref('osm')

// 初始化
onMounted(() => {
  initViewer('cesiumContainer')

  // 加载研究区边界
  loadStudyAreaBoundary()

  // 加载入口点
  loadEntryPoints()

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

    // 保存到历史记录
    saveToHistory({
      water_level: params.waterLevel,
      method: params.method,
      flooded_area: data.flooded_area,
      flooded_cells: data.flooded_cells,
      computation_time: data.computation_time,
      result_geojson: data.result_geojson
    })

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

// 点击标注入口点
let clickEntryHandler = null
const handleStartClickEntry = (callback) => {
  if (viewer.value) {
    clickEntryHandler = enableClickToAddEntryPoint(callback)
  }
}

const handleStopClickEntry = () => {
  if (clickEntryHandler) {
    disableClickToAddEntryPoint(clickEntryHandler)
    clickEntryHandler = null
  }
}

// 测量工具
import { useMeasure } from './composables/useMeasure'
let measureInstance = null

const handleStartMeasure = (type) => {
  if (viewer.value) {
    measureInstance = useMeasure(viewer.value)
    measureInstance.startMeasure(type)
  }
}

const handleStopMeasure = () => {
  if (measureInstance) {
    measureInstance.clearMeasure()
    measureInstance = null
  }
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
