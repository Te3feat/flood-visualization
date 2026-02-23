<template>
  <div class="control-panel">
    <h2>洪水淹没可视化</h2>

    <!-- 数据加载 -->
    <div class="section">
      <h3>数据管理</h3>
      <el-button type="primary" @click="handleUploadDEM">上传DEM</el-button>
      <el-input
        v-model="demFileName"
        placeholder="已加载DEM文件"
        disabled
        style="margin-top: 10px"
      />
    </div>

    <!-- 洪水位设置 -->
    <div class="section">
      <h3>洪水位设置</h3>
      <el-slider
        v-model="waterLevel"
        :min="minElevation"
        :max="maxElevation"
        :step="1"
        show-input
        :disabled="!demLoaded"
      />
      <div class="water-level-display">{{ waterLevel }} m</div>
    </div>

    <!-- 算法选择 -->
    <div class="section">
      <h3>算法选择</h3>
      <el-radio-group v-model="selectedMethod" :disabled="!demLoaded">
        <el-radio value="unconfined">无源淹没</el-radio>
        <el-radio value="confined">有源淹没</el-radio>
        <el-radio value="optimized">改进算法</el-radio>
      </el-radio-group>
    </div>

    <!-- 入口点设置（有源/改进算法时显示） -->
    <div class="section" v-if="showEntryPoints">
      <h3>河道入口点</h3>
      <el-input v-model="entryPointX" placeholder="经度" type="number" />
      <el-input v-model="entryPointY" placeholder="纬度" type="number" style="margin-top: 5px" />
      <div style="margin-top: 5px">
        <el-button @click="addEntryPoint">添加入口点</el-button>
        <el-button @click="useDefaultEntryPoint" :disabled="!demLoaded">使用默认入口点</el-button>
      </div>
      <div v-if="entryPoints.length === 0" style="color: #999; font-size: 12px; margin-top: 5px">
        提示：请添加入口点到列表后再计算
      </div>
      <ul class="entry-points-list" v-if="entryPoints.length > 0">
        <li v-for="(point, index) in entryPoints" :key="index">
          ({{ point.x.toFixed(4) }}, {{ point.y.toFixed(4) }})
          <el-button size="small" type="danger" @click="removeEntryPoint(index)">删除</el-button>
        </li>
      </ul>
    </div>

    <!-- 计算与动画 -->
    <div class="section">
      <el-button type="primary" @click="handleCalculate" :loading="calculating" :disabled="!demLoaded">
        开始计算
      </el-button>
      <el-button @click="handleAnimate" :disabled="!hasResults">
        播放动画
      </el-button>
    </div>

    <!-- 结果展示 -->
    <div class="section" v-if="hasResults">
      <h3>计算结果</h3>
      <el-table :data="resultTable" style="width: 100%" size="small">
        <el-table-column prop="method" label="算法" width="80" />
        <el-table-column prop="floodedArea" label="面积(km²)" />
        <el-table-column prop="floodedCells" label="像元数" />
        <el-table-column prop="computationTime" label="时间(s)" />
      </el-table>
    </div>

    <!-- 底图切换 -->
    <div class="section">
      <h3>底图切换</h3>
      <el-radio-group v-model="baseLayer" @change="handleBaseLayerChange">
        <el-radio value="satellite">卫星图</el-radio>
        <el-radio value="street">街道图</el-radio>
      </el-radio-group>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'

const props = defineProps({
  minElevation: { type: Number, default: 0 },
  maxElevation: { type: Number, default: 1000 },
  results: { type: Array, default: () => [] },
  demLoaded: { type: Boolean, default: false }
})

const emit = defineEmits(['calculate', 'animate', 'upload-dem', 'base-layer-change'])

// 洪水位
const waterLevel = ref(500)

// 算法选择
const selectedMethod = ref('unconfined')

// 入口点
const entryPointX = ref('')
const entryPointY = ref('')
const entryPoints = ref([])

// DEM文件名
const demFileName = ref('')

// 底图
const baseLayer = ref('satellite')

// 加载状态
const calculating = ref(false)
const hasResults = computed(() => props.results.length > 0)

// 显示入口点设置
const showEntryPoints = computed(() => {
  return ['confined', 'optimized'].includes(selectedMethod.value)
})

// 结果表格数据
const resultTable = computed(() => {
  return props.results.map(r => ({
    method: r.method === 'unconfined' ? '无源' :
           r.method === 'confined' ? '有源' : '改进',
    floodedArea: r.flooded_area,
    floodedCells: r.flooded_cells,
    computationTime: r.computation_time
  }))
})

// 添加入口点
const addEntryPoint = () => {
  const x = parseFloat(entryPointX.value)
  const y = parseFloat(entryPointY.value)
  if (!isNaN(x) && !isNaN(y)) {
    entryPoints.value.push({ x, y })
    entryPointX.value = ''
    entryPointY.value = ''
  }
}

// 删除入口点
const removeEntryPoint = (index) => {
  entryPoints.value.splice(index, 1)
}

// 使用默认入口点（最低点）
const useDefaultEntryPoint = async () => {
  try {
    const response = await axios.get('/api/terrain/lowest-point')
    const lowest = response.data
    // 自动填入并添加
    entryPointX.value = lowest.lon.toString()
    entryPointY.value = lowest.lat.toString()
    addEntryPoint()
  } catch (error) {
    console.error('获取默认入口点失败:', error)
  }
}

// 处理计算
const handleCalculate = () => {
  calculating.value = true
  emit('calculate', {
    waterLevel: waterLevel.value,
    method: selectedMethod.value,
    entryPoints: entryPoints.value
  })
  setTimeout(() => calculating.value = false, 1000)
}

// 处理动画
const handleAnimate = () => {
  emit('animate', {
    waterLevel: waterLevel.value,
    method: selectedMethod.value,
    entryPoints: entryPoints.value
  })
}

// 上传DEM
const handleUploadDEM = () => {
  emit('upload-dem')
}

// 底图切换
const handleBaseLayerChange = (value) => {
  emit('base-layer-change', value)
}

// 暴露方法给父组件
const setDemFileName = (name) => {
  demFileName.value = name
}

defineExpose({
  setDemFileName
})
</script>

<style scoped>
.control-panel {
  padding: 10px;
}

.section {
  margin-bottom: 20px;
  padding: 10px;
  background: white;
  border-radius: 4px;
}

.section h3 {
  margin-bottom: 10px;
  font-size: 14px;
  color: #666;
}

.water-level-display {
  text-align: center;
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
  margin-top: 10px;
}

.entry-points-list {
  list-style: none;
  padding: 0;
  margin-top: 10px;
}

.entry-points-list li {
  padding: 5px;
  background: #f0f0f0;
  margin: 5px 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
