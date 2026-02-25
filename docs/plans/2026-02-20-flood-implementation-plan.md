# 洪水淹没可视化系统实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 完成基于Vue 3 + Cesium + Python FastAPI的洪水淹没三维可视化系统开发，实现无源淹没、有源淹没、改进算法三种模式的计算与对比分析，并添加localStorage持久化、水深可视化、入口点标注、测量工具等增强功能。

**Architecture:** 前后端分离架构，后端Python负责数据处理和算法计算，前端Vue 3+Cesium负责三维可视化展示，通过RESTful API通信。

**Tech Stack:**
- 前端: Vue 3, Cesium, Element Plus, Axios, localStorage
- 后端: Python 3.10+, FastAPI, Rasterio, NumPy, Shapely
- 数据: GeoTIFF DEM, Shapefile, localStorage

---

## 阶段一：环境搭建与项目初始化（已完成）

### Task 1: 创建项目目录结构 ✅

### Task 2: 配置Python后端环境 ✅

### Task 3: 搭建Vue 3前端项目 ✅

---

## 阶段二：后端核心模块开发

### Task 4: 创建FastAPI应用基础结构 ✅

### Task 5: 开发DEM数据读取模块 ✅

### Task 6: 实现无源淹没算法 ✅

### Task 7: 实现有源淹没算法 ✅

### Task 8: 实现改进算法 ✅

---

## 阶段三：数据持久化模块（localStorage）

### Task 9: 创建前端localStorage数据管理服务

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/services/storageService.js`

**Step 1: 创建localStorage存储服务**

```javascript
// 存储服务 - 使用浏览器localStorage实现数据持久化
const STORAGE_KEYS = {
  ENTRY_POINTS: 'flood_entry_points',
  FLOOD_HISTORY: 'flood_history',
  VIEW_STATES: 'flood_view_states'
}

class StorageService {
  // 入口点管理
  static getEntryPoints() {
    const data = localStorage.getItem(STORAGE_KEYS.ENTRY_POINTS)
    return data ? JSON.parse(data) : []
  }

  static addEntryPoint(point) {
    const points = this.getEntryPoints()
    point.id = Date.now()
    point.created_at = new Date().toISOString()
    points.push(point)
    localStorage.setItem(STORAGE_KEYS.ENTRY_POINTS, JSON.stringify(points))
    return point.id
  }

  static deleteEntryPoint(id) {
    const points = this.getEntryPoints().filter(p => p.id !== id)
    localStorage.setItem(STORAGE_KEYS.ENTRY_POINTS, JSON.stringify(points))
  }

  // 历史记录管理
  static getFloodHistory(limit = 100) {
    const data = localStorage.getItem(STORAGE_KEYS.FLOOD_HISTORY)
    const history = data ? JSON.parse(data) : []
    return history.slice(0, limit)
  }

  static saveFloodResult(result) {
    const history = this.getFloodHistory()
    result.id = Date.now()
    result.created_at = new Date().toISOString()
    history.unshift(result)
    localStorage.setItem(STORAGE_KEYS.FLOOD_HISTORY, JSON.stringify(history))
  }

  static deleteFloodResult(id) {
    const history = this.getFloodHistory().filter(r => r.id !== id)
    localStorage.setItem(STORAGE_KEYS.FLOOD_HISTORY, JSON.stringify(history))
  }

  // 视图状态管理
  static getViewStates() {
    const data = localStorage.getItem(STORAGE_KEYS.VIEW_STATES)
    return data ? JSON.parse(data) : []
  }

  static saveViewState(state) {
    const states = this.getViewStates()
    const existing = states.findIndex(s => s.name === state.name)
    state.updated_at = new Date().toISOString()
    if (existing >= 0) {
      states[existing] = state
    } else {
      state.id = Date.now()
      state.created_at = state.updated_at
      states.push(state)
    }
    localStorage.setItem(STORAGE_KEYS.VIEW_STATES, JSON.stringify(states))
  }

  static loadViewState(name) {
    const states = this.getViewStates()
    return states.find(s => s.name === name)
  }

  static deleteViewState(name) {
    const states = this.getViewStates().filter(s => s.name !== name)
    localStorage.setItem(STORAGE_KEYS.VIEW_STATES, JSON.stringify(states))
  }
}

export default StorageService
```

---

### Task 10: 前端数据管理功能集成

**Modify:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/App.vue`

在前端集成localStorage数据管理功能：

```javascript
import StorageService from './services/storageService'

// 获取入口点列表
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
    camera_position: viewer.camera.position,
    water_level: waterLevel.value,
    method: selectedMethod.value,
    entry_point_ids: entryPoints.value.map(ep => ep.id),
    base_layer: baseLayer.value
  })
}

// 加载视图状态
const loadViewState = (name) => {
  const state = StorageService.loadViewState(name)
  if (state) {
    // 恢复相机位置、洪水位、算法等
  }
}
```

---

### Task 11: 修改淹没计算结果保存逻辑

**Modify:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/App.vue`

在每次淹没计算完成后自动保存结果到localStorage：

```javascript
const handleCalculate = async (params) => {
  try {
    const response = await axios.post('/api/flood/' + params.method, {
      water_level: params.waterLevel,
      entry_points: params.entryPoints
    })

    const data = response.data

    // 保存到历史记录
    saveToHistory(data)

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
  }
}
```

---

## 阶段四：前端可视化增强

### Task 12: 实现水深分级可视化

**Modify:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/composables/useCesium.js`

添加水深分级渲染功能：

```javascript
const addFloodPolygon = (geojson, waterLevel, depthData = null, options = {}) => {
  const { color = Cesium.Color.BLUE.withAlpha(0.4) } = options

  // 如果有水深数据，使用分级颜色
  if (depthData) {
    const depthLevels = [
      { min: 0, max: 1, color: Cesium.Color.fromCssColorString('#87CEEB') },
      { min: 1, max: 3, color: Cesium.Color.fromCssColorString('#00BFFF') },
      { min: 3, max: 5, color: Cesium.Color.fromCssColorString('#0000CD') },
      { min: 5, max: Infinity, color: Cesium.Color.fromCssColorString('#000080') }
    ]

    // 根据水深设置颜色
    const getColor = (depth) => {
      for (const level of depthLevels) {
        if (depth >= level.min && depth < level.max) {
          return level.color.withAlpha(0.5)
        }
      }
      return color
    }
  }

  // 现有代码...
}
```

### Task 13: 实现右下角图例显示

**Create:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/components/Legend.vue`

```vue
<template>
  <div class="legend" v-if="visible">
    <h4>水深分级</h4>
    <div class="legend-item">
      <span class="color-box" style="background: #87CEEB;"></span>
      <span>0-1m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #00BFFF;"></span>
      <span>1-3m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #0000CD;"></span>
      <span>3-5m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #000080;"></span>
      <span>>5m</span>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const visible = ref(true)
</script>

<style scoped>
.legend {
  position: absolute;
  bottom: 30px;
  right: 30px;
  background: rgba(255,255,255,0.9);
  padding: 15px;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.2);
  z-index: 100;
}
.legend h4 {
  margin: 0 0 10px 0;
}
.legend-item {
  display: flex;
  align-items: center;
  margin: 5px 0;
}
.color-box {
  display: inline-block;
  width: 20px;
  height: 15px;
  margin-right: 8px;
}
</style>
```

### Task 14: 实现点击地图标注入口点

**Modify:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/composables/useCesium.js`

```javascript
const enableClickToAddEntryPoint = (callback) => {
  const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas)

  handler.setInputAction(function(click) {
    const cartesian = viewer.camera.pickEllipsoid(click.position)

    if (cartesian) {
      const cartographic = Cesium.Cartographic.fromCartesian(cartesian)
      const lon = Cesium.Math.toDegrees(cartographic.longitude)
      const lat = Cesium.Math.toDegrees(cartographic.latitude)

      // 添加标记点
      const entity = viewer.entities.add({
        position: cartesian,
        point: {
          pixelSize: 10,
          color: Cesium.Color.RED,
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2
        },
        label: {
          text: `(${lon.toFixed(4)}, ${lat.toFixed(4)})`,
          font: '12px sans-serif',
          fillColor: Cesium.Color.BLACK,
          showBackground: true,
          backgroundColor: new Cesium.Color(1, 1, 1, 0.7)
        }
      })

      // 回调
      if (callback) {
        callback({ lon, lat, entity })
      }
    }
  }, Cesium.ScreenSpaceEventType.LEFT_CLICK)

  return handler
}

const disableClickToAddEntryPoint = (handler) => {
  if (handler) {
    handler.destroy()
  }
}
```

### Task 15: 实现测量工具

**Create:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/composables/useMeasure.js`

```javascript
import * as Cesium from 'cesium'

export function useMeasure(viewer) {
  let activeMeasure = null
  let measurePoints = []
  let measureEntity = null

  const startMeasure = (type) => {
    activeMeasure = type
    measurePoints = []

    const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas)

    handler.setInputAction((click) => {
      const cartesian = viewer.camera.pickEllipsoid(click.position)
      if (cartesian) {
        measurePoints.push(cartesian)

        // 添加测量点标记
        viewer.entities.add({
          position: cartesian,
          point: {
            pixelSize: 5,
            color: Cesium.Color.YELLOW
          }
        })

        // 更新测量线
        updateMeasureLine()
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK)

    return handler
  }

  const updateMeasureLine = () => {
    if (measurePoints.length < 2) return

    let distance = 0
    let area = 0

    if (activeMeasure === 'distance') {
      // 计算总距离
      for (let i = 0; i < measurePoints.length - 1; i++) {
        distance += Cesium.Cartesian3.distance(measurePoints[i], measurePoints[i+1])
      }

      // 显示距离
      if (measureEntity) {
        viewer.entities.remove(measureEntity)
      }

      measureEntity = viewer.entities.add({
        polyline: {
          positions: measurePoints,
          width: 3,
          material: Cesium.Color.YELLOW
        }
      })

      console.log(`总距离: ${distance.toFixed(2)} 米`)
    } else if (activeMeasure === 'area') {
      // 计算面积
      const positions = measurePoints.map(p => {
        const c = Cesium.Cartographic.fromCartesian(p)
        return Cesium.Cartesian3.fromRadians(c.longitude, c.latitude)
      })

      area = Math.abs(Cesium.PolygonPipeline.computeArea2D(positions))

      if (measureEntity) {
        viewer.entities.remove(measureEntity)
      }

      measureEntity = viewer.entities.add({
        polygon: {
          hierarchy: measurePoints,
          material: Cesium.Color.YELLOW.withAlpha(0.3),
          outline: true,
          outlineColor: Cesium.Color.YELLOW
        }
      })

      console.log(`总面积: ${area.toFixed(2)} 平方米`)
    }
  }

  const clearMeasure = () => {
    measurePoints = []
    activeMeasure = null
    if (measureEntity) {
      viewer.entities.remove(measureEntity)
      measureEntity = null
    }
  }

  return {
    startMeasure,
    clearMeasure
  }
}
```

### Task 16: 实现视图状态保存与加载

**Modify:** `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/App.vue`

```javascript
// 保存视图状态
const saveViewState = async (name) => {
  const camera = viewer.camera

  await axios.post('/api/view-states', {
    name: name,
    camera_position: {
      destination: camera.position,
      heading: camera.heading,
      pitch: camera.pitch,
      roll: camera.roll
    },
    water_level: waterLevel.value,
    method: selectedMethod.value,
    entry_point_ids: entryPoints.value.map(ep => ep.id),
    base_layer: baseLayer.value
  })
}

// 加载视图状态
const loadViewState = async (name) => {
  const response = await axios.get(`/api/view-states/${name}`)
  const state = response.data

  const cameraPos = JSON.parse(state.camera_position)
  viewer.camera.setView({
    destination: cameraPos.destination,
    orientation: {
      heading: cameraPos.heading,
      pitch: cameraPos.pitch,
      roll: cameraPos.roll
    }
  })

  waterLevel.value = state.water_level
  selectedMethod.value = state.method
}
```

---

## 阶段五：Docker部署配置

### Task 17: 创建Docker配置文件

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/Dockerfile`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/Dockerfile`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/docker-compose.yml`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/nginx.conf`

**Step 1: 后端Dockerfile**

```dockerfile
FROM python:3

WORKDIR /.10-slimapp

RUN apt-get update && apt-get install -y \
    gdal-bin \
    libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 2: 前端Dockerfile**

```dockerfile
FROM node:18-alpine as build

WORKDIR /app
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

**Step 3: docker-compose.yml**

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - DATA_DIR=/app/data
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped
```

**Step 4: nginx.conf**

```nginx
server {
    listen 80;
    server_name localhost;

    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 阶段六：系统集成与测试

### Task 18: 前后端联调测试

**Step 1: 启动后端服务**

```bash
cd /Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend
source venv/bin/activate
uvicorn main:app --reload
```

**Step 2: 启动前端开发服务器**

```bash
cd /Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend
npm run dev
```

**Step 3: 测试新增功能**

- 测试数据库服务初始化和CRUD操作
- 测试入口点API
- 测试视图状态保存/加载
- 测试历史记录查询
- 测试水深分级可视化
- 测试点击标注入口点
- 测试距离/面积测量

### Task 19: Docker部署测试

```bash
cd /Users/xiaminzhe/Documents/Obsidian Vault/20260219/code
docker-compose build
docker-compose up -d
docker-compose logs -f
```

---

## 执行方式

**Plan complete and saved to `docs/plans/2026-02-20-flood-implementation-plan.md`. Two execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
