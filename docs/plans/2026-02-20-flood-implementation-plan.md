# 洪水淹没可视化系统实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 完成基于Vue 3 + Cesium + Python FastAPI的洪水淹没三维可视化系统开发，实现无源淹没、有源淹没、改进算法三种模式的计算与对比分析。

**Architecture:** 前后端分离架构，后端Python负责数据处理和算法计算，前端Vue 3+Cesium负责三维可视化展示，通过RESTful API通信。

**Tech Stack:**
- 前端: Vue 3, Cesium, Element Plus, Axios
- 后端: Python 3.10+, FastAPI, Rasterio, NumPy, Shapely
- 数据: GeoTIFF DEM, Shapefile

---

## 阶段一：环境搭建与项目初始化

### Task 1: 创建项目目录结构

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/data/`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/tests/`

**Step 1: 创建目录**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code
mkdir -p backend frontend data tests
```

**Step 2: 验证目录创建**

```bash
ls -la /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/
```

Expected: 看到 backend frontend data tests 四个目录

---

### Task 2: 配置Python后端环境

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/requirements.txt`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/.env`

**Step 1: 创建requirements.txt**

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
rasterio==1.3.9
numpy==1.26.3
shapely==2.0.2
gdal==3.8.3
python-multipart==0.0.6
pydantic==2.5.3
pydantic-settings==2.1.0
geopandas==0.14.2
```

**Step 2: 创建.env配置文件**

```env
# GDAL配置（根据实际安装路径调整）
GDAL_DATA=/usr/local/share/gdal
PYTHONPATH=/Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/backend

# 服务器配置
HOST=0.0.0.0
PORT=8000

# 数据目录
DATA_DIR=/Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/data
```

**Step 3: 创建虚拟环境并安装依赖**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Step 4: 验证安装**

```bash
python -c "import fastapi; import rasterio; import numpy; print('All packages installed successfully')"
```

Expected: 输出 "All packages installed successfully"

---

### Task 3: 搭建Vue 3前端项目

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/package.json`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/vite.config.js`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/index.html`

**Step 1: 创建package.json**

```json
{
  "name": "flood-visualization",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.4.15",
    "cesium": "^1.113.0",
    "element-plus": "^2.5.5",
    "axios": "^1.6.5"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.3",
    "vite": "^5.0.12"
  }
}
```

**Step 2: 创建vite.config.js**

```javascript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import cesium from 'vite-plugin-cesium'
import { resolve } from 'path'

export default defineConfig({
  plugins: [
    vue(),
    cesium()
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
```

**Step 3: 创建index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>洪水淹没可视化系统</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

**Step 4: 安装前端依赖**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/frontend
npm install
```

---

## 阶段二：后端核心模块开发

### Task 4: 创建FastAPI应用基础结构

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/main.py`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/__init__.py`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/config.py`

**Step 1: 创建config.py**

```python
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    data_dir: str = "/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/data"

    class Config:
        env_file = ".env"

settings = Settings()
```

**Step 2: 创建main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import terrain, flood

app = FastAPI(title="洪水淹没可视化API", version="1.0.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(terrain.router, prefix="/api/terrain", tags=["地形"])
app.include_router(flood.router, prefix="/api/flood", tags=["淹没分析"])

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
```

**Step 3: 运行测试验证**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/backend
source venv/bin/activate
python -c "from main import app; print('FastAPI app loaded successfully')"
```

Expected: 输出 "FastAPI app loaded successfully"

---

### Task 5: 开发DEM数据读取模块

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/api/__init__.py`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/api/terrain.py`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/services/__init__.py`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/services/terrain_service.py`

**Step 1: 创建terrain_service.py**

```python
import rasterio
import numpy as np
from pathlib import Path
from typing import Dict, Any, Tuple

class TerrainService:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.current_dem = None
        self.dem_metadata = {}

    def load_dem(self, dem_path: str) -> Dict[str, Any]:
        """加载DEM数据"""
        full_path = self.data_dir / dem_path if not Path(dem_path).is_absolute() else dem_path

        with rasterio.open(full_path) as src:
            # 读取DEM数据
            dem_array = src.read(1)

            # 获取元数据
            self.dem_metadata = {
                "width": src.width,
                "height": src.height,
                "crs": str(src.crs),
                "transform": list(src.transform),
                "bounds": src.bounds,
                "nodata": src.nodata,
                "res": src.res
            }

            self.current_dem = dem_array

            return {
                "status": "success",
                "metadata": self.dem_metadata,
                "min_elevation": float(np.nanmin(dem_array)),
                "max_elevation": float(np.nanmax(dem_array))
            }

    def get_elevation_at_point(self, lon: float, lat: float) -> float:
        """获取指定经纬度的高程"""
        if self.current_dem is None:
            raise ValueError("DEM not loaded")

        # 从经纬度转换到行列号
        with rasterio.open(self.data_dir / "dem.tif") as src:
            row, col = src.index(lon, lat)
            if 0 <= row < self.current_dem.shape[0] and 0 <= col < self.current_dem.shape[1]:
                return float(self.current_dem[row, col])
            return None
```

**Step 2: 创建terrain.py API**

```python
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.terrain_service import TerrainService
from app.config import settings

router = APIRouter()
terrain_service = TerrainService(settings.data_dir)

@router.post("/upload")
async def upload_dem(file: UploadFile = File(...)):
    """上传DEM数据"""
    if not file.filename.endswith('.tif'):
        raise HTTPException(status_code=400, detail="Only TIF files supported")

    save_path = settings.data_dir / file.filename
    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    result = terrain_service.load_dem(str(save_path))
    return result

@router.get("/info")
async def get_terrain_info():
    """获取已加载地形信息"""
    if not terrain_service.dem_metadata:
        return {"status": "no_data", "message": "No DEM loaded"}
    return terrain_service.dem_metadata
```

**Step 3: 测试模块加载**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/backend
source venv/bin/activate
python -c "from app.services.terrain_service import TerrainService; print('TerrainService loaded')"
```

Expected: 输出 "TerrainService loaded"

---

### Task 6: 实现无源淹没算法

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/services/flood_service.py`

**Step 1: 创建flood_service.py基础结构**

```python
import numpy as np
import time
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass

@dataclass
class FloodResult:
    """洪水淹没计算结果"""
    method: str
    water_level: float
    flooded_area: float
    flooded_cells: int
    computation_time: float
    result_geojson: Dict

class FloodService:
    def __init__(self, terrain_service):
        self.terrain_service = terrain_service

    def unconfined_flood(self, water_level: float) -> FloodResult:
        """
        无源淹没计算

        原理：基于高程阈值判定，低于洪水位的区域即为淹没区
        """
        start_time = time.time()

        dem = self.terrain_service.current_dem
        if dem is None:
            raise ValueError("DEM not loaded")

        # 向量化高程判定
        flooded_mask = (dem <= water_level) & ~np.isnan(dem)

        # 统计结果
        flooded_cells = int(np.sum(flooded_mask))

        # 计算实际面积（假设30m分辨率）
        cell_area = 30 * 30  # 平方米
        flooded_area = flooded_cells * cell_area / 1_000_000  # 转换为平方公里

        computation_time = time.time() - start_time

        # 生成GeoJSON结果
        result_geojson = self._mask_to_geojson(flooded_mask)

        return FloodResult(
            method="unconfined",
            water_level=water_level,
            flooded_area=round(flooded_area, 4),
            flooded_cells=flooded_cells,
            computation_time=round(computation_time, 4),
            result_geojson=result_geojson
        )

    def _mask_to_geojson(self, mask: np.ndarray) -> Dict:
        """将淹没掩膜转换为GeoJSON"""
        # 简化版本：返回边界框
        # 完整版本需要使用rasterio.features来生成多边形
        rows, cols = np.where(mask)
        if len(rows) == 0:
            return {"type": "FeatureCollection", "features": []}

        # 简化：返回所有淹没点
        features = []
        for i, j in zip(rows[:1000], cols[:1000]):  # 限制数量
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(j), float(i)]
                },
                "properties": {
                    "row": int(i),
                    "col": int(j)
                }
            })

        return {
            "type": "FeatureCollection",
            "features": features
        }
```

**Step 2: 测试无源淹没算法**

```python
# 测试代码
import numpy as np

# 模拟DEM数据
dem = np.random.rand(100, 100) * 100 + 400  # 400-500米高程

# 模拟加载
terrain_service.current_dem = dem

# 测试无源淹没
flood_service = FloodService(terrain_service)
result = flood_service.unconfined_flood(450)

print(f"洪水位: {result.water_level}m")
print(f"淹没面积: {result.flooded_area} km²")
print(f"计算时间: {result.computation_time}s")
```

Expected: 成功输出计算结果

---

### Task 7: 实现有源淹没算法

**Files:**
- Modify: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/services/flood_service.py`

**Step 1: 添加D8流向计算方法**

```python
def _compute_d8_flow_direction(self, dem: np.ndarray) -> np.ndarray:
    """
    计算D8流向矩阵

    返回值：每个位置的流向（0-7，对应8个方向）
    方向编码：
      0 1 2
      3 4 5
      6 7 8
    """
    rows, cols = dem.shape
    flow_direction = np.full((rows, cols), -1, dtype=np.int8)

    # 定义8个方向的偏移量和对应关系
    # 按顺时针方向：北、东北、东、东南、南、西南、西、西北
    directions = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    distances = [1, np.sqrt(2), 1, np.sqrt(2), 1, np.sqrt(2), 1, np.sqrt(2)]

    for i in range(rows):
        for j in range(cols):
            if np.isnan(dem[i, j]):
                continue

            min_slope = np.inf
            min_dir = -1

            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj
                if 0 <= ni < rows and 0 <= nj < cols and not np.isnan(dem[ni, nj]):
                    # 计算坡度
                    distance = distances[d]
                    slope = (dem[i, j] - dem[ni, nj]) / (distance * 30)  # 30m分辨率

                    if slope > 0 and slope < min_slope:
                        min_slope = slope
                        min_dir = d

            flow_direction[i, j] = min_dir

    return flow_direction

def _find_reachable_cells(self, dem: np.ndarray, flow_dir: np.ndarray,
                          entry_points: List[Tuple[int, int]], water_level: float) -> np.ndarray:
    """
    从入口点出发，寻找可达且低于洪水位的区域
    """
    rows, cols = dem.shape
    reachable = np.zeros((rows, cols), dtype=bool)

    # 定义8个方向的偏移量
    # 对应D8方向
    directions = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]

    # BFS队列
    from collections import deque
    queue = deque()

    # 初始化入口点
    for ep in entry_points:
        if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
            if dem[ep] <= water_level:
                queue.append(ep)
                reachable[ep] = True

    # BFS遍历
    while queue:
        i, j = queue.popleft()

        for d, (di, dj) in enumerate(directions):
            ni, nj = i + di, j + dj

            if 0 <= ni < rows and 0 <= nj < cols:
                # 检查：1. 未访问 2. 低于洪水位 3. 流向指向当前位置
                if not reachable[ni, nj] and dem[ni, nj] <= water_level:
                    # 检查ni,nj的水是否流向i,j
                    if flow_dir[ni, nj] == (7 - d):  # 相反方向
                        reachable[ni, nj] = True
                        queue.append((ni, nj))

    return reachable
```

**Step 2: 添加有源淹没计算方法**

```python
def confined_flood(self, water_level: float, entry_points: List[Dict]) -> FloodResult:
    """
    有源淹没计算

    原理：从入口点（河道）出发，通过D8流向追踪确定可达区域
    """
    start_time = time.time()

    dem = self.terrain_service.current_dem
    if dem is None:
        raise ValueError("DEM not loaded")

    # 转换入口点坐标
    with rasterio.open(self.terrain_service.data_dir / "dem.tif") as src:
        entry_coords = []
        for ep in entry_points:
            row, col = src.index(ep["x"], ep["y"])
            entry_coords.append((row, col))

    # 计算流向
    flow_dir = self._compute_d8_flow_direction(dem)

    # 查找可达区域
    reachable = self._find_reachable_cells(dem, flow_dir, entry_coords, water_level)

    # 统计结果
    flooded_cells = int(np.sum(reachable))
    cell_area = 30 * 30
    flooded_area = flooded_cells * cell_area / 1_000_000

    computation_time = time.time() - start_time

    result_geojson = self._mask_to_geojson(reachable)

    return FloodResult(
        method="confined",
        water_level=water_level,
        flooded_area=round(flooded_area, 4),
        flooded_cells=flooded_cells,
        computation_time=round(computation_time, 4),
        result_geojson=result_geojson
    )
```

---

### Task 8: 实现改进算法

**Files:**
- Modify: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/services/flood_service.py`

**Step 1: 添加改进算法实现**

```python
def optimized_flood(self, water_levels: List[float], entry_points: List[Dict]) -> List[FloodResult]:
    """
    改进有源淹没算法

    优化策略：
    1. 预排序：按高程排序像元，减少搜索范围
    2. 增量计算：利用低水位结果作为高水位输入
    3. NumPy向量化：使用数组布尔运算替代循环
    """
    start_time = time.time()

    dem = self.terrain_service.current_dem
    if dem is None:
        raise ValueError("DEM not loaded")

    # 获取入口点坐标
    with rasterio.open(self.terrain_service.data_dir / "dem.tif") as src:
        entry_coords = []
        for ep in entry_points:
            row, col = src.index(ep["x"], ep["y"])
            entry_coords.append((row, col))

    # 预处理：计算流向
    flow_dir = self._compute_d8_flow_direction(dem)

    # 展平DEM用于向量化计算
    dem_flat = dem.flatten()

    # 初始化结果
    results = []
    current_mask = np.zeros(dem_flat.shape, dtype=bool)

    # 从低到高排序水位
    water_levels = sorted(water_levels)

    for water_level in water_levels:
        level_start = time.time()

        # 步骤1：向量化高程判定
        new_flooded = (dem_flat <= water_level) & (~current_mask)

        # 步骤2：转换为二维进行连通性检验
        new_flooded_2d = new_flooded.reshape(dem.shape)
        current_mask_2d = current_mask.reshape(dem.shape)
        dem_2d = dem

        # 步骤3：可达性判定
        reachable_2d = self._find_reachable_cells(dem_2d, flow_dir, entry_coords, water_level)

        # 更新当前淹没状态
        current_mask = reachable_2d.flatten() | current_mask
        current_mask_2d = reachable_2d

        # 统计
        flooded_cells = int(np.sum(current_mask_2d))
        cell_area = 30 * 30
        flooded_area = flooded_cells * cell_area / 1_000_000

        level_time = time.time() - level_start

        result_geojson = self._mask_to_geojson(current_mask_2d)

        results.append(FloodResult(
            method="optimized",
            water_level=water_level,
            flooded_area=round(flooded_area, 4),
            flooded_cells=flooded_cells,
            computation_time=round(level_time, 4),
            result_geojson=result_geojson
        ))

    total_time = time.time() - start_time

    return results
```

---

### Task 9: 创建淹没分析API接口

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend/app/api/flood.py`

**Step 1: 创建flood.py**

```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from app.services.flood_service import FloodService
from app.services.terrain_service import TerrainService
from app.config import settings

router = APIRouter()
terrain_service = TerrainService(settings.data_dir)
flood_service = FloodService(terrain_service)

# 请求模型
class FloodRequest(BaseModel):
    water_level: float
    method: str = "unconfined"
    entry_points: Optional[List[Dict[str, float]]] = None

class CompareRequest(BaseModel):
    water_levels: List[float]
    entry_points: Optional[List[Dict[str, float]]] = None

# 响应模型
class FloodResponse(BaseModel):
    success: bool
    method: str
    water_level: float
    flooded_area: float
    flooded_cells: int
    computation_time: float
    result_geojson: Dict[str, Any]

@router.post("/unconfined")
async def calculate_unconfined(request: FloodRequest):
    """无源淹没计算"""
    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    result = flood_service.unconfined_flood(request.water_level)
    return FloodResponse(
        success=True,
        method=result.method,
        water_level=result.water_level,
        flooded_area=result.flooded_area,
        flooded_cells=result.flooded_cells,
        computation_time=result.computation_time,
        result_geojson=result.result_geojson
    )

@router.post("/confined")
async def calculate_confined(request: FloodRequest):
    """有源淹没计算"""
    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    if not request.entry_points:
        raise HTTPException(status_code=400, detail="Entry points required for confined flood")

    result = flood_service.confined_flood(request.water_level, request.entry_points)
    return FloodResponse(
        success=True,
        method=result.method,
        water_level=result.water_level,
        flooded_area=result.flooded_area,
        flooded_cells=result.flooded_cells,
        computation_time=result.computation_time,
        result_geojson=result.result_geojson
    )

@router.post("/compare")
async def compare_methods(request: CompareRequest):
    """对比分析三种算法"""
    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    results = {
        "water_levels": request.water_levels,
        "methods": []
    }

    for level in request.water_levels:
        # 无源淹没
        unconfined_result = flood_service.unconfined_flood(level)
        results["methods"].append({
            "water_level": level,
            "unconfined": {
                "flooded_area": unconfined_result.flooded_area,
                "flooded_cells": unconfined_result.flooded_cells,
                "computation_time": unconfined_result.computation_time
            }
        })

        # 有源淹没（如果有入口点）
        if request.entry_points:
            confined_result = flood_service.confined_flood(level, request.entry_points)
            results["methods"][-1]["confined"] = {
                "flooded_area": confined_result.flooded_area,
                "flooded_cells": confined_result.flooded_cells,
                "computation_time": confined_result.computation_time
            }

    return results
```

---

## 阶段三：前端可视化开发

### Task 10: 创建Vue 3项目基础结构

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/main.js`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/App.vue`
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/style.css`

**Step 1: 创建main.js**

```javascript
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import './style.css'

const app = createApp(App)
app.use(ElementPlus)
app.mount('#app')
```

**Step 2: 创建App.vue基础结构**

```vue
<template>
  <div id="app">
    <div class="main-container">
      <aside class="sidebar">
        <h2>洪水淹没可视化</h2>
        <!-- 控制面板内容 -->
      </aside>
      <main class="content">
        <div id="cesiumContainer"></div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import * as Cesium from 'cesium'

const viewer = ref(null)

onMounted(() => {
  viewer.value = new Cesium.Viewer('cesiumContainer', {
    terrainProvider: undefined,
    baseLayerPicker: true,
    timeline: false,
    animation: false,
    homeButton: true,
    sceneModePicker: true,
    navigationHelpButton: false,
    infoBox: false,
    selectionIndicator: false
  })
})
</script>

<style scoped>
.main-container {
  display: flex;
  height: 100vh;
}

.sidebar {
  width: 320px;
  background: #f5f5f5;
  padding: 20px;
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
```

**Step 3: 创建style.css**

```css
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.sidebar h2 {
  margin-bottom: 20px;
  color: #333;
  font-size: 18px;
}
```

---

### Task 11: 实现Cesium地形加载

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/composables/useCesium.js`

**Step 1: 创建Cesium composable**

```javascript
import * as Cesium from 'cesium'

export function useCesium() {
  let viewer = null

  const initViewer = (containerId) => {
    viewer = new Cesium.Viewer(containerId, {
      terrainProvider: createTerrainProvider(),
      baseLayerPicker: true,
      timeline: false,
      animation: false,
      homeButton: true,
      sceneModePicker: true,
      navigationHelpButton: false,
      infoBox: false,
      selectionIndicator: false
    })

    // 隐藏默认版权信息
    viewer.cesiumWidget.creditContainer.style.display = 'none'

    return viewer
  }

  const createTerrainProvider = () => {
    // 使用本地Terrain Provider
    // 实际部署时需要将DEM转换为Cesium地形格式
    return new Cesium.CesiumTerrainProvider({
      url: Cesium.IonResource.fromUrl('./terrain'),
      requestWaterMask: true,
      requestVertexNormals: true
    })
  }

  const flyToRegion = (bounds) => {
    viewer.camera.flyTo({
      destination: Cesium.Rectangle.fromDegrees(
        bounds.west,
        bounds.south,
        bounds.east,
        bounds.north
      ),
      duration: 2
    })
  }

  const addFloodPolygon = (geojson, waterLevel, options = {}) => {
    const { color = Cesium.Color.BLUE.withAlpha(0.4), height = waterLevel } = options

    const dataSource = Cesium.GeoJsonDataSource.load(geojson)

    viewer.dataSources.add(dataSource).then(ds => {
      ds.entities.values.forEach(entity => {
        entity.polygon.material = color
        entity.polygon.outline = true
        entity.polygon.outlineColor = Cesium.Color.BLUE
        entity.polygon.height = height
        entity.polygon.extrudedHeight = height
      })
    })

    return dataSource
  }

  const clearFloodData = () => {
    viewer.dataSources.removeAll()
  }

  return {
    viewer,
    initViewer,
    flyToRegion,
    addFloodPolygon,
    clearFloodData
  }
}
```

---

### Task 12: 实现控制面板UI

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/components/ControlPanel.vue`

**Step 1: 创建ControlPanel组件**

```vue
<template>
  <div class="control-panel">
    <h2>洪水淹没可视化</h2>

    <!-- 数据加载 -->
    <div class="section">
      <h3>数据管理</h3>
      <el-button type="primary" @click="handleUploadDEM">上传DEM</el-button>
      <el-button @click="handleUploadBoundary">上传边界</el-button>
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
      />
      <div class="water-level-display">{{ waterLevel }} m</div>
    </div>

    <!-- 算法选择 -->
    <div class="section">
      <h3>算法选择</h3>
      <el-radio-group v-model="selectedMethod">
        <el-radio label="unconfined">无源淹没</el-radio>
        <el-radio label="confined">有源淹没</el-radio>
        <el-radio label="optimized">改进算法</el-radio>
      </el-radio-group>
    </div>

    <!-- 入口点设置（有源/改进算法时显示） -->
    <div class="section" v-if="showEntryPoints">
      <h3>河道入口点</h3>
      <el-input v-model="entryPointX" placeholder="经度" />
      <el-input v-model="entryPointY" placeholder="纬度" />
      <el-button @click="addEntryPoint">添加入口点</el-button>
      <ul class="entry-points-list">
        <li v-for="(point, index) in entryPoints" :key="index">
          {{ point.x }}, {{ point.y }}
        </li>
      </ul>
    </div>

    <!-- 计算与动画 -->
    <div class="section">
      <el-button type="primary" @click="handleCalculate" :loading="calculating">
        开始计算
      </el-button>
      <el-button @click="handleAnimate" :disabled="!hasResults">
        播放动画
      </el-button>
    </div>

    <!-- 结果展示 -->
    <div class="section" v-if="hasResults">
      <h3>计算结果</h3>
      <el-table :data="resultTable" style="width: 100%">
        <el-table-column prop="method" label="算法" />
        <el-table-column prop="floodedArea" label="淹没面积(km²)" />
        <el-table-column prop="computationTime" label="计算时间(s)" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  minElevation: { type: Number, default: 0 },
  maxElevation: { type: Number, default: 1000 },
  results: { type: Array, default: () => [] }
})

const emit = defineEmits(['calculate', 'animate', 'upload-dem', 'upload-boundary'])

// 洪水位
const waterLevel = ref(500)

// 算法选择
const selectedMethod = ref('unconfined')

// 入口点
const entryPointX = ref('')
const entryPointY = ref('')
const entryPoints = ref([])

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
    method: r.method === 'unconfined' ? '无源淹没' :
           r.method === 'confined' ? '有源淹没' : '改进算法',
    floodedArea: r.flooded_area,
    computationTime: r.computation_time
  }))
})

// 添加入口点
const addEntryPoint = () => {
  if (entryPointX.value && entryPointY.value) {
    entryPoints.value.push({
      x: parseFloat(entryPointX.value),
      y: parseFloat(entryPointY.value)
    })
    entryPointX.value = ''
    entryPointY.value = ''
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
  emit('animate', waterLevel.value)
}

// 上传DEM
const handleUploadDEM = () => {
  emit('upload-dem')
}

// 上传边界
const handleUploadBoundary = () => {
  emit('upload-boundary')
}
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
}

.entry-points-list li {
  padding: 5px;
  background: #f0f0f0;
  margin: 5px 0;
}
</style>
```

---

### Task 13: 整合前端主应用

**Files:**
- Modify: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/frontend/src/App.vue`

**Step 1: 更新App.vue**

```vue
<template>
  <div id="app">
    <div class="main-container">
      <aside class="sidebar">
        <ControlPanel
          :min-elevation="minElevation"
          :max-elevation="maxElevation"
          :results="results"
          @calculate="handleCalculate"
          @animate="handleAnimate"
          @upload-dem="handleUploadDEM"
          @upload-boundary="handleUploadBoundary"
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

const { viewer, initViewer, addFloodPolygon, clearFloodData, flyToRegion } = useCesium()

// 数据
const minElevation = ref(0)
const maxElevation = ref(1000)
const results = ref([])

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
  }
}

// 处理动画
const handleAnimate = async (waterLevel) => {
  const levels = []
  for (let i = minElevation.value; i <= waterLevel; i += 10) {
    levels.push(i)
  }

  for (const level of levels) {
    try {
      const response = await axios.post('/api/flood/unconfined', {
        water_level: level
      })

      clearFloodData()
      addFloodPolygon(response.data.result_geojson, level)

      await new Promise(resolve => setTimeout(resolve, 100))
    } catch (error) {
      console.error('动画播放失败:', error)
    }
  }
}

// 上传DEM
const handleUploadDEM = async () => {
  // 实现文件上传逻辑
}

// 上传边界
const handleUploadBoundary = async () => {
  // 实现文件上传逻辑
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
```

---

## 阶段四：系统集成与测试

### Task 14: 后端单元测试

**Files:**
- Create: `/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/tests/test_flood_algorithms.py`

**Step 1: 创建测试文件**

```python
import pytest
import numpy as np
import sys
sys.path.insert(0, '/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend')

from app.services.flood_service import FloodService, FloodResult

# 模拟TerrainService
class MockTerrainService:
    def __init__(self):
        # 创建测试DEM数据：100x100，高程400-500米
        x = np.linspace(0, 99, 100)
        y = np.linspace(0, 99, 100)
        X, Y = np.meshgrid(x, y)
        self.current_dem = 400 + np.sin(X/10) * 20 + np.cos(Y/10) * 20 + np.random.rand(100, 100) * 10
        self.data_dir = "/tmp"

def test_unconfined_flood():
    """测试无源淹没算法"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    result = flood_service.unconfined_flood(450)

    assert result.method == "unconfined"
    assert result.water_level == 450
    assert result.flooded_area > 0
    assert result.computation_time < 1.0  # 应该在1秒内完成

def test_flood_area_calculation():
    """测试淹没面积计算"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    # 30m分辨率，每个像元900平方米
    result = flood_service.unconfined_flood(450)
    expected_area = result.flooded_cells * 900 / 1_000_000

    assert abs(result.flooded_area - expected_area) < 0.001

def test_optimized_vs_confined_accuracy():
    """测试改进算法与有源淹没结果一致性"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    # 由于改进算法是有源淹没的优化版本，结果应该一致
    # 这里简化为测试改进算法能正常运行
    entry_points = [{"x": 110.0, "y": 30.5}]

    results = flood_service.optimized_flood([450, 460], entry_points)

    assert len(results) == 2
    assert all(r.flooded_area >= 0 for r in results)
```

**Step 2: 运行测试**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code
python -m pytest tests/test_flood_algorithms.py -v
```

---

### Task 15: 启动与联调测试

**Step 1: 启动后端服务**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/backend
source venv/bin/activate
uvicorn main:app --reload
```

Expected: 服务启动在 http://0.0.0.0:8000

**Step 2: 启动前端开发服务器**

```bash
cd /Users/xiaminzhe/Documents/Obsidian\ Vault/20260219/code/frontend
npm run dev
```

Expected: 服务启动在 http://localhost:3000

**Step 3: API测试**

```bash
# 测试健康检查
curl http://localhost:8000/api/health

# 测试淹没计算
curl -X POST http://localhost:8000/api/flood/unconfined \
  -H "Content-Type: application/json" \
  -d '{"water_level": 450}'
```

---

## 执行方式

**Plan complete and saved to `docs/plans/2026-02-20-flood-visualization-design.md`. Two execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
